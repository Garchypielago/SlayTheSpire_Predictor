"""Datos de entrenamiento: las partidas públicas que usó el proyecto original y la tabla de cada personaje.

Hace lo mismo que `Machine_learning/Load_data/create_dataset.ipynb` (mismo filtro, mismas columnas, mismo objetivo),
pero sin rellenar la tabla celda a celda, que con ~325 000 partidas tardaba muchísimo.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from collections import Counter
from pathlib import Path

import pandas as pd

# Nombre en la web → nombre en los datos.
PERSONAJES = {"Ironclad": "IRONCLAD", "Silent": "THE_SILENT", "Defect": "DEFECT", "Watcher": "WATCHER"}

_BASE = "https://raw.githubusercontent.com/alexdriedger/SlayTheSpireFightPredictor/master/out/1593042045/"
# Huellas sha256 de lo descargado el 2026-12-03: si el origen cambia, se nota.
HUELLAS = {
    "data_1593042198.json": "5e754bf681a31f881fd988c521ecf7049ff173fc962b74a9b61b7ae09f20c9fd",
    "data_1593042341.json": "f2c41ff76863f32e7b1999b3b7e931855b01477e008cf6adb1f0f2b5b7411617",
    "data_1593042469.json": "dea49b68f8fb95068525d9751ea7c7f8d112cf5731ce7a116451d173462d3f62",
    "data_1593042598.json": "a995ca897b8e09bd68138125502229a11ebfa33995448690e6db124aed69844c",
    "data_1593042728.json": "cc0dbadf324a6f48925ea70829cb65d5cbf76d222d179084f306e6b4f75665e0",
    "data_1593042853.json": "a6047ce7605f341d5f04c3cc4d4af0881c0510ef2ed2602f4e9918ff7ba736f2",
    "data_1593042968.json": "3aa42166d54ea0a3d74a2793f3be84cd676a6f7f4d3ae14713100b1899d440a9",
    "data_1593043097.json": "3e9fc1d226d9ac54ef25a725aecfe626fef3a5c1e8f9b0a95678c0d5738e2eba",
    "data_1593043113.json": "94b8b5fe675a91881cfbd7ee8620f00f2d0ef4e4a061d6a90cb83c4ea969cfac",
}
URLS_DATOS = [_BASE + nombre for nombre in HUELLAS]

# Cartas que NO son del personaje: una partida que las tenga se descarta (copiado del cuaderno, tal cual).
_AJENAS = {
    "IRONCLAD": {
        "Adrenaline", "After Image", "Alpha", "Backstab", "Beam Cell", "Blade Dance", "Buffer", "Chaos", "Chill",
        "Cloak And Dagger", "Core Surge", "Corpse Explosion", "Creative AI", "Crescendo", "CrushJoints", "CultistMask",
        "Dagger Spray", "Dash", "DeceiveReality", "Defend_P", "Devotion", "Doom and Gloom", "Doppelganger", "Echo Form",
        "Escape Plan", "Flying Knee", "Footwork", "Genetic Algorithm", "Glass Knife", "Go for the Eyes", "Heel Hook",
        "Hyperbeam", "Leg Sweep", "Machine Learning", "Meditate", "Meteor Strike", "Night Terror", "Perseverance",
        "PiercingWail", "Poisoned Stab", "Predator", "Prepared", "Protect", "Ragnarok", "ReachHeaven", "Rebound",
        "Reprogram", "Riddle With Holes", "SandsOfTime", "Scrawl", "Self Repair", "SignatureMove", "Skim", "Slice",
        "Streamline", "Sucker Punch", "Sweeping Beam", "Tools of the Trade", "WaveOfTheHand", "White Noise",
        "Wraith Form v2",
    },
    "THE_SILENT": {
        "Bash", "Battle Trance", "BattleHymn", "Blasphemy", "Bludgeon", "BowlingBash", "Chill", "Clothesline",
        "Cold Snap", "Core Surge", "CultistMask", "Echo Form", "Evaluate", "Evolve", "Fasting2", "Feel No Pain",
        "Flame Barrier", "Flex", "FTL", "FollowUp", "Hyperbeam", "Impervious", "Iron Wave", "JustLucky", "Leg Sweep",
        "Machine Learning", "Metallicize", "Perfected Strike", "Pommel Strike", "Protect", "Rage", "Reboot", "Recycle",
        "Reprogram", "Swivel", "Uppercut", "WheelKick",
    },
    "DEFECT": {
        "Backflip", "Barricade", "Berserk", "Blade Dance", "Body Slam", "Caltrops", "Clash", "Cleave", "Collect",
        "CultistMask", "Dagger Throw", "Deadly Poison", "Deflect", "DeusExMachina", "Distraction", "Dodge and Roll",
        "Double Tap", "Dual Wield", "Envenom", "Establishment", "Evaluate", "FTL", "Flex", "Flying Knee", "Headbutt",
        "Infernal Blade", "Infinite Blades", "Iron Wave", "Leg Sweep", "Malaise", "Night Terror", "Noxious Fumes",
        "PiercingWail", "Pommel Strike", "Protect", "Quick Slash", "Skewer", "Slice", "Sucker Punch", "Survivor",
        "Thunderclap", "True Grit",
    },
    "WATCHER": {
        "Ball Lightning", "Bandage Up", "Burst", "Flex", "Genetic Algorithm", "Iron Wave", "Riddle With Holes",
        "Shrug It Off", "Stack",
    },
}

_CAMPOS = ["character", "cards", "relics", "ascension", "floor", "max_hp", "entering_hp", "damage_taken"]


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def descargar(destino: Path) -> list[Path]:
    """Baja los 9 archivos que falten (unos 150 MB) y comprueba su huella. Lo ya bajado no se repite."""
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for url in URLS_DATOS:
        nombre = url.rsplit("/", 1)[1]
        ruta = destino / nombre
        if not ruta.exists():
            tmp = ruta.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=120) as r, tmp.open("wb") as f:
                while trozo := r.read(1 << 20):
                    f.write(trozo)
            tmp.rename(ruta)
        if _sha256(ruta) != HUELLAS[nombre]:
            raise ValueError(f"{nombre}: la huella no coincide; bórralo y vuelve a descargar")
        rutas.append(ruta)
    return rutas


def cargar_partidas(archivos: list[Path]) -> pd.DataFrame:
    filas = []
    for archivo in archivos:
        with Path(archivo).open(encoding="utf-8") as f:
            filas += [{k: p[k] for k in _CAMPOS} for p in json.load(f)]
    return pd.DataFrame(filas, columns=_CAMPOS)


def tabla_personaje(df: pd.DataFrame, personaje: str) -> tuple[pd.DataFrame, pd.Series]:
    """X (vidas + copias de cada carta + reliquias) e y (`level_asc_floor`) de un personaje."""
    clave = PERSONAJES[personaje]
    ajenas = _AJENAS[clave]
    d = df[df["character"] == clave]
    d = d[[not any(c.split("+")[0] in ajenas for c in cartas) for cartas in d["cards"]]].reset_index(drop=True)

    cartas = pd.DataFrame([Counter(c) for c in d["cards"]]).fillna(0)
    reliquias = pd.DataFrame([Counter(r) for r in d["relics"]]).fillna(0)
    # En el cuaderno, una reliquia con el mismo nombre que una carta pisaba la columna de la carta. No pasa con estos
    # datos; si pasara, se avisa en vez de mezclarlas.
    if comunes := set(cartas.columns) & set(reliquias.columns):
        raise ValueError(f"nombres de carta y reliquia repetidos: {sorted(comunes)}")
    X = pd.concat(
        [d[["max_hp", "entering_hp"]],
         cartas[sorted(cartas.columns)].astype("int16"),
         reliquias[sorted(reliquias.columns)].astype("int16")],
        axis=1,
    )
    # Mismo objetivo que el cuaderno: el piso se pasa a 0-100 (56 pisos) y se suma la ascensión × 100.
    y = d["ascension"] * 100 + d["floor"] * 100 // 56
    return X, y.rename("level_asc_floor")
