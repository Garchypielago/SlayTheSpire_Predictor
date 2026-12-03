"""Web del predictor: las dos páginas originales y `POST /predict`, todo desde el mismo sitio.

No guarda nada de quien la usa (sin base de datos ni cookies). Las cabeceras comunes las pone Caddy; aquí solo la CSP.
"""
from __future__ import annotations

import mimetypes
import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from . import prediccion

mimetypes.add_type("font/woff2", ".woff2")   # si no, sale como application/octet-stream

WEB = Path(__file__).resolve().parent.parent / "web"
CSP = ("default-src 'self'; img-src 'self' https://static.wikia.nocookie.net; style-src 'self'; script-src 'self'; "
       "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
       "object-src 'none'")

Nombre = Annotated[str, StringConstraints(min_length=1, max_length=64)]
Cartas = Annotated[list[Nombre], Field(max_length=150)]
Reliquias = Annotated[list[Nombre], Field(max_length=60)]
Vida = Annotated[int, Field(ge=1, le=999)]


class Peticion(BaseModel):
    """Lo que manda `app.js`: o bien 1-4 mazos posibles (con las reliquias fijas), o 1-4 juegos de reliquias."""
    model_config = ConfigDict(extra="forbid")

    character: Literal["Ironclad", "Silent", "Defect", "Watcher"]
    max_hp: Vida
    entering_hp: Vida
    card_options: Annotated[list[Cartas], Field(min_length=1, max_length=4)] | None = None
    relics: Reliquias = []
    relic_options: Annotated[list[Reliquias], Field(min_length=1, max_length=4)] | None = None
    cards: Cartas = []

    @model_validator(mode="after")
    def _una_modalidad(self):
        if (self.card_options is None) == (self.relic_options is None):
            raise ValueError("manda card_options o relic_options, uno de los dos")
        return self


def build(modelos: Path | None = None) -> FastAPI:
    carpeta = Path(modelos or os.environ.get("SPIRE_MODELOS", "/modelos"))
    cargados = prediccion.cargar_modelos(carpeta)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def cabeceras(request, call_next):
        resp = await call_next(request)
        resp.headers["Content-Security-Policy"] = CSP
        if "Cache-Control" not in resp.headers:
            # Todo se revalida (StaticFiles da ETag, así que cuesta poco): un app.js nuevo llega en cuanto se publica.
            # Solo imágenes y letras, que no cambian, se guardan un día.
            fijo = request.url.path.startswith(("/imagenes_extra/", "/fonts/")) and resp.status_code == 200
            resp.headers["Cache-Control"] = "public, max-age=86400" if fijo else "no-cache"
        return resp

    @app.get("/healthz")
    def healthz():
        # Sin modelos, 503: así Docker la ve «unhealthy» en vez de sana pero respondiendo 503 a todo.
        return JSONResponse({"ok": bool(cargados), "modelos": sorted(cargados)}, status_code=200 if cargados else 503,
                            headers={"Cache-Control": "no-store"})

    @app.post("/predict")
    async def predict(p: Peticion):
        m = cargados.get(p.character)
        if m is None:
            return JSONResponse({"error": "model not available"}, status_code=503,
                                headers={"Cache-Control": "no-store"})
        if p.card_options is not None:
            opciones, fijos = p.card_options, p.relics
        else:
            opciones, fijos = p.relic_options, p.cards
        valores = await run_in_threadpool(prediccion.predecir, m, p.max_hp, p.entering_hp, opciones, fijos)
        return JSONResponse(valores, headers={"Cache-Control": "no-store"})

    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app
