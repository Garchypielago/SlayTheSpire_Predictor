"""Entrena un modelo por personaje, como `Trainer/model_trainer.ipynb` (MaxAbsScaler + ExtraTrees, random_state=42).

Uso (en el contenedor, para que scikit-learn sea la misma versión al entrenar y al predecir):
    python -m spire.entrenar --crudos /crudos --modelos /modelos [--min-samples-leaf N]

Cada modelo se guarda junto con sus columnas en `<modelos>/<Personaje>.joblib`; así la web no necesita la lista de
columnas escrita a mano (el Flask original la llevaba copiada, y la del Watcher no cuadraba con su modelo).
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MaxAbsScaler

from . import datos

MIN_SAMPLES_LEAF = 5   # medido 2026-12-03: R² 0,959 frente a 0,976 con hojas de 1, y un tercio del tamaño (ADR-0001)


def entrenar(X: pd.DataFrame, y: pd.Series, *, min_samples_leaf: int, n_estimators: int = 100,
             r2: float = float("nan")) -> dict:
    Xn = X.to_numpy(dtype=np.float32)
    scaler = MaxAbsScaler().fit(Xn)
    modelo = ExtraTreesRegressor(n_estimators=n_estimators, min_samples_leaf=min_samples_leaf,
                                 random_state=42, n_jobs=-1)
    modelo.fit(scaler.transform(Xn), y.to_numpy())
    modelo.n_jobs = 1   # al predecir, una petición no debe ocupar todos los núcleos
    return {"columnas": list(X.columns), "scaler": scaler, "modelo": modelo, "sklearn": sklearn.__version__,
            "entrenado": date.today().isoformat(), "r2": r2}


def _r2_apartado(X, y, *, min_samples_leaf, n_estimators) -> float:
    """R² con un 20 % de partidas que el modelo no ve al entrenar (solo para comparar ajustes)."""
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.2, random_state=42)
    m = entrenar(Xa, ya, min_samples_leaf=min_samples_leaf, n_estimators=n_estimators)
    return float(r2_score(yb, m["modelo"].predict(m["scaler"].transform(Xb.to_numpy(dtype=np.float32)))))


def entrenar_todos(archivos: list[Path], modelos: Path, *, min_samples_leaf: int = MIN_SAMPLES_LEAF,
                   n_estimators: int = 100, medir: bool = True) -> dict:
    modelos.mkdir(parents=True, exist_ok=True)
    df = datos.cargar_partidas(archivos)
    metricas = {"min_samples_leaf": min_samples_leaf, "n_estimators": n_estimators,
                "sklearn": sklearn.__version__, "personajes": {}}
    for personaje in datos.PERSONAJES:
        t = time.time()
        X, y = datos.tabla_personaje(df, personaje)
        r2 = _r2_apartado(X, y, min_samples_leaf=min_samples_leaf, n_estimators=n_estimators) if medir else float("nan")
        m = entrenar(X, y, min_samples_leaf=min_samples_leaf, n_estimators=n_estimators, r2=r2)
        destino = modelos / f"{personaje}.joblib"
        tmp = destino.with_suffix(".tmp")
        joblib.dump(m, tmp, compress=3)
        tmp.replace(destino)   # el contenedor nunca ve un archivo a medio escribir
        metricas["personajes"][personaje] = {
            "partidas": len(X), "columnas": X.shape[1], "r2": round(r2, 4),
            "mb": round(destino.stat().st_size / 1e6, 1), "segundos": round(time.time() - t),
        }
        print(personaje, metricas["personajes"][personaje], flush=True)
    (modelos / "metricas.json").write_text(json.dumps(metricas, indent=2))
    return metricas


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--crudos", type=Path, required=True, help="carpeta de los JSON (se descargan si faltan)")
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--min-samples-leaf", type=int, default=MIN_SAMPLES_LEAF)
    ap.add_argument("--sin-medir", action="store_true", help="no calcular el R² apartado (la mitad de tiempo)")
    a = ap.parse_args()
    entrenar_todos(datos.descargar(a.crudos), a.modelos, min_samples_leaf=a.min_samples_leaf, medir=not a.sin_medir)


if __name__ == "__main__":
    main()
