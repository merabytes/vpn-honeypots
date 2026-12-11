"""
asgi.py — puente WSGI → ASGI para servir el honeypot con uvicorn.

La aplicación es Flask (WSGI) y uvicorn sólo habla ASGI, así que se envuelve con
`a2wsgi.WSGIMiddleware`: uvicorn atiende la conexión y el código WSGI corre en un
pool de hilos, que es justo lo que necesita un honeypot (GeoIP y notificaciones
bloqueantes).

El puente de asgiref (`asgiref.wsgi.WsgiToAsgi`) NO vale aquí: revienta la
segunda petición de cada conexión keep-alive con «CurrentThreadExecutor already
quit or is broken», que es exactamente lo que hace un navegador al pedir el HTML
y luego sus assets.

Se arranca con:
    uvicorn asgi:app --host 0.0.0.0 --port 443 --workers 4 \
        --no-server-header --no-date-header
"""

from a2wsgi import WSGIMiddleware

from app import app as flask_app

# El puente pasa los nombres de cabecera a minúsculas al cruzar a ASGI y h11 los
# escribe tal cual. Exchange tiene una grafía propia muy concreta en su
# fingerprint (y request-id va en minúsculas de verdad), así que aquí se le
# devuelve a cada cabecera la grafía con la que la escribe el IIS/Exchange real.
_GRAFIA = {
    # Exchange manda estas en minúsculas literalmente.
    b"request-id": b"request-id",
    b"x-requestid": b"x-requestid",
    # Y estas con esta capitalización exacta.
    b"x-owa-version": b"X-OWA-Version",
    b"x-feserver": b"X-FEServer",
    b"x-powered-by": b"X-Powered-By",
    b"x-aspnet-version": b"X-AspNet-Version",
    b"x-frame-options": b"X-Frame-Options",
    b"www-authenticate": b"WWW-Authenticate",
    b"content-security-policy": b"Content-Security-Policy",
    b"x-calculatedbetarget": b"X-CalculatedBETarget",
}


def _grafia(nombre: bytes) -> bytes:
    minuscula = nombre.lower()
    if minuscula in _GRAFIA:
        return _GRAFIA[minuscula]
    return b"-".join(parte.capitalize() for parte in minuscula.split(b"-"))


class CabecerasCanonicas:
    """Devuelve a cada cabecera su grafía convencional antes de salir."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def send_con_grafia(message):
            if message["type"] == "http.response.start":
                message["headers"] = [
                    (_grafia(nombre), valor) for nombre, valor in message["headers"]
                ]
            await send(message)

        await self.app(scope, receive, send_con_grafia)


app = CabecerasCanonicas(WSGIMiddleware(flask_app))
