# ADR-0002 · Nada pedido fuera, una sola copia de los modelos y encendido bajo demanda

- **Estado**: aceptada (2026-12-03)
- **Fecha**: 2026-12-03
- **Cambia**: las decisiones 2 y 3 de «Decisiones para publicarla» en ADR-0001
- **Relacionado**: `docs/imagenes.md`, `homelab-ops/ondemand/README.md`

## Contexto

Al día siguiente de publicarla, el usuario pidió tres cambios:

1. Que el servidor no pida cosas a sitios de fuera sin necesidad. Hasta entonces la web hacía que el navegador de cada
   visitante bajase las imágenes de Fandom.
2. No tener el modelo repetido. Había dos copias de los modelos (~185 MB cada una): pruebas en
   `/srv/docker/test/spire/modelos` y producción en `/srv/docker/spire/modelos`. Además estaban los datos de partidas
   en `~/.cache/spire` (~150 MB) y los modelos entraban en la copia mensual.
3. Que se encienda al recibir una visita, como JobBot y Jellyfin, en vez de ocupar ~750 MB de memoria todo el día.

## Decisión

1. **Imágenes en el servidor.** Se bajan una sola vez de la wiki de la comunidad en wiki.gg, que permite el acceso
   automático; Fandom lo bloquea. Las cartas se reducen y se guardan en WebP, en total unos pocos MB, en
   `/srv/docker/spire/imagenes`. Pruebas y producción montan esa carpeta en solo lectura. La CSP queda en
   `img-src 'self'`: el navegador ya no puede pedir imágenes a nadie más. Detalle en `docs/imagenes.md`.
2. **Modelos dentro de la imagen de Docker.** Se entrenan en un paso del `Dockerfile` con la misma scikit-learn que
   predice. Los datos de partidas se bajan de GitHub (con su huella sha256) y se borran en el mismo paso. Ventajas:
   - Docker guarda esa capa una sola vez aunque la usen `spire:local` y `spire:test`, así que en disco hay una sola
     copia;
   - no hay carpetas de modelos ni datos en el servidor;
   - los modelos no entran en la copia mensual: se pueden regenerar;
   - quedan dentro de la imagen, de root y en solo lectura. Como `joblib.load` ejecuta código, nadie puede
     cambiarlos desde fuera.

   La capa solo se rehace si cambian `requirements.txt`, `datos.py` o `entrenar.py`. Rehacerla cuesta unos 13 minutos
   y unos 4 GB de memoria mientras se construye.
3. **Sablier, como JobBot y Jellyfin.** Etiquetas `sablier.enable`/`sablier.group: spire` y `restart: unless-stopped`.
   En Caddy se usa `import ondemand_wait spire` para todo, también para las páginas, y no `ondemand_page`. Motivos:
   - la página «Arrancando…» de Sablier está en español y con el estilo del panel;
   - llevaría la CSP de Spire, que no permite su script en línea;
   - el arranque es corto: unos 8 s, medido; la `HEALTHCHECK` mira cada segundo mientras arranca
     (`--start-interval=1s`);
   - con la espera, la primera visita simplemente tarda un poco más, y `/predict` también funciona si el contenedor
     se había dormido con la página abierta.

   Se apaga tras 30 minutos sin peticiones.

4. **Sin salida a internet** (2026-12-04, a petición del usuario). `spire` solo está en la red `spire-interna`
   (`internal: true`, la define `homelab-ops/stack` junto a Caddy). Caddy la alcanza, pero ella no tiene puerta de
   enlace: aunque alguien encontrase un fallo, no podría «llamar a casa». Comprobado: las peticiones a
   `example.com`, `github.com` y `1.1.1.1` desde el contenedor fallan. Construir la imagen sí sale a internet (para
   bajar las partidas), porque la construcción no usa esa red.

## Alternativas descartadas

- **Hotlink a wiki.gg**: es lo mismo que con Fandom, porque cada visitante avisa a un tercero.
- **Imágenes dentro de la imagen de Docker**: se podría, pero así se renuevan sin reconstruir y no se mezclan con el
  código.
- **Modelos en una sola carpeta compartida**: quita la copia doble, pero no los datos de entrenamiento ni la copia
  mensual. Además deja los modelos en una carpeta que se puede escribir desde el usuario `garchy`.
- **`ondemand_page`**: descartada por los motivos de idioma y CSP de arriba.

## Consecuencias

- La primera visita tras 30 minutos de silencio tarda unos 8 s más. Las siguientes van como antes.
- Reconstruir sin caché (`make reentrenar`) tarda unos 13 minutos. Una construcción normal reutiliza la capa.
- Si se borra la caché de Docker con `docker builder prune` o `docker system prune -a`, el siguiente `make imagen`
  vuelve a entrenar. Los modelos de la imagen en uso no se pierden.
- La CSP está en dos sitios (app y Caddy) y las dos dicen ahora `img-src 'self'`.
