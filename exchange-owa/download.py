#!/usr/bin/env python3
"""
download.py — Captura estática de un Outlook Web App / Exchange Server (OWA).

Descarga la página de logon y *todo* lo que cuelga de ella —HTML, CSS, JS,
imágenes, fuentes— y, sobre todo, graba el fingerprint completo del front-end de
Exchange: la cadena de redirecciones (/ → /owa/ → logon.aspx), las páginas de
logoff/error y los endpoints que responden 401 con `WWW-Authenticate`
(autodiscover, EWS, ActiveSync, MAPI, OAB, RPC, PowerShell). Eso es lo que un
escáner mira para decir «esto es un Exchange 2019»: app.py lo reproduce igual.

Cada recurso se guarda en static_cache/ con la misma estructura de rutas que el
servidor original, junto con sus cabeceras y su código de estado en _meta.json.

Sin credenciales y sin payloads destructivos: sólo GET/POST pasivos.

Uso:
    python3 download.py --host mail.empresa.com
    TARGET_HOST=mail.empresa.com python3 download.py
"""
import os
import re
import ssl
import json
import time
import hashlib
import argparse
import urllib.parse
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter

try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

# ─── Configuración ────────────────────────────────────────────────────────────
DEFAULT_HOST = os.environ.get("TARGET_HOST", "mail.example.com")
CACHE_DIR    = Path(__file__).parent / "static_cache"
TIMEOUT      = 20
DELAY        = 0.12

HEADERS_BASE = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
}

# Versión de OWA en las rutas de assets (/owa/auth/<versión>/...). Se lee del
# HTML de logon al vuelo; esto es sólo el valor por defecto para las semillas.
DEFAULT_OWA_VERSION = os.environ.get("OWA_VERSION", "15.2.2562")

# ─── Semillas ─────────────────────────────────────────────────────────────────
# (method, path, post_data, save_key) — lo que define la pinta del portal y su
# fingerprint. Se guarda siempre, incluso con status != 200, con sus cabeceras.
#
# El flujo real es: / (302) → /owa/ (302) → /owa/auth/logon.aspx (200, el form).
# El POST de credenciales va a /owa/auth.owa, que app.py captura y simula.
FINGERPRINT_ENDPOINTS = [
    ("GET",  "/",                             None, "root_redirect"),
    ("GET",  "/owa/",                         None, "owa/redirect.html"),
    ("GET",  "/ecp/",                         None, "ecp/redirect.html"),
    ("GET",  "/owa/auth/logon.aspx?replaceCurrent=1&url=https%3a%2f%2f{host}%2fowa%2f&reason=0",
             None, "owa/auth/logon.aspx"),
    ("GET",  "/owa/auth/logoff.aspx",         None, "owa/auth/logoff.aspx"),
    ("GET",  "/owa/auth/errorFE.aspx",        None, "owa/auth/errorFE.aspx"),
    # El 404 de IIS, tal cual lo devuelve cualquier ruta que no exista. app.py
    # lo usa como plantilla.
    ("GET",  "/_nonexistent_honeypot_probe_", None, "404.html"),
    # Endpoints con desafío 401 + WWW-Authenticate. El cuerpo va vacío; lo que
    # importa son las cabeceras (Negotiate/NTLM/Basic/Kerberos, X-OWA-Version,
    # X-FEServer). Se graban para documentar el fingerprint real; app.py los
    # sintetiza desde su propia tabla para emitir cada WWW-Authenticate en su
    # línea (un dict no guarda cabeceras repetidas).
    ("GET",  "/autodiscover/autodiscover.xml", None, "autodiscover/autodiscover.xml"),
    ("GET",  "/ews/exchange.asmx",             None, "ews/exchange.asmx"),
    ("GET",  "/Microsoft-Server-ActiveSync",   None, "Microsoft-Server-ActiveSync"),
    ("GET",  "/mapi/emsmdb",                   None, "mapi/emsmdb"),
    ("GET",  "/mapi/nspi",                     None, "mapi/nspi"),
    ("GET",  "/oab/",                          None, "oab/index"),
    ("GET",  "/rpc/rpcproxy.dll",              None, "rpc/rpcproxy.dll"),
    ("GET",  "/powershell",                    None, "powershell"),
]

# Rutas de assets que el logon enlaza y conviene tener aunque el rastreo falle.
EXTRA_PATHS = [
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/favicon.ico",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-regular.ttf",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-regular.eot",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-semibold.ttf",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-semibold.eot",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-semilight.ttf",
    f"/owa/auth/{DEFAULT_OWA_VERSION}/themes/resources/segoeui-semilight.eot",
]

# Extensiones que merece la pena seguir desde CSS/JS/HTML.
ASSET_EXTS = {
    ".css", ".js", ".json", ".xml", ".htm", ".html",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".bmp", ".webp",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
}

# Un path más largo que esto es una recursión, no un recurso.
MAX_PATH_LEN = 300

# Marcador con el que se sustituye el host capturado en el contenido textual.
# app.py lo cambia por el host de cada petición, así que la copia no lleva la
# identidad de nadie: sirve igual en el dominio original o en uno de laboratorio.
HOST_PLACEHOLDER = "{{HOST}}"

# Las cabeceras X-FEServer llevan el nombre interno del front-end de Exchange
# (p. ej. «MAILFE07»), que sí identifica a quien se capturó. Se neutraliza con
# este marcador; app.py genera un nombre neutro en cada respuesta.
FESERVER_PLACEHOLDER = "{{FESERVER}}"

TEXT_CTYPES = ("text/", "application/json", "application/xml",
               "application/javascript", "application/soap+xml")

session = requests.Session()
session.verify = False
session.headers.update(HEADERS_BASE)

CURRENT_HOST = ""
# Nombres X-FEServer vistos durante la captura, para neutralizarlos del contenido.
_feservers_seen: set = set()


class _AdapterTLS(HTTPAdapter):
    """
    Algunos balanceadores delante de Exchange no negocian la renegociación
    segura de TLS (RFC 5746) y OpenSSL moderno corta con
    UNSAFE_LEGACY_RENEGOTIATION_DISABLED. Se le dice que lo permita, como hace
    curl por defecto.
    """

    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


session.mount("https://", _AdapterTLS())


# ─── Helpers ──────────────────────────────────────────────────────────────────
def cache_path(rel: str) -> Path:
    """Convierte un path URL en la ruta de disco correspondiente.

    Sólo las rutas que terminan en «/» son directorios; una ruta sin extensión
    (`.../powershell`) es un fichero, no una carpeta.
    """
    rel = rel.lstrip("/")
    p = CACHE_DIR / rel
    if rel == "" or rel.endswith("/"):
        p = p / "index.html"
    return p


def save(rel: str, content: bytes, ctype: str = "") -> Path:
    p = cache_path(rel)
    if p.is_dir():
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(scrub(content, ctype))
    print(f"  ✓ {rel}  ({len(content):,} B)  [{ctype.split(';')[0].strip()}]")
    return p


def scrub(data: bytes, ctype: str = "") -> bytes:
    """Sustituye el host (y los nombres de front-end) por sus marcadores."""
    if ctype and not any(ctype.lower().startswith(t) for t in TEXT_CTYPES):
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    if CURRENT_HOST:
        text = text.replace(CURRENT_HOST, HOST_PLACEHOLDER)
    for fe in _feservers_seen:
        text = text.replace(fe, FESERVER_PLACEHOLDER)
    return text.encode("utf-8")


def scrub_header(value: str) -> str:
    """Neutraliza host y front-end en el valor de una cabecera capturada."""
    if not isinstance(value, str):
        return value
    if CURRENT_HOST:
        value = value.replace(CURRENT_HOST, HOST_PLACEHOLDER)
    for fe in _feservers_seen:
        value = value.replace(fe, FESERVER_PLACEHOLDER)
    return value


def fetch(method: str, url: str, data=None):
    try:
        if method.upper() == "POST":
            return session.post(url, data=data or {}, timeout=TIMEOUT,
                                allow_redirects=False)
        # allow_redirects=False: queremos ver cada 302 del flujo, no seguirlos.
        return session.get(url, timeout=TIMEOUT, allow_redirects=False)
    except Exception as e:
        print(f"  ✗ ERROR  {url}  → {e}")
        return None


def url_to_rel(url: str) -> str:
    """Path de una URL, con la query hasheada para no pisar ficheros distintos."""
    p = urllib.parse.urlparse(url)
    path = p.path or "/"
    if p.query:
        qhash = hashlib.md5(p.query.encode()).hexdigest()[:8]
        base, ext = os.path.splitext(path)
        path = f"{base}_{qhash}{ext}"
    return path


_REF_RE   = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""", re.I)
_URLFN_RE = re.compile(r"""url\(\s*["']?([^"')]+?)["']?\s*\)""", re.I)
_JSSTR_RE = re.compile(
    r"""["']([^"'\s]{3,200}?\.(?:css|js|json|xml|png|jpe?g|gif|ico|svg|bmp|webp|woff2?|ttf|eot))["']""",
    re.I,
)


def refs_from(text: str, kind: str) -> list:
    """URLs referenciadas por un HTML/CSS/JS, sin normalizar."""
    out = []
    if kind == "css":
        out += _URLFN_RE.findall(text)
    elif kind == "js":
        out += _JSSTR_RE.findall(text)
    else:  # html: incluye los url(...) de los <style> embebidos del logon
        out += _REF_RE.findall(text)
        out += _URLFN_RE.findall(text)
    return out


def absolutize(raw: str, base_url: str, host: str = ""):
    """Normaliza una referencia a URL absoluta del mismo host, o None."""
    raw = raw.strip()
    if not raw or raw.startswith(("data:", "javascript:", "mailto:", "#", "blob:")):
        return None
    # Las fuentes de OWA se citan como `segoeui-regular.eot?#iefix`; fuera el #.
    raw = raw.split("#")[0]
    url = urllib.parse.urljoin(base_url, raw)
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.path:
        return None
    if host and p.netloc != host:
        return None
    return url


def kind_of(ctype: str, path: str) -> str:
    ctype = (ctype or "").lower()
    if "css" in ctype or path.endswith(".css"):
        return "css"
    if "javascript" in ctype or path.endswith(".js"):
        return "js"
    if ("html" in ctype or "xml" in ctype
            or path.endswith((".htm", ".html", ".xml", ".aspx"))):
        return "html"
    return "other"


# Cabeceras que llevan el nombre interno de un servidor de Exchange: se
# neutralizan siempre, aunque ese nombre no se hubiera visto en el sondeo previo.
_FE_HEADERS = {
    "x-feserver", "x-calculatedbetarget", "x-backendserver",
    "x-diaginfo", "x-feserverrole",
}


def _record_meta(meta: dict, key: str, r) -> None:
    """Guarda status, content-type y cabeceras (neutralizadas) de una respuesta."""
    ctype = r.headers.get("Content-Type", "")
    headers = {}
    for k, v in dict(r.headers).items():
        if k.lower() in _FE_HEADERS:
            # Vale cualquier nombre de front-end: fuera, marcador en su sitio.
            _feservers_seen.add(v)
            v = FESERVER_PLACEHOLDER
        else:
            v = scrub_header(v)
        headers[k] = v
    meta[key] = {
        "status":  r.status_code,
        "ctype":   ctype,
        "size":    len(r.content),
        "headers": headers,
    }


# ─── Descarga principal ───────────────────────────────────────────────────────
def download_all(host: str):
    global CURRENT_HOST
    CURRENT_HOST = host
    base_url = f"https://{host}"
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    meta: dict = {}
    seen: set = set()
    queue: list = []   # (url, kind)

    print(f"\n{'=' * 70}")
    print("  Outlook Web App / Exchange Server — captura estática")
    print(f"  Host:  {host}")
    print(f"  Cache: {CACHE_DIR}")
    print(f"{'=' * 70}\n")

    # ── 0) Detectar los nombres X-FEServer para neutralizarlos ───────────────
    # Un par de toques al front-end descubren los nombres internos (a veces hay
    # varios detrás de un balanceador), que luego se borran del contenido.
    for _ in range(4):
        r = fetch("GET", f"{base_url}/owa/")
        if r is not None:
            fe = r.headers.get("X-FEServer")
            if fe:
                _feservers_seen.add(fe)
        time.sleep(0.2)
    if _feservers_seen:
        print(f"  (X-FEServer neutralizados: {', '.join(sorted(_feservers_seen))})\n")

    # ── 1) Endpoints de fingerprint ──────────────────────────────────────────
    print("── Fingerprint endpoints ─────────────────────────────────────────")
    for method, path, data, save_key in FINGERPRINT_ENDPOINTS:
        path = path.replace("{host}", host)
        url = f"{base_url}{path}"
        print(f"\n[{method}] {path}")
        r = fetch(method, url, data=data)
        if r is None:
            meta[save_key] = {"status": 0, "error": "connection_failed"}
            continue
        ctype = r.headers.get("Content-Type", "")
        print(f"  status={r.status_code}  ct={ctype.split(';')[0].strip()}  "
              f"size={len(r.content)}")
        # Los endpoints con 401 van vacíos: no guardamos cuerpo, sólo meta.
        if r.content:
            save(save_key, r.content, ctype)
        _record_meta(meta, save_key, r)
        seen.add(url)
        k = kind_of(ctype, path)
        if k in ("html", "css", "js") and r.content:
            queue.append((url, k))
        time.sleep(0.25)

    # ── 2) Rutas conocidas (assets) ──────────────────────────────────────────
    print("\n── Rutas conocidas ──────────────────────────────────────────────")
    for path in EXTRA_PATHS:
        url = f"{base_url}{path}"
        if url in seen:
            continue
        seen.add(url)
        r = fetch("GET", url)
        if r is None or r.status_code not in (200, 304):
            continue
        ctype = r.headers.get("Content-Type", "")
        rel = url_to_rel(url)
        print(f"[GET] {path}  →  {r.status_code}")
        save(rel, r.content, ctype)
        _record_meta(meta, rel.lstrip("/"), r)
        time.sleep(0.15)

    # ── 3) Rastreo de assets (BFS: HTML → CSS → JS → imágenes/fuentes) ───────
    print("\n── Rastreo de assets referenciados ──────────────────────────────")
    pending: list = list(queue)
    queued = {u for u, _ in queue}
    crawled_hashes: set = set()
    while pending:
        page_url, kind = pending.pop(0)
        try:
            r = session.get(page_url, timeout=TIMEOUT, allow_redirects=True)
            if r.status_code != 200:
                continue
            text = r.content.decode("utf-8", errors="replace")
        except Exception:
            continue

        digest = hashlib.md5(r.content).hexdigest()
        if digest in crawled_hashes:
            continue
        crawled_hashes.add(digest)

        found = 0
        for raw in refs_from(text, kind):
            url = absolutize(raw, page_url, host)
            if url is None or url in seen:
                continue
            url_path = urllib.parse.urlparse(url).path
            if len(url_path) > MAX_PATH_LEN:
                continue
            ext = os.path.splitext(url_path)[1].lower()
            if ext not in ASSET_EXTS:
                continue
            seen.add(url)
            rr = fetch("GET", url)
            if rr is None or rr.status_code not in (200, 304):
                continue
            ctype = rr.headers.get("Content-Type", "")
            rel = url_to_rel(url)
            if cache_path(rel).exists():
                continue
            save(rel, rr.content, ctype)
            _record_meta(meta, rel.lstrip("/"), rr)
            found += 1
            k2 = kind_of(ctype, url)
            if k2 in ("css", "js", "html") and url not in queued:
                queued.add(url)
                pending.append((url, k2))
            time.sleep(DELAY)
        if found:
            print(f"  ↑ {found} assets nuevos desde {page_url}")

    # ── 4) Metadata ──────────────────────────────────────────────────────────
    meta["_capture"] = {
        "host_placeholder": HOST_PLACEHOLDER,
        "feserver_placeholder": FESERVER_PLACEHOLDER,
        # Nº de front-ends distintos detrás del balanceador, sin sus nombres: el
        # nombre interno identifica a quien se capturó y no viaja al repo.
        "feservers_count": len(_feservers_seen),
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "files": len([f for f in CACHE_DIR.rglob("*") if f.is_file()]),
    }
    meta_file = CACHE_DIR / "_meta.json"
    with open(meta_file, "w") as f:
        json.dump(meta, f, indent=2, default=str)
    print(f"\n✓ Metadata en {meta_file}")

    files = [f for f in CACHE_DIR.rglob("*") if f.is_file() and f.name != "_meta.json"]
    total = sum(f.stat().st_size for f in files)
    print(f"\n{'=' * 70}")
    print(f"  Captura completada — {len(files)} archivos, {total / 1024:.1f} KB")
    print(f"{'=' * 70}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default=DEFAULT_HOST,
                    help=f"host a capturar (por defecto {DEFAULT_HOST})")
    args = ap.parse_args()
    download_all(args.host)


if __name__ == "__main__":
    main()
