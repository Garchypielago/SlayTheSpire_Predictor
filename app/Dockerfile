FROM python:3.13-slim-trixie
# Usuario sin privilegios (UID fijo del estándar: homelab-ops/estandar/apps.md, sección 2).
RUN useradd --system --uid 10004 --no-create-home --shell /usr/sbin/nologin spire
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Modelos dentro de la imagen (ADR-0002): se entrenan aquí, con la misma scikit-learn que predice, y no existen en
# ningún otro sitio. Esta capa solo se rehace si cambian requirements.txt, datos.py o entrenar.py; pruebas
# (spire:test) y producción (spire:local) comparten la misma capa, así que en disco hay una sola copia (~185 MB).
# Los datos de partidas (~150 MB, GitHub, huella sha256 comprobada) se bajan y se borran en el mismo paso.
# Tarda ~13 min y necesita ~4 GB de memoria. Forzar un reentreno: make reentrenar.
COPY spire/__init__.py spire/datos.py spire/entrenar.py ./spire/
RUN python -m spire.entrenar --crudos /tmp/crudos --modelos /modelos --sin-medir \
 && rm -rf /tmp/crudos && chmod -R a+rX /modelos

COPY spire ./spire
COPY web ./web
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Europe/Madrid SPIRE_MODELOS=/modelos PORT=8000
USER 10004
EXPOSE 8000
# start-interval: mientras arranca, mira cada segundo; así Sablier lo ve sano en cuanto ha cargado (~8 s).
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --start-interval=1s CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/healthz',timeout=4)"
# Sin registro de accesos: no guardamos nada de quien la usa (el registro lo lleva Caddy).
CMD ["sh", "-c", "exec uvicorn spire.main:build --factory --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers --forwarded-allow-ips '*' --no-server-header --no-access-log"]
