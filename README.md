# 🃏 Slay the Spire Predictor

Predice qué carta o reliquia te conviene coger en *Slay the Spire*, con un modelo de regresión por personaje entrenado
con ~325 000 combates reales. Proyecto final del bootcamp de Data Science y Machine Learning de IDBootcamp (2024).

**Desde 2026-12 corre entero en un servidor propio** (antes, la demo necesitaba arrancar el Flask en tu ordenador):
una app FastAPI que sirve la web y la predicción, con el modelo reentrenado a partir de los datos públicos.

**Demo: https://spire.alejandrogs.dev**

## Cómo trabajar

Necesitas: Python 3 y Docker (ya están en el servidor), y Firefox para `make probar-web`. Todo se hace desde
`~/Repos/spire-predictor`.

| Quiero… | Escribo | Si va bien verás |
|---|---|---|
| Ver todos los comandos | `make` | La lista de comandos |
| Prepararlo la primera vez | `make instalar` | `✔ Listo` |
| Probar que todo funciona | `make test` | `✔ Tests en verde` |
| Revisarlo todo antes de publicar | `make comprobar` | `✔ Todo bien` (construye la imagen: segundos, o ~13 min si toca reentrenar) |
| Verlo en la web de pruebas (VPN o casa) | `make publicar-test` → https://spire.test.alejandrogs.dev | `✔ Pruebas en marcha`; al acabar, `make parar-test` |
| Publicarlo | `make publicar` (responde `s`) | `✔ Publicado` |
| Saber si está encendida o dormida | `make estado` | `spire: Up …` o `Exited …` (dormida, no caída) |
| Probar la web pública como una persona | `make probar-web` | 8 predicciones, imágenes cargadas, `"csp": []` y `"externos": []` |
| Ver errores | `make logs` | Las últimas líneas del registro |

Si algo falla:
- **La web tarda unos segundos la primera vez:** estaba dormida. Es normal.
- **`make test` dice que no encuentra `.venv`:** ejecuta antes `make instalar`.
- **«prediction unavailable» en la web:** mira `make logs`; si dice que faltan modelos, `make reentrenar` y `make publicar`.
- Más casos en `docs/operacion.md`.

Sin Docker (para desarrollar):
- la app: `SPIRE_MODELOS=<carpeta> .venv/bin/uvicorn --app-dir app spire.main:build --factory`;
- entrenar: `.venv/bin/python -m spire.entrenar --crudos <dir> --modelos <dir>` (con `PYTHONPATH=app`).

| Qué | Dónde |
|---|---|
| Datos y entrenamiento | `app/spire/datos.py`, `app/spire/entrenar.py` (hacen lo mismo que los cuadernos de `Machine_learning/` y `Trainer/`) |
| API | `app/spire/main.py` (`POST /predict`, `GET /healthz`) y `app/spire/prediccion.py` |
| Web | `app/web/` (las páginas originales, sin código en línea; no pide nada fuera: imágenes en `docs/imagenes.md`) |
| Manejo diario | `docs/operacion.md` · piezas: `docs/piezas.md` · decisiones: `docs/adr/` · plan: `docs/plan-migracion.md` |

---

## Proyecto original (2024)

Este proyecto predice las mejores opciones de cartas y reliquias en el juego *Slay the Spire* utilizando modelos de regresión entrenados con datos específicos de cada personaje.

### 📂 Estructura del Proyecto

### 🔍 Machine Learning
Contiene los scripts para el análisis exploratorio, web scraping y la creación de los datasets de los combates de cada personaje.

- **EDA**: Incluye diccionarios de cada personaje con sus cartas, reliquia inicial, vida inicial, etc. Además, contiene el análisis exploratorio y una prueba rápida de entrenamiento y predicción de un modelo de regresión.
  
- **Load_data**: Contiene los scripts de web scraping que extraen de la wiki del juego todas las imágenes de las cartas y reliquias. También incluye un script con funciones para crear datasets completamente limpios y preparados con las variables deseadas.

### 🏋️ Trainer
Incluye el script que entrena el modelo de regresión para cada personaje y lo exporta para poder cargarlo posteriormente en la Webapp.

### 🌐 Webapp
Contiene todo lo necesario para que la interfaz de la web y el servidor funcionen conjuntamente.

- **🎨 css**: Contiene el estilo de la web.
  
- **🖼️ imagenes_extra**: Incluye imágenes sueltas (como el logo).

- **💻 flask**: Script del servidor que recibe peticiones desde JavaScript. Según el personaje elegido, carga su modelo correspondiente y realiza predicciones basadas en 4 listas de cartas o reliquias, mostrando en la web los valores que facilitan la elección.

- **📜 js**: Contiene todas las funciones de la web, incluidas las que envían peticiones POST a nuestro servidor Flask. También incluye diccionarios de personajes con sus cartas y reliquias.

- **🏠 index.html**: Página de inicio de la web donde se escoge el personaje.

  ![Captura de pantalla de index.html](./app/web/imagenes_extra/index_image.png)

- **📊 main.html**: Dashboard principal donde se muestran las características iniciales del personaje. Permite actualizar la vida y las cartas para hacer predicciones basadas en la situación de la partida.

  ![Captura de pantalla de main.html](./app/web/imagenes_extra/main_image.png)

### 🚀 Instalación (original, ya no aplica)

1. Clona este repositorio.
2. Instala las dependencias necesarias con `pip install -r requirements.txt` (ese archivo nunca estuvo en el repo; hoy, ver «Cómo se levanta»).
3. Ejecuta el servidor Flask: `python flask/app.py`.
4. Abre `index.html` en tu navegador para comenzar.

### 🎬 Demo (original, DriveToWeb ya no existe)

(Para que funcione, antes tienes que descargar todo lo que se encuentra en este [enlace](https://drive.google.com/drive/folders/1Mwjcs4cMMV7hT14UV3fOFhVuX-5L6Mgh?usp=sharing) y ejecutar el archivo app.py)
Una vez tengas los archivos necesarios, puedes ver una demo del proyecto [aquí](https://slaythespirepredictor1.on.drv.tw/Bootcamp/Proyecto_Final/Webapp/).

---

¡Gracias por usar *Slay the Spire Predictor*! 🎮
