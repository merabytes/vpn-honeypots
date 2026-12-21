# Honeypot Outlook Web App / Exchange Server

Copia estática de un Exchange Server (OWA + ECP + los servicios de Autodiscover,
EWS, ActiveSync, MAPI, OAB, RPC y PowerShell) que se sirve tal cual y guarda las
credenciales que le llegan al POST del logon. No hace proxy contra el original:
todo sale de `static_cache/`, así que no hay tráfico hacia el sistema real ni
depende de que esté levantado.

El honeypot es agnóstico de marca. Al capturar, el host original se sustituye por
el marcador `{{HOST}}` y los nombres internos del front-end (`X-FEServer`, p. ej.
`MAILFE07`) por `{{FESERVER}}`; en cada petición `app.py` reescribe el host al
que estén entrando y genera un `X-FEServer` neutro. El mismo `static_cache/` sirve
para cualquier dominio.

## Puesta en marcha

La primera vez crea `.venv/` e instala `requirements.txt`; después arranca
directo.

```bash
bash run.sh --dev     # uvicorn en :8445 con autoreload (desarrollo)
bash run.sh           # uvicorn en :443, 4 workers      (producción)
```

`PORT` y `WORKERS` cambian el bind de producción (`443` y `4` por defecto). En los
dos modos la app WSGI se sirve con uvicorn a través del puente ASGI de `asgi.py`
con `--no-server-header --no-date-header`: así las únicas `Server` y `Date` que
salen son las de `app.py` (`Microsoft-IIS/10.0`, como el original) y no aparece ni
un `Server: uvicorn`.

## Capturar otro Exchange

```bash
python3 download.py --host mail.miempresa.com
```

Descarga la página de logon y todo lo que cuelga de ella —HTML, CSS, JS, imágenes
y fuentes— y, sobre todo, graba el **fingerprint completo**: la cadena de
redirección, las páginas de logoff/error y los endpoints que responden 401 con
`WWW-Authenticate`. Cada recurso se guarda en `static_cache/` con su mismo path,
su código de estado y sus cabeceras (en `_meta.json`). Sólo hace GET/POST pasivos
del mismo host; los recursos de terceros se dejan apuntando fuera, como el
original.

La versión de OWA (`X-OWA-Version` y las rutas `/owa/auth/<versión>/...`) se toma
del propio portal. Si la captura es de otra versión, basta con que coincidan el
HTML y las rutas de assets, que viajan juntos.

## Qué se replica

Medido 1:1 contra un Exchange Server 2019 (`X-OWA-Version: 15.2.2562.17`,
`Microsoft-IIS/10.0`):

- **La cadena de logon**: `/` → `302 /owa/` → `302 /owa/auth/logon.aspx?url=…&reason=0`,
  con el juego de cabeceras exacto de cada salto (el redirect de raíz lo hace IIS
  y lleva `x-requestid` + `X-FEServer`, pero no `X-OWA-Version`; `/owa/` sí añade
  `X-OWA-Version`, `X-Powered-By` y la CSP `; script-src-attr 'none'`; `/ecp/`
  añade además `X-AspNet-Version`).
- **La página de logon** real, con su form a `/owa/auth.owa`
  (`username`, `password`, `destination`, `flags`, `forcedownlevel`,
  `passwordText`, `isUtf8`).
- **El bucle de error**: un POST con credenciales se captura y redirige de vuelta
  al logon con `reason=2` («The user name or password that you entered isn't
  correct»), igual que el original ante credenciales inválidas.
- **El fingerprint de los servicios**: `/autodiscover/`, `/ews/`,
  `/Microsoft-Server-ActiveSync`, `/mapi/`, `/oab/`, `/rpc/` y `/powershell`
  responden `401` con **cada esquema `WWW-Authenticate` en su propia línea**
  (`Negotiate`, `NTLM`, `Basic realm="<host>"`, `Kerberos` según el endpoint) y
  con `X-OWA-Version`/`X-FEServer`. Es justo lo que un escáner (Shodan, Nuclei,
  recon de ProxyLogon/ProxyShell) mira para identificar un Exchange.
- **La grafía de las cabeceras**: `request-id` en minúsculas, `X-OWA-Version`,
  `X-FEServer`, `X-Powered-By`, `X-AspNet-Version`, `WWW-Authenticate` con la
  capitalización exacta del original (lo pone `asgi.py` al cruzar a ASGI).
- **El 404 de IIS**.

Lo que **no** se replica: el buzón tras un login correcto. Un login nunca es
correcto: siempre vuelve al logon con el error, como el original ante credenciales
inválidas.

## Dónde quedan las capturas

Ambos ficheros son JSON por línea:

| Fichero | Contenido |
| --- | --- |
| `honeypot.log` | Todos los eventos: cada request y cada captura |
| `creds.log` | Sólo los eventos `CREDENTIAL_CAPTURE` |

```json
{"ts": "2026-12-11T10:08:01Z", "event": "CREDENTIAL_CAPTURE",
 "path": "/owa/auth.owa", "ip": "203.0.113.7",
 "username": "DOMINIO\\ana.lopez", "password": "…",
 "extra_fields": {"flags": "4", "destination": "https://…/owa/"},
 "geo": {"city": "Madrid"}}
```

`tail_log.py` los muestra en vivo ya formateados.

Además, cada evento sale por **stdout** como una línea JSON sin prefijo. En ECS
es el registro de verdad (va a CloudWatch y el contenedor no escribe en disco,
`HONEYPOT_LOG_FILES=0`); la `ip` es la del visitante que dice el WAF, no la del
socket (ver `HONEYPOT_TRUSTED_PROXIES`).

## Variables de entorno

| Variable | Por defecto | Para qué |
| --- | --- | --- |
| `PORT` | `443` | Puerto de producción |
| `WORKERS` | `4` | Workers de uvicorn |
| `OWA_VERSION` | `15.2.2562.17` | Versión que se anuncia en `X-OWA-Version` |
| `OWA_FESERVERS` | `EXCH-FE01,EXCH-FE02` | Nombres de front-end (neutros) que rota `X-FEServer` |
| `OWA_ARR` | `1` | Anunciar ARR (`X-Powered-By: ARR/x.x`); Wappalyzer lo lee como IIS |
| `OWA_ARR_VERSION` | `3.0` | Versión de ARR que se anuncia |
| `GEOIP_ENABLED` | `1` | Geolocalizar la IP de cada captura (ip-api.com, por HTTP). `0` en la imagen de ECS |
| `TELEGRAM_BOT_TOKEN` | — | Token del bot (BotFather) para avisar de cada captura |
| `TELEGRAM_CHAT_ID` | — | Id del grupo destino (p. ej. `-1001234567890`) |
| `TELEGRAM_TOPIC_ID` | — | Id del topic, si el grupo es de tipo foro (`message_thread_id`) |
| `HONEYPOT_DATA_DIR` | la carpeta del proyecto | Dónde escribir los logs (en Vercel, `/tmp`) |
| `HONEYPOT_DEBUG` | — | `1` saca por el log los fallos accesorios (Telegram, geo, disco) |
| `LOG_LEVEL` | `INFO` | Nivel de log de la aplicación |
| `HONEYPOT_LOG_FILES` | `1` | `0` para no escribir `honeypot.log`/`creds.log` (la imagen de ECS: allí el registro es stdout) |
| `HONEYPOT_TRUSTED_PROXIES` | `127.0.0.0/8,::1/128` | Quién puede decir la IP del visitante con `X-Forwarded-For` (se toma la de más a la derecha que no sea de estos). En ECS, el WAF de la tarea |

Los nombres de Telegram son los de ShellGuard, y también se aceptan los cortos
`TG_TOKEN`, `TG_CHAT_ID` y `TG_TOPIC_ID`. El aviso se manda en el momento (no en
segundo plano): en serverless un hilo de fondo puede morir al terminar la
respuesta. En el README del repo está el paso a paso para montar el bot.

## Desplegar en ECS

La imagen es el `Dockerfile` de esta carpeta (arm64, sin root, uvicorn en `:8080`)
y la despliega `.github/workflows/deploy.yml` en cada push a `main` que toque esta
carpeta: sitio `outlook`, `outlook.merabytes.com`, detrás del WAF de Sentra en modo monitor.
El cómo, la vuelta atrás y lo que hace falta en AWS y en GitHub, en el README del
repo.

## Desplegar en Vercel

```bash
./deploy.sh              # producción
./deploy.sh --preview    # preview
```

El proyecto de Vercel (`vpns-exchange-owa`) debe existir y apuntar a este repo con
esta carpeta como *Root Directory*. `deploy.sh` monta un directorio temporal con
la lista blanca (`app.py`, `asgi.py`, `static_cache/`, `requirements.txt`,
`.python-version`) y despliega desde ahí, para no subir nunca `honeypot.log` /
`creds.log` (con credenciales de verdad) ni el `.env.local` que deja el CLI.

En Vercel la cabecera `Server` la pone su borde (`Vercel`) y no se puede quitar;
sirviéndolo tú sale `Microsoft-IIS/10.0`, como el original.

## Tests

```bash
.venv/bin/python test_e2e.py
```

Cubre la cadena de redirección, la página de logon, los siete desafíos 401, la
captura de credenciales, el enmascaramiento del stack, la rotación de
`X-FEServer`, el 404 y los assets.

## Ficheros

| Ruta | Qué es |
| --- | --- |
| `app.py` | El servidor: sirve `static_cache/` replicando el original y captura |
| `asgi.py` | Puente WSGI → ASGI y grafía de cabeceras de Exchange |
| `download.py` | La captura de un Exchange nuevo |
| `static_cache/` | La copia (host y front-end anonimizados) |
| `run.sh` | Arranque con bootstrap del entorno |
| `test_e2e.py` | Suite end-to-end |
| `tail_log.py` | Visor de capturas en vivo |
