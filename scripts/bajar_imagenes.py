"""Baja una vez las imágenes de cartas y reliquias a una carpeta del servidor (docs/imagenes.md).

La web solo pide las imágenes a este servidor; esta es la única vez que se piden fuera. La fuente es la wiki de
la comunidad en wiki.gg, cuyo robots.txt permite el acceso general. El script se identifica con un User-Agent
honesto, va despacio (una petición cada 0,5 s) y no vuelve a bajar lo que ya está. Las cartas se reducen a
340 px de ancho y se guardan en WebP, lo que pasa de unos 100 MB a unos pocos. Necesita Pillow (requirements-dev.txt).

    .venv/bin/python -I scripts/bajar_imagenes.py docs/imagenes.json /srv/docker/spire/imagenes [--solo-comprobar]

Escribe en el manifiesto qué archivo de la wiki corresponde a cada imagen.
"""
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://slaythespire.wiki.gg/api.php"
UA = "spire-predictor-image-sync/1.0 (personal homelab demo; one-off download)"
MAX_BYTES = 3_000_000
ANCHO_CARTA = 340
COLORES = ("Red", "Green", "Blue", "Purple", "Colorless", "Curse")
SUFIJO_COLOR = {"R": "Red", "G": "Green", "B": "Blue", "P": "Purple"}   # Strike_R, Defend_G…
# Nombres internos del juego (los que usan los datos) que no coinciden con el de la carta.
ALIAS = {"Crippling Poison": "CripplingCloud", "Fasting2": "Fasting", "Night Terror": "Nightmare",
         "Wraith Form v2": "WraithForm", "Necronomicon": "Necronomicurse"}


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        datos = r.read(MAX_BYTES + 1)
    time.sleep(0.5)
    if len(datos) > MAX_BYTES:
        raise ValueError(f"demasiado grande: {url}")
    return datos


def api(**parametros):
    return json.loads(pedir(f"{API}?{urllib.parse.urlencode({**parametros, 'format': 'json'})}"))


def normal(texto):
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def indice_cartas():
    """(color, nombre normalizado) -> (archivo, url) de las cartas completas sin mejorar."""
    indice = {}
    for color in COLORES:
        seguir = {}
        while True:
            d = api(action="query", list="allimages", aiprefix=f"{color}-", ailimit=500, aiprop="url|mime", **seguir)
            for i in d["query"]["allimages"]:
                m = re.fullmatch(rf"{color}-([A-Za-z0-9.'-]+)\.png", i["name"])
                if m and not m.group(1).endswith(("Plus", "-Art")) and i["mime"] == "image/png":
                    indice[(color, normal(m.group(1)))] = (i["name"], i["url"])
            if "continue" not in d:
                break
            seguir = d["continue"]
    return indice


def buscar_carta(indice, nombre):
    m = re.fullmatch(r"(.+)_([RGBP])", nombre)
    if m:
        clave = (SUFIJO_COLOR[m.group(2)], normal(m.group(1)))
        return indice.get(clave)
    nombre = ALIAS.get(nombre, nombre)
    hallados = [v for (c, n), v in indice.items() if n == normal(nombre)]
    return hallados[0] if len(hallados) == 1 else None


def reliquias(archivos):
    """archivo de la wiki -> url, de 50 en 50."""
    salida, archivos = {}, sorted(set(archivos))
    for i in range(0, len(archivos), 50):
        d = api(action="query", titles="|".join("File:" + a for a in archivos[i:i + 50]),
                prop="imageinfo", iiprop="url|mime")
        cambios = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for p in d["query"]["pages"].values():
            info = p.get("imageinfo")
            if info and info[0]["mime"] == "image/png":
                salida[cambios.get(p["title"], p["title"]).removeprefix("File:")] = info[0]["url"]
    return salida


def guardar_webp(datos, final, ancho=None):
    from PIL import Image
    with Image.open(io.BytesIO(datos)) as im:
        if im.format != "PNG":
            raise ValueError("no es un PNG")
        im = im.convert("RGBA")
        if ancho and im.width > ancho:
            im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
        final.parent.mkdir(parents=True, exist_ok=True)
        tmp = final.with_suffix(".tmp")
        im.save(tmp, "WEBP", quality=82, method=4)
    tmp.chmod(0o644)
    tmp.replace(final)


def main():
    ruta, destino = Path(sys.argv[1]), Path(sys.argv[2])
    solo_comprobar = "--solo-comprobar" in sys.argv
    m = json.loads(ruta.read_text())
    plan, faltan = [], []

    indice = indice_cartas()
    for slug, v in m["cartas"].items():
        hallado = buscar_carta(indice, v["nombre"])
        if hallado:
            v["archivo_wiki"] = hallado[0]
            plan.append(("cartas", slug, hallado[1], ANCHO_CARTA))
        else:
            faltan.append(("carta", v["nombre"]))

    # Reliquias (y lo que no salió como carta): primero el archivo que usaba Fandom y si no, el nombre sin espacios.
    restos = [("reliquias", s_, v) for s_, v in m["reliquias"].items()]
    restos += [("cartas", s_, m["cartas"][s_]) for t, n in faltan for s_ in m["cartas"] if m["cartas"][s_]["nombre"] == n]
    faltan = []
    candidatos = lambda v: [v["archivo_wiki"], re.sub(r"[^A-Za-z0-9]", "", v["nombre"]) + ".png"]
    urls = reliquias([c for _, _, v in restos for c in candidatos(v)])
    for tipo, slug, v in restos:
        hallado = next((c for c in candidatos(v) if c in urls), None)
        if hallado:
            v["archivo_wiki"] = hallado
            plan.append((tipo, slug, urls[hallado], ANCHO_CARTA if tipo == "cartas" else None))
        else:
            faltan.append((tipo, v["nombre"]))

    print(f"encontradas {len(plan)} de {len(plan) + len(faltan)}")
    for tipo, nombre in faltan:
        print("  falta", tipo, nombre)
    if solo_comprobar:
        return
    ruta.write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True) + "\n")

    bajadas = 0
    for tipo, slug, url, ancho in plan:
        final = destino / tipo / f"{slug}.webp"
        if final.exists():
            continue
        try:
            guardar_webp(pedir(url), final, ancho)
            bajadas += 1
        except Exception as e:   # una imagen mala no para el resto: la web pone la silueta
            print("  error", tipo, slug, type(e).__name__, e)
    total = sum(f.stat().st_size for f in destino.rglob("*.webp"))
    print(f"bajadas ahora: {bajadas}; en la carpeta: {len(list(destino.rglob('*.webp')))} imágenes, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
