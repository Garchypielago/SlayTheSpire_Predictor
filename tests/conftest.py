import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

MUESTRA = Path(__file__).resolve().parent / "fixtures" / "partidas.json"
