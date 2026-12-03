"""La web cumple la CSP estricta y no pide nada fuera de este servidor (ni las imágenes: docs/imagenes.md)."""
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "app" / "web"
HTML = sorted(WEB.glob("*.html"))
TEXTO = [p for p in WEB.rglob("*") if p.suffix in {".html", ".css", ".js"} and "vendor" not in p.parts]
PERMITIDOS: set[str] = set()


@pytest.mark.parametrize("pagina", HTML, ids=lambda p: p.name)
def test_sin_codigo_en_linea(pagina):
    s = pagina.read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", s), "script en línea"
    assert not re.search(r"\sstyle\s*=", s), "style= en línea"
    assert not re.search(r"\son[a-z]+\s*=", s, re.I), "manejador on…= en línea"


@pytest.mark.parametrize("archivo", TEXTO, ids=lambda p: str(p.relative_to(WEB)))
def test_solo_dominios_permitidos(archivo):
    dominios = set(re.findall(r"https?://([^/'\"\s)]+)", archivo.read_text(encoding="utf-8")))
    assert dominios <= PERMITIDOS, dominios - PERMITIDOS


def test_predict_en_el_mismo_sitio():
    js = (WEB / "js" / "app.js").read_text(encoding="utf-8")
    assert "localhost" not in js and "fetch('/predict'" in js
    assert "innerHTML = '<img" not in js


def test_rutas_relativas_existen():
    """Toda imagen o css local que se cita existe (el original apuntaba a ../WebApp/…)."""
    faltan = []
    for p in TEXTO:
        for ref in re.findall(r"""(?:src|href)=["']([^"':]+)["']|url\(["']?([^"')]+)["']?\)|'img': '([^']+)'""",
                              p.read_text(encoding="utf-8")):
            ref = next(r for r in ref if r)
            if ref.startswith(("http", "data:", "#", "/predict")):
                continue
            if not (p.parent / ref).resolve().exists() and not (WEB / ref).resolve().exists():
                faltan.append(f"{p.name}: {ref}")
    assert not faltan, faltan


def test_bootstrap_es_el_original():
    """Copia sin tocar de bootstrap@5.1.3 (la misma huella SRI que llevaba el HTML original)."""
    import base64
    import hashlib
    h = base64.b64encode(hashlib.sha384((WEB / "vendor" / "bootstrap-5.1.3.min.css").read_bytes()).digest()).decode()
    assert h == "1BmE4kWBq78iYhFldvKuhfTAU6auU8tT94WrHftjDbrCEXSU1oBoqyl2QvZ6jIW3"


def test_imagenes_de_cartas_y_reliquias_son_locales():
    """Cada imagen de los diccionarios es una ruta local que está en el manifiesto de la descarga."""
    import json
    manifiesto = json.loads((WEB.parent.parent / "docs" / "imagenes.json").read_text(encoding="utf-8"))
    for archivo, tipo in (("characters_dict.js", "cartas"), ("relics_dict.js", "reliquias")):
        rutas = re.findall(r"""['"]\s*:\s*'(img/[^']+)'""", (WEB / "js" / archivo).read_text(encoding="utf-8"))
        assert rutas, archivo
        for r in rutas:
            m = re.fullmatch(rf"img/{tipo}/([a-z0-9-]+)\.webp", r)
            assert m and m.group(1) in manifiesto[tipo], r
