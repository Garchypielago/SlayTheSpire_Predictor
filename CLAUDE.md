# spire-predictor — notas para Claude

Demo pública del proyecto del bootcamp (lee también `~/CLAUDE.md` y `~/Repos/homelab-ops/estandar/apps.md`).

- Mapa: `app/spire` (datos, entrenar, prediccion, main), `app/web` (páginas originales), `tests/`, `docs/`.
- Comandos: `make` enseña la lista; README «Cómo trabajar». Tests: `make test` antes de cada commit. Pruebas: `make publicar-test` → `spire.test.alejandrogs.dev` (luego `make parar-test`).
- Producción: `make publicar` → contenedor `spire` (bajo demanda, Sablier) → `https://spire.alejandrogs.dev` (público; la
  CSP la pone Caddy, bloque `http://spire…` del Caddyfile: si cambias la de `main.py`, cambia también esa).
- **Nada se pide fuera** mientras funciona (ADR-0002), y el contenedor ni puede (red `spire-interna`, sin salida): ni dominios ajenos en `app/web` ni en la CSP. Imágenes en
  `/srv/docker/spire/imagenes` (`docs/imagenes.md`).
- **Nunca push** sin que el usuario lo pida (el `origin` es su GitHub público).
- CSP estricta: nada de `<script>`, `style=""` ni `on…=` en el HTML (lo vigila `tests/test_web.py`).
- Los modelos se entrenan **dentro de la imagen** y solo se cargan de ahí (`joblib.load` ejecuta código). No crees copias en disco.
- Cambiar `app/requirements.txt`, `datos.py` o `entrenar.py` reentrena al construir (~13 min, ~4 GB).
- Interfaz en inglés y aspecto original: excepción decidida el 2026-12-03 (ADR-0001). Estilo y móvil: agente `web`.
- `Machine_learning/` y `Trainer/` son el trabajo original del bootcamp: no se tocan.
