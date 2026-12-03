# spire-predictor — notas para Claude

Demo pública del proyecto del bootcamp (lee también `~/CLAUDE.md` y `~/Repos/homelab-ops/estandar/apps.md`).

- Mapa: `app/spire` (datos, entrenar, prediccion, main), `app/web` (páginas originales), `tests/`, `docs/`.
- Tests: `make test` antes de cada commit. Pruebas: `make publicar-test` → `spire.test.alejandrogs.dev`.
- Producción: `make publicar` → contenedor `spire` → `https://spire.alejandrogs.dev` (público; la CSP la pone Caddy,
  bloque `http://spire…` del Caddyfile: si cambias la de `main.py`, cambia también esa).
- **Nunca push** sin que el usuario lo pida (el `origin` es su GitHub público).
- CSP estricta: nada de `<script>`, `style=""` ni `on…=` en el HTML (lo vigila `tests/test_web.py`).
- Los modelos solo se cargan de la carpeta montada en solo lectura (`joblib.load` ejecuta código).
- Si cambian scikit-learn o numpy en `app/requirements.txt`: reentrenar (`docs/operacion.md`).
- Interfaz en inglés y aspecto original: excepción decidida el 2026-12-03 (ADR-0001). Estilo y móvil: agente `web`.
- `Machine_learning/` y `Trainer/` son el trabajo original del bootcamp: no se tocan.
