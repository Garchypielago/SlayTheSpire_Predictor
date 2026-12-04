# Operación

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Código | `~/Repos/spire-predictor` (`app/spire` = Python, `app/web` = páginas) |
| Producción | `https://spire.alejandrogs.dev` (público) → contenedor `spire` (`compose.yml`), **bajo demanda** (Sablier) |
| Pruebas | `https://spire.test.alejandrogs.dev` (solo VPN y casa) → contenedor `test-spire` (`compose.test.yml`), apagado si no se usa |
| Modelos | **dentro de la imagen** (`/modelos`), entrenados al construirla (ADR-0002). Una sola copia en disco para pruebas y producción |
| Red | solo `spire-interna` (sin salida a internet; la crea `homelab-ops/stack` con Caddy). Si falta: `docker compose … up -d caddy` en el stack |
| Imágenes de cartas y reliquias | `/srv/docker/spire/imagenes` (unos pocos MB; `docs/imagenes.md`), montada en solo lectura en los dos |

Ya no existen `/srv/docker/spire/modelos`, `/srv/docker/test/spire/modelos` ni `~/.cache/spire`.

**Grupo y cómo se publica**: **pesada** (`homelab-ops/estandar/apps.md`, sección 10; confirmado por el usuario el 2026-12-04). Construir entrena
modelos (~13 min, ~4 GB). Se publica **a mano desde el servidor**: `make test`, `make publicar-test`, probar y
`make publicar`. GitHub es escaparate y copia: subir a `main` no publica nada.

## Tareas

```bash
cd ~/Repos/spire-predictor
make test            # tests (necesita .venv: python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt -r requirements-dev.txt)
make publicar-test   # construye la imagen y enciende test-spire (apágalo luego: make parar-test)
make publicar        # construye la imagen y pone en marcha spire (Sablier la apagará si nadie entra)
make reentrenar      # reconstruye sin caché: vuelve a entrenar (~13 min, ~4 GB de memoria); luego make publicar
```

Construir solo vuelve a entrenar si cambian `app/requirements.txt`, `app/spire/datos.py` o `app/spire/entrenar.py`.
Lo demás (web, `main.py`, `prediccion.py`) se reconstruye en segundos.

## Encendido bajo demanda

Funciona igual que JobBot y Jellyfin (`homelab-ops/ondemand/README.md`):
- Caddy pregunta a Sablier antes de cada petición (`import ondemand_wait spire`).
- Si `spire` está apagado, Sablier lo enciende y retiene la petición hasta que la app está sana (unos 8 s).
- Pasados 30 minutos sin peticiones, la apaga.
- En el panel aparece **dormida** (anillo azul), no caída.

```bash
docker ps -a --filter label=sablier.group=spire   # ¿encendida o dormida?
docker logs --since 10m sablier                    # si no despierta
```

## Comprobar

```bash
curl -s https://spire.alejandrogs.dev/healthz     # la despierta si dormía
# {"ok":true,"modelos":["Defect","Ironclad","Silent","Watcher"]}
python3 -I scripts/recorrido_firefox.py https://spire.alejandrogs.dev /tmp 390
# debe dar 8 predicciones, todas las imágenes cargadas y "csp": []
```

## Cuándo hay que reentrenar

Los modelos guardados solo se pueden cargar con la **misma** versión de scikit-learn y numpy con la que se
entrenaron. Como se entrenan dentro de la imagen, cambiar `app/requirements.txt` ya rehace esa capa sola. En
`/modelos/metricas.json`, dentro del contenedor, están la versión, los ajustes y la precisión.

## Si algo va mal

- La web tarda unos segundos la primera vez → es normal: estaba dormida.
- `/healthz` dice `"ok": false` → la imagen no tiene modelos: `make reentrenar && make publicar`.
- Las predicciones dicen «prediction unavailable» → `docker logs spire`. No hay registro de accesos, a propósito:
  solo salen errores.
- Falta una imagen de carta → sale la silueta. Para rehacerla, mira `docs/imagenes.md`.

## Probar la web como una persona

`scripts/recorrido_firefox.py` abre Firefox sin ventana (Marionette, sin instalar nada) y hace esto:
- elige tres cartas y tres reliquias pulsando las sugerencias;
- añade una carta al mazo;
- pide las dos predicciones;
- guarda una captura.
