#!/usr/bin/env python3
"""
test_e2e.py — Suite E2E del honeypot de OWA / Exchange Server.

Cubre el fingerprint completo (cadena de redirección, versión, front-end, los
desafíos 401 con WWW-Authenticate), la página de logon, la captura de
credenciales y el enmascaramiento del stack (IIS, no uvicorn/Python).

Uso:
    python3 test_e2e.py [--port 18445] [--verbose]

Arranca el servidor en un hilo, lanza las pruebas y reporta el resultado.
"""
import sys, os, re, json, time, threading, argparse, http.client, socket
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

# Datos a /tmp para no ensuciar la carpeta del proyecto durante el test.
_TMP = Path("/tmp/exch-e2e")
_TMP.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HONEYPOT_DATA_DIR", str(_TMP))
os.environ.setdefault("GEOIP_ENABLED", "0")
os.environ.setdefault("OWA_FESERVERS", "EXCH-FE01,EXCH-FE02")

import app as honeypot_app

DEFAULT_PORT = 18445
RESULTS = []


class Colors:
    GREEN = "\033[92m"; RED = "\033[91m"; CYAN = "\033[96m"
    BOLD = "\033[1m"; RESET = "\033[0m"


def ok(name, detail=""):
    RESULTS.append((name, True, detail))
    print(f"  {Colors.GREEN}✓{Colors.RESET} {name}" + (f"  — {detail}" if detail else ""))


def fail(name, detail=""):
    RESULTS.append((name, False, detail))
    print(f"  {Colors.RED}✗{Colors.RESET} {name}  — {Colors.RED}{detail}{Colors.RESET}")


def section(title):
    print(f"\n{Colors.BOLD}{Colors.CYAN}── {title} {'─'*(55-len(title))}{Colors.RESET}")


# ─── Cliente HTTP crudo ───────────────────────────────────────────────────────
# http.client da acceso a cabeceras REPETIDAS (varias WWW-Authenticate), cosa que
# requests aplana a una sola cadena separada por comas.
def raw_request(method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
    h = {"Host": f"mail.test.local"}
    if headers:
        h.update(headers)
    conn.request(method, path, body=body, headers=h)
    r = conn.getresponse()
    data = r.read()
    # Lista de (nombre, valor) conservando repetidos y la grafía enviada.
    raw_headers = r.getheaders()
    status = r.status
    conn.close()
    return status, raw_headers, data


def hget(raw_headers, name):
    """Primer valor de una cabecera (case-insensitive)."""
    for k, v in raw_headers:
        if k.lower() == name.lower():
            return v
    return None


def hall(raw_headers, name):
    """Todos los valores de una cabecera repetida."""
    return [v for k, v in raw_headers if k.lower() == name.lower()]


def hkey_casing(raw_headers, name):
    """Grafía exacta con la que salió una cabecera (o None)."""
    for k, v in raw_headers:
        if k.lower() == name.lower():
            return k
    return None


# ─── Suites ───────────────────────────────────────────────────────────────────
def test_redirect_chain():
    section("Cadena de redirección  / → /owa/ → logon.aspx")

    st, h, _ = raw_request("GET", "/")
    if st == 302 and hget(h, "Location", ).endswith("/owa/"):
        ok("/ redirige a /owa/", f"302 → {hget(h,'Location')}")
    else:
        fail("/ redirige a /owa/", f"status {st}, Location {hget(h,'Location')}")
    # El redirect de raíz lleva x-requestid y X-FEServer, no X-OWA-Version.
    if hget(h, "x-requestid") and hget(h, "X-FEServer") and not hget(h, "X-OWA-Version"):
        ok("/ con el juego de cabeceras de IIS (x-requestid, X-FEServer, sin X-OWA-Version)")
    else:
        fail("/ cabeceras de IIS", f"x-requestid={hget(h,'x-requestid')} "
             f"feserver={hget(h,'X-FEServer')} owa={hget(h,'X-OWA-Version')}")

    st, h, _ = raw_request("GET", "/owa/")
    loc = hget(h, "Location") or ""
    if st == 302 and "/owa/auth/logon.aspx?url=" in loc and "reason=0" in loc:
        ok("/owa/ redirige al logon con url+reason=0")
    else:
        fail("/owa/ redirige al logon", f"status {st}, Location {loc}")
    if hget(h, "X-OWA-Version") and hget(h, "X-Powered-By") == "ASP.NET":
        ok("/owa/ anuncia X-OWA-Version + X-Powered-By")
    else:
        fail("/owa/ fingerprint", f"owa={hget(h,'X-OWA-Version')} pb={hget(h,'X-Powered-By')}")
    if hget(h, "Content-Security-Policy") == "; script-src-attr 'none'":
        ok("/owa/ con la CSP exacta de Exchange")
    else:
        fail("/owa/ CSP", f"{hget(h,'Content-Security-Policy')}")

    st, h, _ = raw_request("GET", "/ecp/")
    loc = hget(h, "Location") or ""
    if st == 302 and "logon.aspx?url=" in loc and "ecp" in loc:
        ok("/ecp/ redirige al logon con url de ecp")
    else:
        fail("/ecp/ redirige al logon", f"status {st}, Location {loc}")
    if hget(h, "X-AspNet-Version") == "4.0.30319":
        ok("/ecp/ añade X-AspNet-Version (como el real)")
    else:
        fail("/ecp/ X-AspNet-Version", f"{hget(h,'X-AspNet-Version')}")


def test_logon_page():
    section("Página de logon")
    st, h, body = raw_request("GET", "/owa/auth/logon.aspx?url=https%3a%2f%2fmail.test.local%2fowa%2f&reason=0")
    if st == 200:
        ok("logon.aspx responde 200")
    else:
        fail("logon.aspx responde 200", f"status {st}")
    text = body.decode("utf-8", "replace")
    if 'action="/owa/auth.owa"' in text:
        ok("el form apunta a /owa/auth.owa")
    else:
        fail("form action", "no se encontró action=/owa/auth.owa")
    for field in ('name="username"', 'name="password"', 'name="destination"',
                  'name="flags"', 'name="isUtf8"'):
        if field in text:
            ok(f"form trae {field}")
        else:
            fail(f"form trae {field}", "ausente")
    # {{HOST}} reescrito al host de la petición, sin marcadores crudos.
    if "{{HOST}}" not in text and "mail.test.local" in text:
        ok("{{HOST}} reescrito al host de la petición")
    else:
        fail("{{HOST}} reescrito", "quedó el marcador o no aparece el host")
    if hget(h, "X-AspNet-Version") and not hget(h, "X-OWA-Version"):
        ok("logon.aspx con X-AspNet-Version y sin X-OWA-Version (como el real)")
    else:
        fail("logon.aspx fingerprint", f"aspnet={hget(h,'X-AspNet-Version')} "
             f"owa={hget(h,'X-OWA-Version')}")
    if hget(h, "X-Frame-Options") == "SAMEORIGIN":
        ok("logon.aspx con X-Frame-Options: SAMEORIGIN")
    else:
        fail("logon.aspx X-Frame-Options", f"{hget(h,'X-Frame-Options')}")


def test_auth_challenges():
    section("Desafíos 401 (WWW-Authenticate) — fingerprint de Exchange")
    cases = {
        "/autodiscover/autodiscover.xml": ["Negotiate", "NTLM", 'Basic realm='],
        "/ews/exchange.asmx":             ["Negotiate", "NTLM"],
        "/Microsoft-Server-ActiveSync":   ['Basic realm='],
        "/mapi/emsmdb":                   ["Negotiate", "NTLM"],
        "/oab/":                          ["Negotiate", "NTLM"],
        "/rpc/rpcproxy.dll":              ["Negotiate", "NTLM", 'Basic realm='],
        "/powershell":                    ["Kerberos"],
    }
    for path, expected in cases.items():
        st, h, _ = raw_request("GET", path)
        schemes = hall(h, "WWW-Authenticate")
        if st != 401:
            fail(f"{path} responde 401", f"status {st}")
            continue
        # Cada esquema esperado en su propia línea de WWW-Authenticate.
        joined = "\n".join(schemes)
        if all(any(e in s for s in schemes) for e in expected) and len(schemes) == len(expected):
            ok(f"{path} → 401 con {len(schemes)} WWW-Authenticate",
               ", ".join(s.split(' ')[0] for s in schemes))
        else:
            fail(f"{path} desafíos", f"esperados {expected}, salieron {schemes}")
        if hget(h, "X-OWA-Version") and hget(h, "X-FEServer"):
            pass  # bien
        else:
            fail(f"{path} fingerprint", "falta X-OWA-Version o X-FEServer")
    # Basic realm reescrito al host, sin marcador.
    st, h, _ = raw_request("GET", "/Microsoft-Server-ActiveSync")
    realm = hall(h, "WWW-Authenticate")[0]
    if "{{HOST}}" not in realm and "mail.test.local" in realm:
        ok("Basic realm reescrito al host de la petición", realm)
    else:
        fail("Basic realm", realm)


def test_credential_capture():
    section("Captura de credenciales")
    user = f"corp\\user{int(time.time())}"
    body = (f"destination=https%3a%2f%2fmail.test.local%2fowa%2f&flags=4"
            f"&forcedownlevel=0&username={user.replace(chr(92), '%5C')}"
            f"&password=Sup3rS3cret%21&passwordText=&isUtf8=1")
    st, h, _ = raw_request("POST", "/owa/auth.owa", body=body,
                           headers={"Content-Type": "application/x-www-form-urlencoded"})
    loc = hget(h, "Location") or ""
    if st == 302 and "reason=2" in loc:
        ok("POST fallido redirige al logon con reason=2 (como el real)")
    else:
        fail("POST → logon reason=2", f"status {st}, Location {loc}")

    time.sleep(0.2)
    ev = cred_in_log(user)
    if ev:
        ok("credencial guardada en creds.log", f"user={ev['username']}")
        if ev.get("password") == "Sup3rS3cret!":
            ok("contraseña capturada correctamente")
        else:
            fail("contraseña capturada", f"got {ev.get('password')}")
        if "flags" in ev.get("extra_fields", {}):
            ok("campos extra (flags, destination…) guardados")
        else:
            fail("campos extra", f"{ev.get('extra_fields')}")
    else:
        fail("credencial guardada en creds.log", "no aparece en el log")


def test_arr_iis_fingerprint():
    section("Fingerprint IIS vía ARR (X-Powered-By)")
    # ARR (Application Request Routing) se detecta por X-Powered-By: ARR/x.x e
    # implica IIS en Wappalyzer; es lo que marca IIS aun detrás de un borde que
    # reescribe la cabecera Server. Debe salir en el documento principal (logon).
    _, h, _ = raw_request("GET", "/owa/auth/logon.aspx?url=x&reason=0")
    powered = hall(h, "X-Powered-By")
    if any(v == "ASP.NET" for v in powered):
        ok("X-Powered-By: ASP.NET presente (detecta ASP.NET)")
    else:
        fail("X-Powered-By ASP.NET", f"{powered}")
    if any(re.match(r"^ARR/[\d.]+$", v) for v in powered):
        ok("X-Powered-By: ARR/x.x presente (ARR ⇒ IIS en Wappalyzer)",
           next(v for v in powered if v.startswith("ARR/")))
    else:
        fail("X-Powered-By ARR", f"{powered} — sin la línea ARR")
    # X-AspNet-Version mantiene ASP.NET aunque un borde se quede con una sola
    # línea X-Powered-By.
    if hget(h, "X-AspNet-Version"):
        ok("X-AspNet-Version presente (respaldo de ASP.NET)")
    else:
        fail("X-AspNet-Version", "ausente")


def test_server_masking():
    section("Enmascaramiento del stack")
    st, h, _ = raw_request("GET", "/owa/")
    if hget(h, "Server") == "Microsoft-IIS/10.0":
        ok("Server: Microsoft-IIS/10.0")
    else:
        fail("Server IIS", f"{hget(h,'Server')}")
    # Nada de uvicorn/Werkzeug/Python.
    srv = (hget(h, "Server") or "").lower()
    if "uvicorn" not in srv and "werkzeug" not in srv and "python" not in srv:
        ok("no se delata uvicorn/Werkzeug/Python")
    else:
        fail("stack oculto", f"Server: {srv}")
    # Grafía exacta: request-id en minúsculas, X-OWA-Version con su capitalización.
    if hkey_casing(h, "request-id") == "request-id":
        ok("request-id en minúsculas (como Exchange)")
    else:
        fail("grafía request-id", f"{hkey_casing(h,'request-id')}")
    if hkey_casing(h, "X-OWA-Version") == "X-OWA-Version":
        ok("X-OWA-Version con la capitalización exacta")
    else:
        fail("grafía X-OWA-Version", f"{hkey_casing(h,'X-OWA-Version')}")


def test_feserver_rotation():
    section("X-FEServer neutro y rotando")
    seen = set()
    for _ in range(12):
        _, h, _ = raw_request("GET", "/owa/")
        fe = hget(h, "X-FEServer")
        if fe:
            seen.add(fe)
    # Neutros: todos deben salir del pool configurado (OWA_FESERVERS), no de
    # ningún nombre interno del Exchange capturado.
    pool = set(os.environ.get("OWA_FESERVERS", "EXCH-FE01,EXCH-FE02").split(","))
    if seen and seen <= pool:
        ok("X-FEServer neutro (sólo nombres del pool configurado)", ", ".join(sorted(seen)))
    else:
        fail("X-FEServer neutro", f"{seen} ⊄ {pool}")
    if len(seen) >= 2:
        ok("X-FEServer rota entre varios (como un balanceador)", ", ".join(sorted(seen)))
    else:
        ok("X-FEServer estable", f"{seen} (pool de 1 nombre)")


def test_404():
    section("404 de IIS")
    st, h, body = raw_request("GET", "/ruta/que/no/existe")
    if st == 404:
        ok("ruta inexistente → 404")
    else:
        fail("404", f"status {st}")
    if b"404" in body and (b"IIS" in body or b"File or directory" in body or b"not found" in body.lower()):
        ok("cuerpo del 404 con pinta de IIS")
    else:
        fail("cuerpo 404", body[:80].decode("latin-1", "replace"))


def test_assets():
    section("Assets del logon")
    for path, exp_ct in [
        ("/owa/auth/15.2.2562/themes/resources/favicon.ico", "icon"),
        ("/owa/auth/15.2.2562/themes/resources/segoeui-semilight.ttf", None),
    ]:
        st, h, body = raw_request("GET", path)
        if st == 200 and len(body) > 1000:
            ok(f"{path.split('/')[-1]} servido", f"{len(body)} B")
        else:
            fail(f"{path.split('/')[-1]} servido", f"status {st}, {len(body)} B")


def _ultimo_evento(path, query=""):
    """El último evento `request` del log con ese path y query."""
    log_path = _TMP / "honeypot.log"
    for line in reversed(log_path.read_text().splitlines()):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("event") == "request" and ev.get("path") == path and ev.get("query") == query:
            return ev
    return None


def test_detras_del_waf():
    """
    En ECS el WAF de Sentra va en la misma tarea: conecta desde 127.0.0.1 y añade
    al final de X-Forwarded-For el visitante que le dio el ALB. Lo de la izquierda
    lo escribe quien quiera.
    """
    section("Detrás del WAF (ECS)")
    cadena = {"X-Forwarded-For": "203.0.113.66, 198.51.100.7"}

    st, _, body = raw_request("GET", "/healthz")
    if st == 200 and body == b"ok\n":
        ok("/healthz sin X-Forwarded-For (la comprobación de la tarea) → 200")
    else:
        fail("/healthz sin X-Forwarded-For → 200", f"{st} {body[:40]!r}")
    st, _, _ = raw_request("GET", "/healthz", headers={"X-Forwarded-For": "198.51.100.7"})
    if st == 404:
        ok("/healthz por el WAF → 404 de IIS, como el original")
    else:
        fail("/healthz por el WAF → 404", f"{st}")

    raw_request("GET", "/owa/auth/logon.aspx?waf=1", headers=cadena)
    time.sleep(0.1)
    ev = _ultimo_evento("/owa/auth/logon.aspx", "waf=1")
    if ev and ev.get("ip") == "198.51.100.7":
        ok("Log de la petición: el visitante que dice el WAF", ev["ip"])
    else:
        fail("Log de la petición: el visitante que dice el WAF", str(ev and ev.get("ip")))

    body = ("destination=https%3a%2f%2fmail.test.local%2fowa%2f&flags=4&forcedownlevel=0"
            "&username=waf.user&password=WafPwd%21&passwordText=&isUtf8=1")
    raw_request("POST", "/owa/auth.owa", body=body,
                headers={"Content-Type": "application/x-www-form-urlencoded", **cadena})
    time.sleep(0.1)
    ev = cred_in_log("waf.user")
    if ev and ev.get("ip") == "198.51.100.7":
        ok("Captura: el visitante que dice el WAF, no el inventado", ev["ip"])
    else:
        fail("Captura: el visitante que dice el WAF", str(ev and ev.get("ip")))

    # Quien no es un proxy de confianza no elige su IP con la cabecera.
    with honeypot_app.app.test_request_context(
            "/", headers={"X-Forwarded-For": "203.0.113.66"},
            environ_base={"REMOTE_ADDR": "198.51.100.20"}):
        ip = honeypot_app._client_ip()
    if ip == "198.51.100.20":
        ok("Sin proxy de confianza delante, X-Forwarded-For no cuenta", ip)
    else:
        fail("Sin proxy de confianza delante, X-Forwarded-For no cuenta", ip)


# ─── Utilidades ───────────────────────────────────────────────────────────────
def cred_in_log(username: str) -> Optional[dict]:
    log_path = _TMP / "creds.log"
    if not log_path.exists():
        return None
    for line in log_path.read_text().splitlines():
        try:
            ev = json.loads(line)
            if ev.get("event") == "CREDENTIAL_CAPTURE" and ev.get("username") == username:
                return ev
        except Exception:
            pass
    return None


def wait_port(port, timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def run_server(port):
    import logging
    logging.getLogger("honeypot.events").setLevel(logging.ERROR)
    from asgi import app as asgi_app
    import uvicorn
    uvicorn.run(asgi_app, host="127.0.0.1", port=port, log_level="error",
                server_header=False, date_header=False)


def main():
    global PORT
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = ap.parse_args()
    PORT = args.port

    # Limpiar capturas previas del test.
    for f in ("honeypot.log", "creds.log"):
        p = _TMP / f
        if p.exists():
            p.unlink()

    th = threading.Thread(target=run_server, args=(PORT,), daemon=True)
    th.start()
    if not wait_port(PORT):
        print("ERROR: el servidor no arrancó")
        sys.exit(1)
    time.sleep(0.4)

    print(f"\n{Colors.BOLD}Honeypot OWA/Exchange — suite E2E (:{PORT}){Colors.RESET}")
    test_redirect_chain()
    test_logon_page()
    test_auth_challenges()
    test_credential_capture()
    test_arr_iis_fingerprint()
    test_server_masking()
    test_feserver_rotation()
    test_404()
    test_assets()
    test_detras_del_waf()

    passed = sum(1 for _, p, _ in RESULTS if p)
    total = len(RESULTS)
    print(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}")
    color = Colors.GREEN if passed == total else Colors.RED
    print(f"{color}{Colors.BOLD}  {passed}/{total} pruebas OK{Colors.RESET}")
    print(f"{Colors.BOLD}{'='*60}{Colors.RESET}\n")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
