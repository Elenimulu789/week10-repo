import os
from http.client import HTTPConnection, HTTPException
from http.server import ThreadingHTTPServer
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from cutover import current_route
from http_support import Handler

WEB = Path(__file__).parent / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
}
TARGETS = {
    "legacy": urlsplit(os.environ.get("LEGACY_URL", "http://legacy:8000")),
    "modern": urlsplit(os.environ.get("MODERN_URL", "http://modern:8000")),
}


class Gateway(Handler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ASSETS:
            name, media_type = ASSETS[path]
            self.send_bytes(200, (WEB / name).read_bytes(), media_type)
            return
        if path == "/favicon.ico":
            self.send_bytes(204, b"", "image/x-icon")
            return
        if path == "/healthz":
            self.send_json(200, {"status": "ok", "service": "gateway"})
            return
        if path not in {"/api/users", "/api/orders", "/api/inventory"}:
            self.send_json(404, {"error": "route_not_found"})
            return

        try:
            target_name = current_route() if path == "/api/inventory" else "legacy"
        except (OSError, ValueError):
            self.send_json(503, {"error": "routing_policy_unavailable"})
            return
        target = TARGETS[target_name]
        connection = HTTPConnection(target.hostname, target.port, timeout=1.0)
        started = perf_counter()
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            status, body = response.status, response.read()
            served_by = response.getheader("X-Served-By")
        except (OSError, HTTPException):
            self.send_json(502, {"error": "bad_gateway", "upstream": target_name, "message": "The selected service is unavailable."})
            return
        finally:
            connection.close()

        elapsed_ms = (perf_counter() - started) * 1000
        headers = {"Server-Timing": f"upstream;dur={elapsed_ms:.2f}"}
        if served_by:
            headers["X-Served-By"] = served_by
        self.send_bytes(status, body, "application/json", headers)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Gateway).serve_forever()
