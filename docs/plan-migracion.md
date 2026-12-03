# Plan: migrar Slay the Spire Predictor al servidor

> **Histórico.** Hecho el 2026-12-03. Imágenes, modelos y encendido cambiaron después: ver ADR-0002 y
> `docs/operacion.md` (lo vigente).

> **Para quien lo ejecute:** se hace tarea a tarea, en orden, con los checks `- [ ]`. Cada tarea termina con
> tests pasando y un commit en la rama `migracion-servidor`. **Nunca push** sin que el usuario lo pida.

**Objetivo:** que el predictor (web + modelo) funcione entero en el servidor, primero en
`https://spire.test.alejandrogs.dev` (solo VPN y casa) y, con el visto bueno del usuario, en público.

**Arquitectura:** un solo contenedor (FastAPI) que sirve las dos páginas originales y `POST /predict`
desde el mismo sitio. Los modelos se **reentrenan aquí** con un script a partir de los datos públicos originales
(no dependen de Google Drive) y se guardan fuera de la imagen, en `/srv/docker/<entorno>/spire/modelos`, montados en
solo lectura. El entrenamiento corre con la misma imagen para que la versión de scikit-learn sea la misma al
entrenar y al predecir.

**Piezas:** Python 3.13, FastAPI + uvicorn, pandas, scikit-learn (ExtraTrees + MaxAbsScaler, como el original),
joblib. Front original (HTML + JS sin frameworks) con Bootstrap 5.1.3 (solo CSS) y la letra Kreon servidas desde aquí.

**Estado de partida (analizado 2026-12-03):** ver `docs/adr/0001-migracion-al-servidor.md`, sección Contexto.

## Reglas para todo el plan

- Estándar: `~/Repos/homelab-ops/estandar/apps.md`. Imagen `python:3.13-slim-trixie`, **UID 10004**, `HEALTHCHECK` a
  `/healthz`, `TZ=Europe/Madrid`, uvicorn 1 proceso con `--proxy-headers --forwarded-allow-ips '*' --no-server-header`.
- compose: `read_only`, `tmpfs /tmp`, `cap_drop: [ALL]`, `no-new-privileges`, `mem_limit`, `pids_limit`, red `web`,
  **sin `ports:`**.
- CSP estricta desde la app: nada de `<script>` ni `style=""` ni `onclick=` en el HTML. Las demás cabeceras, Caddy.
- La app **no guarda nada** de quien la usa: sin base de datos, sin cookies, uvicorn con `--no-access-log` (el
  registro de accesos ya lo lleva Caddy). `joblib.load` ejecuta código: los modelos solo salen del montaje de solo lectura.
- Lo que se puede regenerar no entra en la copia mensual: los datos crudos van en `~/.cache/spire/crudos` (excluido
  de la copia); los modelos, en `/srv/docker/<entorno>/spire/modelos` (pesan poco tras la tarea 2).
- `docs/piezas.md` y los ADR se actualizan en el mismo commit que cambian una pieza.
- Interfaz en **inglés** y con el **aspecto original** (temática del juego), en pruebas. Son excepciones a la sección 5
  del estándar (lo público va con el estilo del portfolio y en dos idiomas): **las decide el usuario antes de la fase 2**.
- Lo original (cuadernos de `Machine_learning/`, `Trainer/`) se queda tal cual en el repo, como historial.

## Preguntas para el usuario antes de la fase 2 (no bloquean las pruebas)

1. ¿Aspecto del juego y solo inglés (excepción al estándar), o estilo del portfolio y dos idiomas con el agente `web`?
2. Imágenes de cartas: ¿desde Fandom en el navegador del visitante (lo que hacía el original), o bajarlas una vez a
   mano y servirlas desde aquí? (el arte es de Mega Crit en los dos casos).
3. ¿Dormir con Sablier (la primera visita espera unos segundos) o siempre encendido (gasta su memoria fija)?
4. ¿Que salga en buscadores?

## Riesgos que vigilar (no los cubre ninguna tarea por sí sola)

1. **Tamaño del modelo:** ExtraTrees con hojas de 1 muestra sobre ~125 000 partidas puede pesar >1 GB por personaje.
   La tarea 2 lo mide y fija `min_samples_leaf` para que los cuatro quepan en ≤ 400 MB de memoria sin perder
   precisión apreciable (R² en datos apartados, como mucho 0,02 por debajo del original).
2. **Nombres que manda el navegador:** una carta o reliquia que no existe en el modelo no debe romper nada (en el
   original, una reliquia desconocida daba error 500). Se ignora.
3. **Entradas enormes o raras** (miles de cartas, vida negativa, textos largos): 422, sin gastar CPU.
4. **Imágenes de la wiki**: la wiki (Fandom) bloquea las descargas automáticas (403 desde el servidor, también con su
   API oficial). Se siguen cargando desde el navegador como en el original, sin `Referer`; si una falla, se ve la
   imagen «no card found» con el nombre. **Decisión pendiente del usuario** (ver ADR).
5. **El Watcher**: en el original se entrenaba con los datos del Silent y sus columnas no cuadraban (fallaba siempre).
   Un test comprueba que cada modelo se entrena con su personaje.

---

### Tarea 1: datos de entrenamiento (`spire.datos`)

**Archivos:** crear `app/spire/__init__.py`, `app/spire/datos.py`, `tests/test_datos.py`, `tests/fixtures/partidas.json`.

**Interfaces que produce:**
- `PERSONAJES: dict[str, str]` → `{"Ironclad": "IRONCLAD", "Silent": "THE_SILENT", "Defect": "DEFECT", "Watcher": "WATCHER"}`
- `URLS_DATOS: list[str]` (las 9 del cuaderno) y `descargar(destino: Path) -> list[Path]` (no vuelve a bajar lo que ya está).
- `cargar_partidas(archivos: list[Path]) -> pd.DataFrame` (columnas del cuaderno: character, cards, relics,
  ascension, floor, max_hp, entering_hp, damage_taken).
- `tabla_personaje(df: pd.DataFrame, personaje: str) -> tuple[pd.DataFrame, pd.Series]` → `X` (max_hp, entering_hp,
  y una columna por carta y reliquia, en orden alfabético, con el **número de copias**) e `y` = `level_asc_floor`.

Mismo resultado que `Machine_learning/Load_data/create_dataset.ipynb`: el mismo filtro de cartas de otros personajes
(`character_keys`), `floor * 100 // 56` y `ascension * 100 + floor`. Hecho con `Counter` por fila y un solo
`DataFrame` (el cuaderno rellenaba celda a celda y tardaba mucho).

- [ ] Test `test_tabla_personaje_cuenta_copias`: con la muestra, una partida con 5 `Strike_R` da `X["Strike_R"] == 5`.
- [ ] Test `test_filtra_cartas_ajenas`: una partida de IRONCLAD con `Blade Dance` no aparece.
- [ ] Test `test_objetivo`: ascensión 20, piso 56 → `y == 2100`.
- [ ] Test `test_columnas_ordenadas`: `X.columns[:2] == ["max_hp", "entering_hp"]` y el resto, cartas y luego reliquias, ordenadas.
- [ ] Implementar, pasar tests, commit.

### Tarea 2: entrenar (`spire.entrenar`)

**Archivos:** crear `app/spire/entrenar.py`, `tests/test_entrenar.py`.

**Interfaces que produce:**
- `Modelo` = dict guardado con joblib en `<modelos>/<personaje>.joblib`:
  `{"columnas": list[str], "scaler": MaxAbsScaler, "modelo": ExtraTreesRegressor, "sklearn": str, "entrenado": str, "r2": float}`.
- `entrenar(X, y, *, n_estimators=100, min_samples_leaf: int) -> Modelo` (`random_state=42`).
- CLI: `python -m spire.entrenar --crudos DIR --modelos DIR [--min-samples-leaf N]` → descarga si falta, entrena los
  cuatro y escribe `metricas.json` (filas, R² con un 20 % apartado, MB en disco por personaje).

- [ ] Test `test_cada_personaje_con_sus_datos`: con la muestra, el modelo del Watcher solo tiene columnas de partidas WATCHER.
- [ ] Test `test_guarda_y_carga`: entrenar con la muestra, guardar, cargar y predecir da un `float`.
- [ ] Implementar y pasar tests.
- [ ] **Medir** con los datos reales (en el contenedor, tarea 4): `min_samples_leaf` = 1 (original), 3, 5, 10. Elegir
      el menor que deje los cuatro modelos en ≤ 400 MB en total con R² ≤ 0,02 por debajo del de 1. (Hecho 2026-12-03: hojas de 5. El límite de 400 MB era de memoria del contenedor y no se
      cumple ni con hojas de 10, que ya dan 519 MB porque Python y scikit-learn ocupan su parte: se queda en el
      límite del compose, medido. Ver ADR-0001.) Apuntar la tabla
      y la elección en el ADR. Commit.

### Tarea 3: API (`spire.prediccion` y `spire.main`)

**Archivos:** crear `app/spire/prediccion.py`, `app/spire/main.py`, `tests/test_api.py`.

**Interfaces que produce:**
- `cargar_modelos(carpeta: Path) -> dict[str, Modelo]` (una vez, al arrancar; el original los cargaba en cada petición).
- `predecir(m: Modelo, max_hp: int, entering_hp: int, opciones: list[list[str]], fijos: list[str]) -> list[float]`:
  una fila por opción con `fijos + opción`, contando copias; los nombres que el modelo no conoce se ignoran.
- `POST /predict` (mismo nombre que el original). Cuerpo:
  `{character, max_hp, entering_hp, card_options?, relics?, relic_options?, cards?}` — exactamente uno de
  `card_options` (con `relics` fijas) o `relic_options` (con `cards` fijas). Límites: `character` uno de los cuatro;
  vidas enteras 1–999 (acepta texto numérico, como manda el `<input>`); hasta 4 opciones; hasta 150 cartas y 60
  reliquias por lista; nombres de hasta 64 caracteres (cabe en 32 KB, el límite que pondrá Caddy). Respuesta: `list[float]`, una por opción. Si no hay modelos: 503.
- `GET /healthz` → `{"ok": true, "modelos": [...]}`. `GET /` → `index.html`, `GET /main.html`, `/static/*`.
- Cabecera `Content-Security-Policy` en todas las respuestas:
  `default-src 'self'; img-src 'self' https://static.wikia.nocookie.net; style-src 'self'; script-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'`.

Corrige dos fallos del original: en el modo reliquias las cartas fijas contaban 1 aunque hubiera 5 copias, y una
reliquia desconocida rompía la petición.

- [ ] Tests (con un modelo diminuto entrenado en la prueba): `test_predict_cartas` (4 opciones → 4 números),
      `test_predict_reliquias`, `test_cuenta_copias_en_modo_reliquias`, `test_nombre_desconocido_se_ignora`,
      `test_personaje_invalido_422`, `test_listas_enormes_422`, `test_vida_fuera_de_rango_422`,
      `test_las_dos_modalidades_a_la_vez_422`, `test_texto_plano_422` (`Content-Type: text/plain`), `test_sin_modelos_503`, `test_csp_en_todas` (incluido `/static/…`),
      `test_solo_csp` (no pone HSTS, X-Frame-Options… que pone Caddy), `test_healthz`.
- [ ] Implementar, pasar tests, commit.

### Tarea 4: imagen, compose de pruebas y entrenamiento real

**Archivos:** crear `app/Dockerfile`, `app/requirements.txt` (versiones fijas), `compose.test.yml`, `Makefile`
(`make test`, `make entrenar-test`, `make publicar-test`), `.dockerignore`.

- Contenedor `test-spire`, imagen `spire:test`, puerto 80 (`sysctls net.ipv4.ip_unprivileged_port_start=0`), red `web`,
  `/srv/docker/test/spire/modelos:/modelos:ro`, `mem_limit` = lo medido + margen (empezar en 768m y ajustar),
  `cpus: "1"`, `pids_limit: 64`, `read_only`, `tmpfs /tmp`, `cap_drop ALL`, `no-new-privileges`.
- Entrenar: `docker run --rm --user 1000:1000 -v ~/.cache/spire/crudos:/crudos -v /srv/docker/test/spire/modelos:/modelos spire:test python -m spire.entrenar --crudos /crudos --modelos /modelos`
  (los archivos quedan de garchy; el contenedor los lee como 10004 porque son 644).
- [ ] Construir, entrenar con los datos reales, rellenar la tabla de la tarea 2 y elegir `min_samples_leaf`.
- [ ] `up -d --wait`; `docker inspect` dice healthy; memoria real (`docker stats --no-stream`) bajo el límite.
- [ ] `curl --interface 10.8.0.1 --resolve spire.test.alejandrogs.dev:443:10.8.0.1 https://spire.test.alejandrogs.dev/healthz` → 200 con los 4 modelos.
- [ ] Commit.

### Tarea 5: web sin código en línea y sin pedir nada fuera salvo las imágenes

**Archivos:** mover `WebApp/{index.html,main.html,css,js,imagenes_extra}` a `app/web/` (con `git mv`); crear
`app/web/vendor/bootstrap-5.1.3.min.css`, `app/web/fonts/kreon-*.woff2` + `LICENSE-kreon.txt`, `tests/test_web.py`.

- Quitar todos los `onclick=`, `onkeyup=`, `onkeydown=` → `addEventListener` en `app.js`. Ningún `style=""`.
- `fetch('/predict')` en vez de `http://localhost:5000/predict`; si falla, mostrar «prediction unavailable» en la
  tarjeta (el original solo lo escribía en la consola). La respuesta ya son números (`list[float]`).
- El nombre del personaje (`?char=`) solo se acepta si es uno de los cuatro y se escribe con `textContent`, no `innerHTML`.
- Rutas de imágenes relativas (`imagenes_extra/…`, no `../WebApp/…`); arreglar los `</button>` que faltan en `index.html`.
- Bootstrap: solo el CSS 5.1.3, comprobado con la huella SRI que ya traía el HTML (`sha384-1BmE4k…`); el JS de
  Bootstrap fuera (no se usa).
- Kreon: añadirla a `homelab-ops/estandar/fuentes/` desde Fontsource (`@fontsource-variable/kreon`, `latin` y
  `latin-ext`) con su OFL y una fila en su README, y copiarla aquí con el mismo nombre.
- Imágenes de cartas y reliquias: `referrerpolicy="no-referrer"` y, si fallan, `nocardfound.png` + el nombre.
- [ ] Tests `test_web.py`: ningún HTML tiene `<script>` en línea, `style=`, ni atributos `on…=`; ninguna URL
      `https://` en `app/web` salvo `static.wikia.nocookie.net`; `app.js` no contiene `localhost`.
- [ ] Bootstrap dibuja algunos iconos con imágenes `data:`: mirar en las capturas si falta alguno y, solo entonces, añadir `data:` a `img-src`.
- [ ] Capturas con Firefox headless de `index.html` y `main.html?char=Ironclad` (y una predicción hecha) a 390 y 1440 de ancho.
- [ ] Probar a mano en `spire.test`: los cuatro personajes; elegir 3 cartas → 4 valores GWI; 3 reliquias → 4 valores.
- [ ] Commit.

### Tarea 6: documentación y revisión

**Archivos:** `README.md` (reescrito: qué es, cómo se levanta y reentrena; lo original abajo), `CLAUDE.md`,
`docs/piezas.md`, `docs/adr/0001-migracion-al-servidor.md`, `docs/operacion.md`; en homelab-ops,
`test/README.md` (sección «Spire Predictor») y la fila de Kreon en `estandar/fuentes/README.md`.

- [ ] `docs/piezas.md` con el formato de la sección 9: servicios de fuera = Fandom (`static.wikia.nocookie.net`,
      navegador) y GitHub (`raw.githubusercontent.com`, servidor, solo al entrenar).
- [ ] `estandar/tests` pasa (copia de Kreon idéntica).
- [ ] Revisión del agente `apps` contra el estándar; arreglar lo que diga. Pedirle que añada a la sección 1 del estándar
      la familia «pública con servidor» si el usuario acepta las excepciones, y que el siguiente UID libre pase a 10005.
- [ ] Commit (en este repo y en homelab-ops).

### Fase 2: publicar (hecha el 2026-12-03, ver «Cómo se publicó» en ADR-0001; sin Sablier, por decisión)

`compose.yml` de producción (`spire`, imagen `spire:local`, modelos en `/srv/docker/spire/modelos`, con Sablier para
que duerma si nadie lo usa); nombre `spire.alejandrogs.dev` en el túnel (API de Cloudflare); bloque
`http://spire.alejandrogs.dev { import public … }` con límite de tamaño de petición y de peticiones por IP a
`/predict` (`request_body max_size 32KB` y `rate_limit` con clave `{client_ip}`, no `{remote_host}`, que por el
 túnel es siempre cloudflared; 20 por minuto), con la skill `caddy-cambio`; comprobar las cabeceras reales con
 `curl -sI` (en pruebas solo lleva `vpn_cabeceras`; en público, `public` + Cloudflare); `cpus: "1"`; `acceso/README.md`, runbook, nota de la vault, piezas del panel
(`PROYECTOS` en `piezas.py` + montaje del `docs/`) y plano de Arquitectura. Después, si el usuario quiere: subir la
rama a GitHub, cambiar el enlace de la demo en el README y en LinkedIn, y añadir el proyecto al portfolio (agente `web`).
