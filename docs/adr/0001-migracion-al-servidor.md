# ADR-0001 · Migrar el predictor al servidor como una sola app con su modelo reentrenado aquí

- **Estado**: aceptada para pruebas (2026-12-03); lo público espera al usuario (preguntas al final)
- **Fecha**: 2026-12-03
- **Relacionado**: `docs/plan-migracion.md`, `homelab-ops/estandar/apps.md`

## Contexto

Proyecto final del bootcamp de data science (IDBootcamp, diciembre de 2024). Analizado el 2026-12-03:

- La **web** estaba en DriveToWeb (`slaythespirepredictor1.on.drv.tw`), un servicio que servía páginas desde Google
  Drive y que ya no responde.
- La **predicción nunca estuvo en internet**: el JavaScript llamaba a `http://localhost:5000/predict`, así que solo
  funcionaba si quien visitaba se bajaba los modelos de una carpeta de Google Drive y arrancaba el Flask en su equipo.
- Los modelos y datos no estaban en el repo (`.gitignore`), solo en esa carpeta de Drive.
- Fallos encontrados: el Watcher se entrenaba con los datos del Silent (y sus columnas no cuadraban: fallaba
  siempre); en el modo reliquias las cartas del mazo contaban 1 aunque hubiera 5 copias; una reliquia desconocida daba
  error 500; Flask en modo `debug=True` (ejecutar código a distancia si se publicaba así); faltaban tres `</button>`.
- Pedía a terceros Google Fonts, Bootstrap (jsdelivr) y unas 480 imágenes de la wiki de Fandom.

## Decisión

1. **Una sola app** (FastAPI, como el estándar) que sirve las dos páginas originales y `POST /predict` desde el mismo
   sitio. Mismo contrato que el Flask; las columnas del modelo viajan dentro de cada modelo.
2. **Reentrenar aquí** con los mismos datos públicos (9 JSON de GitHub, con huella sha256), el mismo filtro, columnas
   y objetivo que los cuadernos (comprobado: las columnas salen idénticas a las que tenía escritas el Flask), y el
   mismo algoritmo (MaxAbsScaler + ExtraTrees, 100 árboles, `random_state=42`). Se entrena con la misma imagen que
   predice, para que scikit-learn sea la misma.
3. **Hojas de al menos `min_samples_leaf` partidas** en vez de 1 (ver medidas): el original, con hojas de 1, crece
   hasta un árbol por partida y no cabe en memoria de forma razonable.
4. Letras y Bootstrap servidos desde casa; **imágenes de cartas desde Fandom en el navegador**, sin `Referer`
   (Fandom bloquea con 403 las descargas desde el servidor, también con las direcciones que da su API oficial; desde un
   navegador cargan bien: comprobado con Firefox).
5. **Aspecto e idioma originales** (temática del juego, en inglés) en pruebas.

### Medidas del modelo (2026-12-03, scikit-learn 1.9.1)

Ironclad (el personaje con más partidas: 125 134 y 401 columnas), entrenado con el 80 % y medido con el 20 % apartado;
MB = archivo joblib comprimido de ese modelo. 100 árboles, `random_state=42`, como el original.

| Hojas de al menos | R² | MB en disco | Entrenar |
|---|---|---|---|
| 1 (el original) | 0,976 | 223 | 6 min |
| 3 | 0,968 | 102 | 5 min |
| **5 (elegida)** | **0,959** | **63** | 5 min |
| 10 | 0,944 | 32 | 5 min |

Regla fijada en el plan antes de medir: el menor tamaño que no pierda más de 0,02 de R² frente al original → **5**
(pierde 0,016). Con hojas de 1, solo Ironclad pide más de 1 GB de memoria más al cargarse. Con hojas de 10, los cuatro
modelos juntos ocupan 97 MB en disco y el contenedor se queda en 519 MB de memoria (pico medido en su cgroup).
Entrenados los cuatro con hojas de 5 (en el contenedor, `metricas.json`): R² Ironclad 0,959 · Silent 0,970 ·
Defect 0,967 · Watcher 0,960; 185 MB en disco. **Memoria del contenedor: 747 MB** (memoria propia, sin caché de archivos,
leída de su cgroup), así que su límite pasa de 768 MB a 1 GB. Si se prefiere gastar menos (p. ej. siempre encendida),
las hojas de 10 dejan el contenedor en ~520 MB a cambio de 0,015 de R²: `make entrenar-test` con `--min-samples-leaf 10`.

El objetivo (`level_asc_floor` = ascensión × 100 + piso en 0–100) depende mucho de la ascensión, que se deduce del
mazo y la vida; por eso el R² sale tan alto: no es «acierta el 96 % de las veces». La web lo divide entre 21 («GWI»).

## Alternativas consideradas

| Opción | A favor | En contra |
|---|---|---|
| Mantener Flask tal cual, solo cambiar `localhost` | menos cambios | fuera del estándar; `debug=True`; recargaba el modelo en cada petición; sin validar lo que llega |
| Bajar los `.pkl` de Google Drive | mismo modelo exacto | versión de scikit-learn desconocida (cargar un pickle de otra versión falla o, peor, va mal); el Watcher seguía roto; `joblib.load` de un archivo de fuera ejecuta código |
| Servir copias de las imágenes desde casa | nadie de fuera ve al visitante | el servidor no puede bajarlas (403); el arte es de Mega Crit y habría que alojar 480 copias |
| Pasar la web al estilo del portfolio | encaja con el resto de lo público | deja de parecerse al proyecto que se enseña en LinkedIn; trabajo del agente `web` |

## Consecuencias

- La demo funciona entera en el servidor, sin depender de Drive ni del equipo de quien visita.
- Las predicciones no son idénticas a las del original (otra versión de scikit-learn, hojas más grandes, fallos
  corregidos); la precisión está medida arriba.
- Fandom se entera de la IP de quien mira una carta, y si cambia sus direcciones las imágenes dejan de verse.
- La web original no se adaptaba al móvil. Desde el 2026-12-03 sí: hasta 768 px todo va en una columna (solo CSS, con media queries); por encima se ve exactamente igual que antes.
- Revisar si se cambia scikit-learn o numpy (hay que reentrenar) o si Fandom corta las imágenes.

### Pendiente de decidir (usuario), antes de hacerla pública

1. ¿Aspecto del juego y solo inglés (excepción a la sección 5 del estándar) o estilo del portfolio y dos idiomas?
2. Imágenes: ¿Fandom desde el navegador, o bajarlas a mano una vez y servirlas desde aquí?
3. ¿Dormir con Sablier (la primera visita espera a que carguen los modelos) o siempre encendida?
4. ¿Que la encuentren los buscadores?
5. ¿Adaptarla al móvil? (mucha gente abrirá el enlace de LinkedIn en el teléfono)
