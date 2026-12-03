# Operación

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Código | `~/Repos/spire-predictor` (`app/spire` = Python, `app/web` = páginas) |
| Producción | `https://spire.alejandrogs.dev` (público) → contenedor `spire` (`compose.yml`), modelos en `/srv/docker/spire/modelos` |
| Pruebas | `https://spire.test.alejandrogs.dev` (solo VPN y casa) → contenedor `test-spire` (`compose.test.yml`) |
| Modelos de pruebas | `/srv/docker/test/spire/modelos` (de garchy, el contenedor los lee en solo lectura) |
| Datos para entrenar | `~/.cache/spire/crudos` (~150 MB; fuera de la copia mensual: se pueden volver a bajar) |

## Tareas

```bash
cd ~/Repos/spire-predictor
make test            # tests (necesita .venv: python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt -r requirements-dev.txt)
make publicar-test   # reconstruye la imagen y reinicia test-spire
make entrenar-test   # reentrena los 4 modelos con la imagen de pruebas (baja los datos si faltan); luego:
docker restart test-spire   # los modelos se cargan al arrancar
```

Producción: probar primero en pruebas y después `make publicar` (copia los modelos de pruebas y reconstruye `spire`).
Si cambian los modelos, `make publicar` y listo (se cargan al arrancar).

Comprobar sin el móvil:

```bash
curl -s --interface 10.8.0.1 --resolve spire.test.alejandrogs.dev:443:10.8.0.1 https://spire.test.alejandrogs.dev/healthz
# {"ok":true,"modelos":["Defect","Ironclad","Silent","Watcher"]}
```

## Cuándo hay que reentrenar

Los modelos guardados solo se pueden cargar con la **misma** versión de scikit-learn y numpy con la que se
entrenaron (`app/requirements.txt`). Si se cambia alguna: `make entrenar-test` y reiniciar. `metricas.json`, junto a
los modelos, dice con qué versión y ajustes se entrenaron y su precisión.

## Si algo va mal

- `/healthz` dice `"ok": false` → no hay modelos en la carpeta: `make entrenar-test`.
- Las predicciones dicen «prediction unavailable» → `docker logs test-spire` (sin registro de accesos a propósito:
  solo salen errores).
- No se ven las imágenes de cartas → Fandom no responde o ha cambiado las direcciones; la predicción va igual.

## Probar la web como una persona

`scripts/recorrido_firefox.py` abre Firefox sin ventana (Marionette, sin instalar nada), elige tres cartas y tres
reliquias pulsando las sugerencias, añade una carta al mazo, pide las dos predicciones y guarda una captura:

```bash
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' test-spire)
python3 -I scripts/recorrido_firefox.py http://$IP /tmp 1920
# debe dar 8 predicciones, todas las imágenes cargadas y "csp": []
```
