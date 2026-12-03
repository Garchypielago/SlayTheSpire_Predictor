# Piezas — Spire Predictor

Revisado: 2026-12-03 · Formato: `homelab-ops/estandar/apps.md`, sección 9.

La web, el modelo, las letras y Bootstrap se sirven desde este servidor. Lo único que se pide fuera mientras funciona son las
imágenes de cartas y reliquias (las pide el navegador a la wiki de Fandom); los datos de partidas se bajan de GitHub
solo al entrenar.

## Servicios de fuera

| Servicio | Desde dónde | Para qué | Qué le llega | Si falla |
|---|---|---|---|---|
| Fandom (`static.wikia.nocookie.net`) | navegador | imágenes de las cartas y reliquias que se eligen | la IP de quien visita y qué carta o reliquia mira (sin `Referer`: no sabe desde qué web) | se ve «no card found» con el nombre; la predicción funciona igual |
| GitHub (`raw.githubusercontent.com`) | servidor | bajar las ~325 000 partidas públicas (repo `alexdriedger/SlayTheSpireFightPredictor`) para entrenar | la IP de casa, solo al entrenar | no se puede reentrenar; los modelos ya hechos siguen funcionando |

## Piezas

| Pieza | Tipo | Versión | Desde dónde | Por qué | Cómo se actualiza |
|---|---|---|---|---|---|
| python:3.13-slim-trixie | imagen | 3.13-slim-trixie (Python 3.13 el 2026-12-03) | al construir | base del contenedor, la del estándar | `make publicar-test` la vuelve a bajar si cambió |
| FastAPI | librería | 0.165.1 | servidor | `/predict`, `/healthz` y servir las páginas (sustituye al Flask original) | a mano en `app/requirements.txt` |
| uvicorn | librería | 0.55.0 | servidor | servidor web del contenedor | a mano en `app/requirements.txt` |
| scikit-learn | librería | 1.9.1 | servidor | el modelo (ExtraTrees + MaxAbsScaler, como el original) | a mano en `app/requirements.txt`; **si cambia, hay que reentrenar** |
| numpy | librería | 2.5.5 | servidor | cálculo; fijada porque los modelos guardados dependen de ella | a mano en `app/requirements.txt`; si cambia, reentrenar |
| pandas | librería | 3.1.2 | servidor | preparar la tabla de entrenamiento | a mano en `app/requirements.txt` |
| joblib | librería | 1.6.0 | servidor | guardar y cargar los modelos | a mano en `app/requirements.txt` |
| Bootstrap (solo CSS) | librería | 5.1.3 (huella SRI `sha384-1BmE4k…`, comprobada por `tests/test_web.py`) | navegador | rejilla y tarjetas de las páginas originales | a mano: bajar el CSS, comprobar la huella y cambiar el test |
| Kreon | letra | 2.002 | navegador | la letra del diseño original | copia de `homelab-ops/estandar/fuentes` (lo vigila su test) |
| Partidas de Slay the Spire | datos | 9 JSON de 2020 (huellas sha256 en `app/spire/datos.py`) | servidor | datos de entrenamiento del proyecto original | no cambian; si el origen cambia, la huella lo detecta |

Las librerías que estas arrastran (pydantic, starlette, scipy…) no están fijadas: se resuelven al construir la imagen.

## Decisiones

- [ADR-0001 · Migrar el predictor al servidor](adr/0001-migracion-al-servidor.md)
