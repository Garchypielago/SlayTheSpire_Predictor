# Piezas — Spire Predictor

Revisado: 2026-12-03 · Formato: `homelab-ops/estandar/apps.md`, sección 9.

Todo se sirve desde este servidor: la web, el modelo, las letras, Bootstrap y las imágenes. **Mientras funciona no se pide
nada fuera**: ni el servidor ni el navegador de quien visita (CSP `img-src 'self'`, comprobado por `tests/test_web.py`).
Solo se sale fuera al construir la imagen (datos de partidas) y una vez, a mano, para las imágenes (ADR-0002).

## Servicios de fuera

| Servicio | Desde dónde | Para qué | Qué le llega | Si falla |
|---|---|---|---|---|
| GitHub (`raw.githubusercontent.com`) | al construir | bajar las ~325 000 partidas públicas (repo `alexdriedger/SlayTheSpireFightPredictor`) para entrenar dentro de la imagen; se borran en el mismo paso | la IP de casa, solo cuando se rehace la capa de modelos | no se puede reconstruir esa capa; la imagen en uso sigue funcionando |
| wiki.gg (`slaythespire.wiki.gg`) | servidor, una vez y a mano | bajar las 484 imágenes de cartas y reliquias (`scripts/bajar_imagenes.py`, `docs/imagenes.md`) | la IP de casa y un User-Agent que dice qué es, solo cuando se lanza el script | no se pueden rehacer; las ya bajadas siguen ahí |

## Piezas

| Pieza | Tipo | Versión | Desde dónde | Por qué | Cómo se actualiza |
|---|---|---|---|---|---|
| python:3.13-slim-trixie | imagen | 3.13-slim-trixie (Python 3.13 el 2026-12-03) | al construir | base del contenedor, la del estándar | `make imagen` usa la que haya; para la nueva, `docker pull` antes (y eso reentrena) |
| FastAPI | librería | 0.165.1 | servidor | `/predict`, `/healthz` y servir las páginas (sustituye al Flask original) | a mano en `app/requirements.txt` |
| uvicorn | librería | 0.55.0 | servidor | servidor web del contenedor | a mano en `app/requirements.txt` |
| scikit-learn | librería | 1.9.1 | servidor | el modelo (ExtraTrees + MaxAbsScaler, como el original) | a mano en `app/requirements.txt`; **si cambia, hay que reentrenar** |
| numpy | librería | 2.5.5 | servidor | cálculo; fijada porque los modelos guardados dependen de ella | a mano en `app/requirements.txt`; si cambia, reentrenar |
| pandas | librería | 3.1.2 | servidor | preparar la tabla de entrenamiento | a mano en `app/requirements.txt` |
| joblib | librería | 1.6.0 | servidor | guardar y cargar los modelos | a mano en `app/requirements.txt` |
| Bootstrap (solo CSS) | librería | 5.1.3 (huella SRI `sha384-1BmE4k…`, comprobada por `tests/test_web.py`) | navegador | rejilla y tarjetas de las páginas originales | a mano: bajar el CSS, comprobar la huella y cambiar el test |
| Imágenes de cartas y reliquias | datos | bajadas el 2026-12-03 (lista en `docs/imagenes.json`) | navegador (desde este servidor) | ver la carta o reliquia elegida | `scripts/bajar_imagenes.py` (`docs/imagenes.md`) |
| Pillow | librería (solo desarrollo) | 13.0.0 | al bajar las imágenes | reducirlas y pasarlas a WebP | a mano en `requirements-dev.txt` |
| Sablier | servicio del servidor | el de `homelab-ops/ondemand` | servidor | encender la app con la primera visita y apagarla tras 30 min | lo lleva `homelab-ops` |
| Kreon | letra | 2.002 | navegador | la letra del diseño original | copia de `homelab-ops/estandar/fuentes` (lo vigila su test) |
| Partidas de Slay the Spire | datos | 9 JSON de 2020 (huellas sha256 en `app/spire/datos.py`) | al construir | datos de entrenamiento del proyecto original | no cambian; si el origen cambia, la huella lo detecta |

Las librerías que estas arrastran (pydantic, starlette, scipy…) no están fijadas: se resuelven al construir la imagen.

## Decisiones

- [ADR-0001 · Migrar el predictor al servidor](adr/0001-migracion-al-servidor.md)
- [ADR-0002 · Nada pedido fuera, una sola copia de los modelos y encendido bajo demanda](adr/0002-nada-de-fuera-una-copia-bajo-demanda.md)
