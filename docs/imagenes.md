# Imágenes de cartas y reliquias

La web **no pide nada fuera de este servidor**: tampoco las imágenes. Antes las cargaba el navegador desde Fandom
(`static.wikia.nocookie.net`), con lo que cada visitante avisaba a Fandom de que estaba en esta web. Desde el
2026-12-03 están en el servidor (ADR-0002).

| Qué | Dónde |
|---|---|
| Imágenes (484: 323 cartas + 161 reliquias, WebP) | `/srv/docker/spire/imagenes/{cartas,reliquias}/<nombre>.webp` |
| En el contenedor | `/app/web/img`, en solo lectura (lo montan `compose.yml` y `compose.test.yml`; una sola copia) |
| Qué nombre tiene cada una y de qué archivo sale | `docs/imagenes.json` (manifiesto) |
| Rutas que usa la web | `app/web/js/characters_dict.js` y `relics_dict.js` (`img/cartas/…`, `img/reliquias/…`) |
| Script que las baja | `scripts/bajar_imagenes.py` |

## De dónde salen

Se bajaron **una vez** de la wiki de la comunidad en wiki.gg (`slaythespire.wiki.gg`). Su `robots.txt` permite el
acceso general y pide no usar el contenido para entrenar IA: aquí no se hace, solo se muestra cada carta junto a
su predicción.

El script:
- se identifica con un `User-Agent` honesto;
- va despacio (una petición cada 0,5 s);
- solo acepta PNG de menos de 3 MB;
- reduce las cartas a 340 px de ancho y guarda todo en WebP.

Con eso, en vez de unos 100 MB de originales quedan unos pocos MB.

El arte es de Mega Crit (el estudio del juego). Se usa como en la wiki, para identificar cada carta en una demo
sin ánimo de lucro.

## Rehacerlas o añadir una

```bash
cd ~/Repos/spire-predictor
.venv/bin/pip install -r requirements-dev.txt      # trae Pillow
.venv/bin/python -I scripts/bajar_imagenes.py docs/imagenes.json /srv/docker/spire/imagenes --solo-comprobar
.venv/bin/python -I scripts/bajar_imagenes.py docs/imagenes.json /srv/docker/spire/imagenes
```

Lo que ya está no se vuelve a bajar: para rehacer una, bórrala antes. Si falta alguna, la web pone la silueta
de carta (`imagenes_extra/nocardfound.png`) y la predicción funciona igual.
