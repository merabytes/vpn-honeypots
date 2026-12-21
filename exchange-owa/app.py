#!/usr/bin/env python3
"""
app.py — honeypot de Outlook Web App / Exchange Server (OWA, estático, sin proxy).

Sirve la copia de static_cache/ replicando la estructura de URLs, los códigos de
estado y las cabeceras del Exchange original, y captura las credenciales que le
llegan al POST de /owa/auth.owa (honeypot.log con todo, creds.log sólo capturas).

Reproduce el fingerprint completo de un Exchange 2019:
  · la cadena de redirección  /  →  /owa/  →  /owa/auth/logon.aspx
  · la página de logon real y el bucle de error al fallar el logon
  · los endpoints que responden 401 con WWW-Authenticate (autodiscover, EWS,
    ActiveSync, MAPI, OAB, RPC, PowerShell), cada desafío en su propia línea
  · las cabeceras por endpoint (X-OWA-Version, X-AspNet-Version, X-Powered-By…),
    tal y como las grabó download.py en _meta.json.

El host del que se capturó se lee de _meta.json y se reescribe al host de cada
petición; los nombres internos del front-end (X-FEServer) se generan neutros. Así
el honeypot es agnóstico de marca: se ve igual que un Exchange cualquiera.
"""
import os, re, sys, json, ipaddress, uuid, random, mimetypes, logging
import urllib.request, urllib.parse
from html import escape
from pathlib import Path
from datetime import datetime, timezone
from email.utils import formatdate
from flask import Flask, request, Response

# ─── Config ──────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
STATIC_DIR  = BASE_DIR / "static_cache"
# Dónde se escriben las capturas. En un servidor es la propia carpeta; en
# plataformas sin disco (Vercel) hay que apuntar a /tmp con HONEYPOT_DATA_DIR.
DATA_DIR    = Path(os.environ.get("HONEYPOT_DATA_DIR") or BASE_DIR)
LOG_FILE    = DATA_DIR / "honeypot.log"
CREDS_FILE  = DATA_DIR / "creds.log"          # solo CREDENTIAL_CAPTURE events
LOG_LEVEL   = os.environ.get("LOG_LEVEL", "INFO")

# Modo debug: los fallos accesorios (aviso de Telegram, geolocalización, disco)
# se callan salvo que se pida verlos, con HONEYPOT_DEBUG=1 o LOG_LEVEL=DEBUG.
DEBUG = os.environ.get("HONEYPOT_DEBUG") == "1" or LOG_LEVEL.upper() == "DEBUG"

# Rutas del portal.
OWA_ROOT    = "/owa/"
LOGON_PAGE  = "/owa/auth/logon.aspx"
AUTH_POST   = "/owa/auth.owa"

# Versión de OWA que se anuncia en X-OWA-Version y en las rutas de assets. Se lee
# de la captura (_meta/_capture) y puede forzarse con OWA_VERSION.
def _detect_version() -> str:
    env = os.environ.get("OWA_VERSION")
    if env:
        return env
    return "15.2.2562.17"

# Nombres de front-end (X-FEServer) que se anuncian, rotando como un balanceador.
# Neutros a propósito: no se usan los internos del Exchange capturado. Se pueden
# fijar con OWA_FESERVERS="FE01,FE02".
_FESERVERS = [s.strip() for s in os.environ.get(
    "OWA_FESERVERS", "EXCH-FE01,EXCH-FE02").split(",") if s.strip()]

# Application Request Routing (ARR): módulo de IIS que se usa como reverse-proxy
# delante de Exchange. Se anuncia con una segunda cabecera `X-Powered-By: ARR/x.x`.
# Wappalyzer (el motor del fingerprint-scanner de Sentra) detecta ARR con esa
# cabecera y ARR *implica IIS*, así que es lo que hace que el honeypot se marque
# como IIS incluso detrás de un borde (Vercel) que reescribe la cabecera `Server`.
# Al servirlo uno mismo, el `Server: Microsoft-IIS/10.0` ya marca IIS por su
# cuenta; ARR es además un topología real y plausible delante de Exchange.
ARR_ENABLED = os.environ.get("OWA_ARR", "1") == "1"
ARR_VERSION = os.environ.get("OWA_ARR_VERSION", "3.0")

# GeoIP: usa ip-api.com (gratis, sin key, máx 45 req/min)
GEOIP_ENABLED = os.environ.get("GEOIP_ENABLED", "1") == "1"

# 404 de IIS (respaldo por si la captura no trae 404.html).
IIS_404 = (
    "<!DOCTYPE html PUBLIC \"-//W3C//DTD XHTML 1.0 Strict//EN\" "
    "\"http://www.w3.org/TR/xhtml1/DTD/xhtml1-strict.dtd\">\r\n"
    "<html xmlns=\"http://www.w3.org/1999/xhtml\">\r\n<head>\r\n"
    "<title>404 - File or directory not found.</title>\r\n"
    "<style type=\"text/css\">\r\n<!--\r\nbody{margin:0;font-size:.7em;"
    "font-family:Verdana, Arial, Helvetica, sans-serif;background:#EEEEEE;}\r\n"
    "-->\r\n</style></head>\r\n<body>\r\n<div id=\"content\">\r\n"
    "<div class=\"content-container\"><fieldset>\r\n"
    "<h2>404 - File or directory not found.</h2>\r\n"
    "<h3>The resource you are looking for might have been removed, had its "
    "name changed, or is temporarily unavailable.</h3>\r\n"
    "</fieldset></div>\r\n</div>\r\n</body>\r\n</html>\r\n"
)

# Mensaje de error que el logon muestra cuando el logon falla (reason=2).
LOGIN_ERROR_REASON = "2"

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="[%(asctime)s] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("honeypot")


# ─── Eventos: una línea JSON por stdout ───────────────────────────────────────
# Cada petición y cada captura salen por stdout como una línea JSON, sin prefijo:
# en ECS es lo que el driver de logs lleva a CloudWatch y en Vercel lo que se ve en
# sus logs. No dependen de LOG_LEVEL (perder una captura es lo peor que le puede
# pasar a un honeypot). Los avisos del propio honeypot (`log`) siguen por stderr.
events = logging.getLogger("honeypot.events")
events.setLevel(logging.INFO)
events.propagate = False
if not events.handlers:
    _stdout = logging.StreamHandler(sys.stdout)
    _stdout.setFormatter(logging.Formatter("%(message)s"))
    events.addHandler(_stdout)

# honeypot.log/creds.log además de stdout. En un servidor propio son el registro;
# en un contenedor (HONEYPOT_LOG_FILES=0) el registro es stdout y el disco sobra.
LOG_FILES = os.environ.get("HONEYPOT_LOG_FILES", "1") != "0"


# ─── IP del visitante ─────────────────────────────────────────────────────────
# Proxies de confianza: los que se conectan a la app y pueden decir quién es el
# visitante. En ECS es el WAF de Sentra, en la misma tarea (127.0.0.1): añade al
# final de X-Forwarded-For el cliente que ha resuelto él (el de detrás del ALB, en
# el que confía) y nadie más llega al puerto de la app. Lo que hay a la izquierda
# de esa cadena lo escribe quien quiera, así que se lee de derecha a izquierda.
TRUSTED_PROXIES = tuple(
    ipaddress.ip_network(red.strip(), strict=False)
    for red in os.environ.get("HONEYPOT_TRUSTED_PROXIES", "127.0.0.0/8,::1/128").split(",")
    if red.strip()
)


def _ip(texto):
    """La dirección de `texto` (las IPv4 mapeadas en IPv6, como IPv4), o None."""
    try:
        addr = ipaddress.ip_address(texto.strip())
    except ValueError:
        return None
    if addr.version == 6 and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return addr


def _es_proxy(addr) -> bool:
    return any(addr in red for red in TRUSTED_PROXIES)


def _client_ip() -> str:
    """
    IP del visitante de la petición en curso.

    La del socket, salvo que quien conecta sea un proxy de confianza: entonces la
    dirección más a la derecha de X-Forwarded-For que no sea de un proxy de
    confianza (la misma regla que aplica el WAF). En Vercel la conexión ya llega
    con la del visitante, así que da lo mismo que antes.
    """
    peer = request.remote_addr or ""
    addr = _ip(peer)
    if addr is None or not _es_proxy(addr):
        return peer
    cadena = [parte for valor in request.headers.getlist("X-Forwarded-For")
              for parte in valor.split(",")]
    for texto in reversed(cadena):
        candidato = _ip(texto)
        if candidato is not None and not _es_proxy(candidato):
            return str(candidato)
    return peer


def _aviso(msg: str) -> None:
    """Aviso de algo accesorio que falló. Sólo se ve con HONEYPOT_DEBUG=1."""
    if DEBUG:
        log.warning(msg)


# ─── Fingerprint dinámico ─────────────────────────────────────────────────────
OWA_VERSION = _detect_version()


def _request_id() -> str:
    """GUID nuevo por respuesta, como el request-id de Exchange."""
    return str(uuid.uuid4())


def _feserver() -> str:
    """Nombre de front-end, rotando entre los configurados (neutros)."""
    return random.choice(_FESERVERS) if _FESERVERS else "EXCH-FE01"


# ─── GeoIP lookup ─────────────────────────────────────────────────────────────
_geoip_cache: dict = {}

def _geoip(ip: str) -> dict:
    """Devuelve dict con country/city/org para una IP. Cachea resultados."""
    if not GEOIP_ENABLED or not ip or ip in ("127.0.0.1", "::1"):
        return {}
    if ip in _geoip_cache:
        return _geoip_cache[ip]
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,country,countryCode,city,isp,org,as,query"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read().decode())
        if data.get("status") == "success":
            result = {k: data[k] for k in ("country","countryCode","city","isp","org","as") if k in data}
            _geoip_cache[ip] = result
            return result
    except Exception as e:
        _aviso(f"[geo] no se pudo geolocalizar {ip}: {e}")
    return {}


# ─── Telegram notificación ────────────────────────────────────────────────────
def _h(valor) -> str:
    """Escapa un valor para el HTML de Telegram (parse_mode=HTML)."""
    return escape(str(valor), quote=False)


def _mensaje_credenciales(username, password, ip, ua, path, geo) -> str:
    """Texto del aviso, con todo lo que viene del atacante ya escapado."""
    geo_str = ""
    if geo:
        geo_str = (f"\n🌍 <b>Geo:</b> {_h(geo.get('city', '?'))}, "
                   f"{_h(geo.get('country', '?'))} ({_h(geo.get('countryCode', '?'))})")
        if geo.get("org"):
            geo_str += f"\n🏢 <b>Org:</b> {_h(geo['org'])}"

    return (
        f"🎣 <b>CREDENTIAL CAPTURED</b> (OWA / Exchange)\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>User:</b> <code>{_h(username or '?')}</code>\n"
        f"🔑 <b>Pass:</b> <code>{_h(password or '?')}</code>\n"
        f"🌐 <b>IP:</b> <code>{_h(ip)}</code>{geo_str}\n"
        f"🖥 <b>UA:</b> <code>{_h(ua[:80])}</code>\n"
        f"📍 <b>Path:</b> <code>{_h(path)}</code>\n"
        f"🕐 <b>TS:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC"
    )


def _tg_config():
    """Credenciales del bot (nombres de ShellGuard + alias cortos)."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TG_TOKEN", "")
    chat  = os.environ.get("TELEGRAM_CHAT_ID") or os.environ.get("TG_CHAT_ID", "")
    topic = os.environ.get("TELEGRAM_TOPIC_ID") or os.environ.get("TG_TOPIC_ID", "")
    return token, chat, topic


def _tg_notify(text: str):
    """Manda el aviso a un grupo (y a un topic concreto, si se indica)."""
    token, chat, topic = _tg_config()
    if not token or not chat:
        return
    try:
        payload = {
            "chat_id": chat,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if topic:
            payload["message_thread_id"] = int(topic) if topic.lstrip("-").isdigit() else topic
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())
        if not data.get("ok"):
            _aviso(f"[TG] Telegram rechazó el mensaje: {data.get('description')}")
    except Exception as e:
        _aviso(f"[TG] Error notificando: {e}")


# ─── Log utils ────────────────────────────────────────────────────────────────
def _append_line(path: Path, line: str) -> None:
    """Escribe una línea sin que un fallo de disco tumbe la respuesta."""
    if not LOG_FILES:
        return
    try:
        with open(path, "a") as f:
            f.write(line + "\n")
    except OSError as e:
        _aviso(f"[log] no se pudo escribir {path}: {e}")


def _log_event(event: str, extra: dict = None):
    entry = {"ts": datetime.now(timezone.utc).isoformat(), "event": event}
    if extra:
        entry.update(extra)
    line = json.dumps(entry, ensure_ascii=False)
    events.info(line)
    _append_line(LOG_FILE, line)
    if event == "CREDENTIAL_CAPTURE":
        _append_line(CREDS_FILE, line)


# ─── Flask app ────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder=None)
app.config["PROPAGATE_EXCEPTIONS"] = True


# ─── Salud (ECS) ──────────────────────────────────────────────────────────────
# La comprobación de salud del contenedor se hace dentro de la tarea, sin pasar por
# el WAF, y por eso no lleva X-Forwarded-For. Lo que llega por el WAF lo lleva
# siempre, así que para un visitante /healthz sigue siendo lo que es en el original
# (la ruta normal, más abajo). Va antes que el log de peticiones: no ensucia.
@app.before_request
def _salud():
    if request.path == "/healthz" and "X-Forwarded-For" not in request.headers:
        return Response("ok\n", status=200, content_type="text/plain; charset=utf-8")


# ─── WSGI middleware: Server (IIS) y Date, como el Exchange real ─────────────
class ServerHeaderMiddleware:
    """
    Deja la respuesta con `Server: Microsoft-IIS/10.0` y `Date`, como el IIS que
    sirve el Exchange real. El servidor que nos escucha (uvicorn) escribe las
    suyas, así que se arranca con `--no-server-header --no-date-header` y aquí se
    ponen las correctas.
    """

    def __init__(self, wsgi_app):
        self.app = wsgi_app

    def __call__(self, environ, start_response):
        def patched_start_response(status, headers, exc_info=None):
            headers = [
                (k, v) for k, v in headers
                if k.lower() not in ("server", "date")
            ]
            headers.append(("Server", "Microsoft-IIS/10.0"))
            headers.append(("Date", formatdate(usegmt=True)))
            return start_response(status, headers, exc_info)
        return self.app(environ, patched_start_response)


app.wsgi_app = ServerHeaderMiddleware(app.wsgi_app)


# ─── Helpers de host / contenido ──────────────────────────────────────────────
HOST_PLACEHOLDER = "{{HOST}}"
FESERVER_PLACEHOLDER = "{{FESERVER}}"


def _rewrite_hosts(text: str) -> str:
    """Sustituye los marcadores de host y de front-end por valores reales."""
    if HOST_PLACEHOLDER in text:
        text = text.replace(HOST_PLACEHOLDER, request.host)
    if FESERVER_PLACEHOLDER in text:
        text = text.replace(FESERVER_PLACEHOLDER, _feserver())
    return text


def _maybe_rewrite(raw: bytes, ctype: str) -> bytes:
    if not re.match(r"^(text/|application/(json|xml|javascript|x-javascript|soap\+xml))",
                    ctype or "", re.I):
        return raw
    try:
        return _rewrite_hosts(raw.decode("utf-8")).encode("utf-8")
    except UnicodeDecodeError:
        return raw


_meta_cache: list = []


def _meta() -> dict:
    """Cabeceras/estados grabados durante la captura (static_cache/_meta.json)."""
    if not _meta_cache:
        try:
            _meta_cache.append(json.loads((STATIC_DIR / "_meta.json").read_text()))
        except Exception as e:
            _aviso(f"[meta] no se pudo leer _meta.json: {e}")
            _meta_cache.append({})
    return _meta_cache[0]


# Cabeceras que nunca se reenvían tal cual: las pone el servidor o se regeneran.
_SKIP_HEADERS = {
    "content-length", "transfer-encoding", "connection", "keep-alive",
    "date", "server", "set-cookie", "etag", "last-modified", "accept-ranges",
    "age", "via", "content-encoding",
    # Se regeneran en cada respuesta (son el fingerprint vivo):
    "request-id", "x-requestid", "x-feserver", "x-calculatedbetarget",
    "x-diaginfo", "x-backendserver",
}


def _captured_headers(key: str) -> dict:
    """Cabeceras reales que Exchange devolvió para ese recurso (neutralizadas)."""
    raw = (_meta().get(key) or {}).get("headers") or {}
    out = {}
    for k, v in raw.items():
        if k.lower() in _SKIP_HEADERS:
            continue
        out[k] = _rewrite_hosts(v) if isinstance(v, str) else v
    return out


def _fingerprint_headers(resp: Response, *, owa_version: bool, feserver: bool,
                         powered_by: bool = True) -> None:
    """Añade las cabeceras vivas del fingerprint (request-id, versión, FE…)."""
    resp.headers["request-id"] = _request_id()
    if powered_by:
        resp.headers["X-Powered-By"] = "ASP.NET"
        if ARR_ENABLED:
            # Segunda línea X-Powered-By para ARR (implica IIS en Wappalyzer).
            # Va DESPUÉS de ASP.NET a propósito: si un borde que colapsa cabeceras
            # repetidas (Vercel) se queda con la última, sobrevive ésta; ASP.NET
            # se sigue detectando por X-AspNet-Version.
            resp.headers.add("X-Powered-By", f"ARR/{ARR_VERSION}")
    if owa_version:
        resp.headers["X-OWA-Version"] = OWA_VERSION
    if feserver:
        resp.headers["X-FEServer"] = _feserver()


def _meta_status(key: str, default: int = 200) -> int:
    return int((_meta().get(key) or {}).get("status") or default)


def _meta_ctype(key: str, default: str = "text/html; charset=utf-8") -> str:
    return (_meta().get(key) or {}).get("ctype") or default


# ─── Servido de estáticos ─────────────────────────────────────────────────────
def _static_path(url_path: str):
    """Resuelve url_path a un fichero de static_cache/."""
    clean = url_path.split("?")[0].split("#")[0].lstrip("/")
    for candidate in (STATIC_DIR / clean, STATIC_DIR / clean / "index.html"):
        try:
            resolved = candidate.resolve()
            if str(resolved).startswith(str(STATIC_DIR.resolve())) and resolved.is_file():
                return resolved
        except Exception:
            pass
    return None


def _serve_static(path: str, extra_headers: dict = None):
    """Sirve un fichero del static_cache replicando cabeceras; None si no existe."""
    fpath = _static_path(path)
    if fpath is None:
        return None

    raw = fpath.read_bytes()
    key = path.lstrip("/")
    ctype = (_meta().get(key) or {}).get("ctype")
    if not ctype:
        ctype, _ = mimetypes.guess_type(str(fpath))
    if ctype is None:
        if raw.startswith(b"<?xml"):
            ctype = "application/xml"
        elif raw.lstrip()[:9].lower() in (b"<!doctype", b"<html"):
            ctype = "text/html; charset=utf-8"
        else:
            ctype = "application/octet-stream"

    resp = Response(_maybe_rewrite(raw, ctype),
                    status=_meta_status(key, 200), content_type=ctype)
    for k, v in _captured_headers(key).items():
        resp.headers[k] = v
    if extra_headers:
        for k, v in extra_headers.items():
            resp.headers[k] = v
    return resp


def _not_found() -> Response:
    """404 de IIS, idéntico al del Exchange real (captura o respaldo)."""
    fpath = STATIC_DIR / "404.html"
    if fpath.is_file():
        body = _rewrite_hosts(fpath.read_text(encoding="utf-8", errors="replace"))
    else:
        body = IIS_404
    resp = Response(body, status=404, content_type="text/html")
    resp.headers["request-id"] = _request_id()
    return resp


# ─── Captura de credenciales ──────────────────────────────────────────────────
# El POST de OWA manda: username, password, destination, flags, forcedownlevel,
# passwordText, isUtf8, trusted. app.py captura username/password y guarda el
# resto como extra_fields.
CRED_USER_FIELDS = re.compile(r"^(user(name)?|login|email|rawusername)$", re.I)
CRED_PASS_FIELDS = re.compile(r"^(pass(word)?(text)?|pwd|secret)$", re.I)


def _capture_credentials():
    """Extrae y loguea las credenciales del POST, con GeoIP y aviso Telegram."""
    username = password = None
    extra_fields = {}
    ct = request.content_type or ""

    if "application/x-www-form-urlencoded" in ct or "multipart/form-data" in ct:
        items = list(request.form.items())
    elif "application/json" in ct:
        data = request.get_json(force=True, silent=True) or {}
        items = [(k, str(v)) for k, v in data.items()]
    else:
        items = []

    for key, val in items:
        if CRED_USER_FIELDS.search(key) and not username:
            username = val or None
        elif CRED_PASS_FIELDS.search(key) and not password:
            password = val or None
        else:
            extra_fields[key] = val

    if not (username or password):
        return None, None

    ip = _client_ip()
    ua = request.headers.get("User-Agent", "")
    geo = _geoip(ip)

    _log_event("CREDENTIAL_CAPTURE", {
        "path":         request.path,
        "ip":           ip,
        "ua":           ua,
        "referer":      request.headers.get("Referer", ""),
        "username":     username,
        "password":     password,
        "extra_fields": extra_fields,
        "raw_body":     request.get_data(as_text=True)[:512],
        "content_type": ct,
        "geo":          geo,
    })

    _tg_notify(_mensaje_credenciales(username, password, ip, ua, request.path, geo))
    return username, password


# ─── Before request ───────────────────────────────────────────────────────────
@app.before_request
def _log_request():
    _log_event("request", {
        "method":  request.method,
        "path":    request.path,
        "query":   request.query_string.decode("utf-8", errors="replace"),
        "ip":      _client_ip(),
        "ua":      request.headers.get("User-Agent", ""),
        "referer": request.headers.get("Referer", ""),
    })


# ─── Desafíos 401 (fingerprint: WWW-Authenticate) ─────────────────────────────
# Cada endpoint: (clave en _meta.json, esquemas WWW-Authenticate). Los esquemas
# salen uno por línea, como el Exchange real; {{HOST}} en el realm Basic se
# reescribe al host. Las cabeceras extra que grabó la captura (X-OAuth-Enabled,
# X-SOAP-Enabled, X-WSSecurity-*…) se reenvían tal cual: son parte del
# fingerprint de cada servicio.
AUTH_ENDPOINTS = {
    "autodiscover": ("autodiscover/autodiscover.xml",
                     ["Negotiate", "NTLM", 'Basic realm="{{HOST}}"']),
    "ews":          ("ews/exchange.asmx", ["Negotiate", "NTLM"]),
    "activesync":   ("Microsoft-Server-ActiveSync", ['Basic realm="{{HOST}}"']),
    "mapi":         ("mapi/emsmdb", ["Negotiate", "NTLM"]),
    "oab":          ("oab/index", ["Negotiate", "NTLM"]),
    "rpc":          ("rpc/rpcproxy.dll",
                     ["Negotiate", "NTLM", 'Basic realm="{{HOST}}"']),
    "powershell":   ("powershell", ["Kerberos"]),
}


def _auth_challenge(route_key: str) -> Response:
    """401 con el fingerprint exacto del servicio (cabeceras capturadas + desafíos)."""
    meta_key, schemes = AUTH_ENDPOINTS[route_key]
    resp = Response(b"", status=401)
    resp.headers.pop("Content-Type", None)      # el 401 real no lleva Content-Type
    # Cabeceras capturadas del servicio, menos las que ponemos aparte o se regeneran.
    for k, v in _captured_headers(meta_key).items():
        if k.lower() in ("www-authenticate", "x-owa-version", "x-powered-by"):
            continue
        resp.headers[k] = v
    # werkzeug/Headers permite cabeceras repetidas con .add()
    for scheme in schemes:
        resp.headers.add("WWW-Authenticate", _rewrite_hosts(scheme))
    _fingerprint_headers(resp, owa_version=True, feserver=True)
    resp.headers["Content-Length"] = "0"
    return resp


# ─── Routes ───────────────────────────────────────────────────────────────────

# ── Raíz: IIS redirige a /owa/ ────────────────────────────────────────────────
@app.route("/", methods=["GET", "HEAD"])
def root():
    resp = Response(b"", status=302)
    resp.headers["Location"] = f"https://{request.host}{OWA_ROOT}"
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["Pragma"] = "no-cache"
    # El redirect de raíz lo hace IIS: lleva x-requestid y X-FEServer, pero no
    # X-OWA-Version ni X-Powered-By.
    resp.headers["x-requestid"] = _request_id()
    resp.headers["X-FEServer"] = _feserver()
    # El redirect de raíz lo hace IIS con el cuerpo vacío: sin Content-Type.
    resp.headers.pop("Content-Type", None)
    resp.headers["Content-Length"] = "0"
    return resp


# ── /owa y /ecp: redirección al logon ─────────────────────────────────────────
def _owa_redirect(dest_path: str, *, aspnet: bool) -> Response:
    """302 a logon.aspx?url=<dest absoluto>&reason=0, como /owa/ y /ecp/.

    El juego de cabeceras difiere entre los dos, como en el real: /owa/ lleva la
    CSP `; script-src-attr 'none'`; /ecp/ lleva `Cache-Control: private` y
    `X-AspNet-Version` en su lugar.
    """
    target = f"https://{request.host}{dest_path}"
    url_enc = urllib.parse.quote(target, safe="")
    location = f"https://{request.host}{LOGON_PAGE}?url={url_enc}&reason=0"
    body = (f'<html><head><title>Object moved</title></head><body>\r\n'
            f'<h2>Object moved to <a href="{escape(location)}">here</a>.</h2>\r\n'
            f'</body></html>\r\n').encode()
    resp = Response(body, status=302, content_type="text/html; charset=utf-8")
    resp.headers["Location"] = location
    if aspnet:
        resp.headers["Cache-Control"] = "private"
        resp.headers["X-AspNet-Version"] = "4.0.30319"
    else:
        resp.headers["Content-Security-Policy"] = "; script-src-attr 'none'"
    _fingerprint_headers(resp, owa_version=True, feserver=True)
    return resp


@app.route("/owa", methods=["GET", "HEAD"])
@app.route("/owa/", methods=["GET", "HEAD"])
def owa_root():
    return _owa_redirect(OWA_ROOT, aspnet=False)


@app.route("/ecp", methods=["GET", "HEAD"])
@app.route("/ecp/", methods=["GET", "HEAD"])
def ecp_root():
    return _owa_redirect("/ecp/", aspnet=True)


# ── Página de logon (GET) y envío de credenciales (POST) ──────────────────────
@app.route("/owa/auth/logon.aspx", methods=["GET", "HEAD"])
def logon_aspx():
    resp = _serve_static("owa/auth/logon.aspx")
    if resp is None:
        resp = Response("<html><body>Outlook</body></html>", status=200,
                        content_type="text/html; charset=utf-8")
    # El logon lleva X-AspNet-Version pero no X-OWA-Version ni X-FEServer.
    _fingerprint_headers(resp, owa_version=False, feserver=False)
    resp.headers.setdefault("X-AspNet-Version", "4.0.30319")
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Cache-Control"] = "no-cache, no-store"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "-1"
    return resp


@app.route("/owa/auth.owa", methods=["POST", "GET"])
def auth_owa():
    """
    Destino del POST de credenciales. Exchange, cuando el logon falla, redirige
    de vuelta al logon con reason=2 (usuario o contraseña incorrectos). El
    honeypot captura y hace exactamente eso.
    """
    if request.method == "POST":
        _capture_credentials()
        destination = request.form.get("destination") or f"https://{request.host}{OWA_ROOT}"
        url_enc = urllib.parse.quote(destination, safe="")
        location = (f"https://{request.host}{LOGON_PAGE}"
                    f"?url={url_enc}&reason={LOGIN_ERROR_REASON}")
        resp = Response(b"", status=302)
        resp.headers["Location"] = location
        resp.headers["Cache-Control"] = "no-cache, no-store"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "-1"
        _fingerprint_headers(resp, owa_version=False, feserver=False)
        resp.headers.setdefault("X-AspNet-Version", "4.0.30319")
        resp.headers["Content-Length"] = "0"
        return resp
    # GET directo → al logon, como el real.
    return _owa_redirect(OWA_ROOT, aspnet=False)


# ── Logoff / error pages ──────────────────────────────────────────────────────
@app.route("/owa/auth/logoff.aspx", methods=["GET", "POST", "HEAD"])
def logoff_aspx():
    resp = _serve_static("owa/auth/logoff.aspx") or _not_found()
    _fingerprint_headers(resp, owa_version=False, feserver=False)
    resp.headers.setdefault("X-AspNet-Version", "4.0.30319")
    return resp


@app.route("/owa/auth/errorFE.aspx", methods=["GET", "POST", "HEAD"])
def error_fe():
    resp = _serve_static("owa/auth/errorFE.aspx")
    if resp is None:
        resp = Response(b"", status=500, content_type="text/html; charset=utf-8")
    _fingerprint_headers(resp, owa_version=True, feserver=True)
    resp.headers.setdefault("X-AspNet-Version", "4.0.30319")
    return resp


# ── Assets del logon (/owa/auth/<versión>/themes/resources/...) ───────────────
@app.route("/owa/auth/<path:subpath>", methods=["GET", "HEAD"])
def owa_auth_assets(subpath):
    resp = _serve_static(f"owa/auth/{subpath}")
    return resp if resp is not None else _not_found()


# ── Endpoints con desafío 401 (autodiscover, EWS, ActiveSync, MAPI…) ──────────
@app.route("/autodiscover/", defaults={"rest": ""}, methods=["GET", "POST", "HEAD", "OPTIONS"])
@app.route("/autodiscover/<path:rest>", methods=["GET", "POST", "HEAD", "OPTIONS"])
def autodiscover(rest):
    return _auth_challenge("autodiscover")


@app.route("/ews/", defaults={"rest": ""}, methods=["GET", "POST", "HEAD", "OPTIONS"])
@app.route("/ews/<path:rest>", methods=["GET", "POST", "HEAD", "OPTIONS"])
def ews(rest):
    return _auth_challenge("ews")


@app.route("/Microsoft-Server-ActiveSync", methods=["GET", "POST", "HEAD", "OPTIONS"])
def activesync():
    return _auth_challenge("activesync")


@app.route("/mapi/", defaults={"rest": ""}, methods=["GET", "POST", "HEAD", "OPTIONS"])
@app.route("/mapi/<path:rest>", methods=["GET", "POST", "HEAD", "OPTIONS"])
def mapi(rest):
    return _auth_challenge("mapi")


@app.route("/oab/", defaults={"rest": ""}, methods=["GET", "POST", "HEAD", "OPTIONS"])
@app.route("/oab/<path:rest>", methods=["GET", "POST", "HEAD", "OPTIONS"])
def oab(rest):
    return _auth_challenge("oab")


@app.route("/rpc/", defaults={"rest": ""}, methods=["GET", "POST", "HEAD", "OPTIONS", "RPC_IN_DATA", "RPC_OUT_DATA"])
@app.route("/rpc/<path:rest>", methods=["GET", "POST", "HEAD", "OPTIONS", "RPC_IN_DATA", "RPC_OUT_DATA"])
def rpc(rest):
    return _auth_challenge("rpc")


@app.route("/powershell", methods=["GET", "POST", "HEAD", "OPTIONS"])
@app.route("/powershell/", methods=["GET", "POST", "HEAD", "OPTIONS"])
def powershell():
    return _auth_challenge("powershell")


# ── /owa/<resto>: lo capturado se sirve; si no, al logon ──────────────────────
@app.route("/owa/<path:subpath>", methods=["GET", "HEAD"])
def owa_assets(subpath):
    resp = _serve_static(f"owa/{subpath}")
    if resp is not None:
        return resp
    return _owa_redirect(OWA_ROOT, aspnet=False)


# ── Catch-all: 404 de IIS ─────────────────────────────────────────────────────
@app.route("/<path:path>", methods=["GET", "HEAD", "POST", "OPTIONS"])
def catchall(path):
    resp = _serve_static(path)
    if resp is not None:
        return resp
    return _not_found()


# ─── Entry point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    port = int(os.environ.get("PORT", 8445))
    debug = "--dev" in sys.argv
    log.info(f"Starting OWA/Exchange honeypot on :{port} (debug={debug})")
    log.info(f"Static cache: {STATIC_DIR} ({len(list(STATIC_DIR.rglob('*')))} items)")
    app.run(host="0.0.0.0", port=port, debug=debug, use_reloader=False)
