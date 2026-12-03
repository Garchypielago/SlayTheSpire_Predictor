FROM python:3.13-slim-trixie
# Usuario sin privilegios (UID fijo del estándar: homelab-ops/estandar/apps.md, sección 2).
RUN useradd --system --uid 10004 --no-create-home --shell /usr/sbin/nologin spire
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY spire ./spire
COPY web ./web
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Europe/Madrid SPIRE_MODELOS=/modelos PORT=8000
USER 10004
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/healthz',timeout=4)"
# Sin registro de accesos: no guardamos nada de quien la usa (el registro lo lleva Caddy).
CMD ["sh", "-c", "exec uvicorn spire.main:build --factory --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers --forwarded-allow-ips '*' --no-server-header --no-access-log"]
