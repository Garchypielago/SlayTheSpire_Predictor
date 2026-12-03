"""Cargar los modelos una vez y predecir varias opciones de golpe."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import joblib
import numpy as np

from . import datos


def cargar_modelos(carpeta: Path) -> dict[str, dict]:
    """Solo de la carpeta montada en solo lectura: `joblib.load` ejecuta código, nunca debe cargar nada de fuera."""
    modelos = {}
    for personaje in datos.PERSONAJES:
        ruta = Path(carpeta) / f"{personaje}.joblib"
        if ruta.is_file():
            m = joblib.load(ruta)
            m["indice"] = {c: i for i, c in enumerate(m["columnas"])}
            modelos[personaje] = m
    return modelos


def matriz(m: dict, max_hp: int, entering_hp: int, opciones: list[list[str]], fijos: list[str]) -> np.ndarray:
    """Una fila por opción: vidas y copias de `fijos + opción`. Los nombres que el modelo no conoce se ignoran."""
    idx = m["indice"]
    X = np.zeros((len(opciones), len(idx)), dtype=np.float32)
    X[:, idx["max_hp"]] = max_hp
    X[:, idx["entering_hp"]] = entering_hp
    for fila, opcion in enumerate(opciones):
        for nombre, n in Counter(fijos + opcion).items():
            if nombre in idx and nombre not in ("max_hp", "entering_hp"):
                X[fila, idx[nombre]] = n
    return X


def predecir(m: dict, max_hp: int, entering_hp: int, opciones: list[list[str]], fijos: list[str]) -> list[float]:
    X = matriz(m, max_hp, entering_hp, opciones, fijos)
    return [float(v) for v in m["modelo"].predict(m["scaler"].transform(X))]
