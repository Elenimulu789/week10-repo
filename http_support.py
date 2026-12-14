import json
from http.server import BaseHTTPRequestHandler


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, body, media_type, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload, headers=None):
        self.send_bytes(status, json.dumps(payload).encode(), "application/json", headers)
