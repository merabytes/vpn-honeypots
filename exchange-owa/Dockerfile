# syntax=docker/dockerfile:1
# Imagen del decoy de Exchange / Outlook Web App para ECS Fargate (arm64): sitio `outlook`, outlook.merabytes.com.
#
# Delante, en la misma tarea, va el WAF de Sentra (modo monitor): el ALB le pasa el
# tráfico y él lo reenvía a 127.0.0.1:8080, con el visitante al final de
# X-Forwarded-For. La construye y la despliega .github/workflows/deploy.yml.
#
#   docker build --platform linux/arm64 -t decoy-outlook exchange-owa
#   docker run --rm -p 8080:8080 decoy-outlook
#
# Python el de .python-version, fijado por digest (índice multiarquitectura).
FROM python:3.14-slim@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76

# HONEYPOT_LOG_FILES=0: cada evento sale por stdout (CloudWatch); el disco del
# contenedor se pierde con la tarea, así que no se escriben honeypot.log/creds.log.
# HONEYPOT_PUBLIC_SCHEME=https: el ALB termina TLS y al WAF le llega en claro.
# GEOIP_ENABLED=0: ip-api.com gratis solo va por HTTP (puerto 80) y las tareas de
# merabytes-sites solo salen por 443; con la consulta encendida, cada captura
# tardaría 4 s en contestar (el timeout) y se quedaría igual sin geo. La IP va en
# cada evento: se geolocaliza después.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HONEYPOT_LOG_FILES=0 \
    HONEYPOT_PUBLIC_SCHEME=https \
    GEOIP_ENABLED=0

# curl, para el HEALTHCHECK de abajo y la prueba del workflow antes de subir la imagen.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Sólo lo que necesita el servidor: requests es de download.py, que no viaja.
COPY requirements.txt ./
RUN grep -E '^(flask|uvicorn|a2wsgi)([<>=!~ ]|$)' requirements.txt > /tmp/server.txt \
    && pip install -r /tmp/server.txt \
    && rm /tmp/server.txt

COPY app.py asgi.py ./
COPY static_cache ./static_cache

# Sin root, y sin poder escribir en /app.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin decoy
USER 10001:10001

EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8080/healthz || exit 1

# Mismo servidor que en run.sh (uvicorn + a2wsgi), con estas diferencias:
#  · --no-proxy-headers: la IP del visitante la saca app.py (_client_ip), que sólo
#    cree a X-Forwarded-For si quien conecta es el WAF de la tarea.
#  · --timeout-keep-alive 65: el WAF reutiliza conexiones hasta 30 s; si uvicorn las
#    cerrara antes (5 s en run.sh) habría carreras y 502. El visitante habla con el
#    ALB, así que este valor no se ve desde fuera.
#  · un solo proceso (los hilos de a2wsgi atienden en paralelo): las líneas de stdout
#    no se mezclan entre procesos. Para más, más tareas.
#  · sin access log: el registro son los eventos de app.py y el log del WAF.
CMD ["uvicorn", "asgi:app", \
     "--host", "0.0.0.0", "--port", "8080", \
     "--no-server-header", "--no-date-header", "--no-proxy-headers", \
     "--timeout-keep-alive", "65", "--no-access-log", "--log-level", "warning"]
