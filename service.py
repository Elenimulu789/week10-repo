import json
import os
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from http_support import Handler


def run(role):
    data = json.loads((Path(__file__).parent / "data" / f"{role}.json").read_text())
    if role == "legacy":
        routes = {
            "/api/users": {"schema": "legacy-v1", "users": data["users"]},
            "/api/orders": {"schema": "legacy-v1", "orders": data["orders"]},
            "/api/inventory": {
                "schema": "legacy-v1",
                "items": [{"sku": row["stock_code"], "available": row["qty"]} for row in data["stock_rows"]],
            },
        }
    else:
        routes = {
            "/api/inventory": {
                "schema": "inventory-v2",
                "items": data["items"],
                "snapshotVersion": data["snapshot_version"],
            },
        }

    class Backend(Handler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/healthz":
                self.send_json(200, {"status": "ok", "service": role})
            elif path in routes:
                self.send_json(200, routes[path], {"X-Served-By": role})
            else:
                self.send_json(404, {"error": "route_not_found"})

    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Backend).serve_forever()


if __name__ == "__main__":
    run(sys.argv[1])
