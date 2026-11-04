"""Stands in for the public internet. Records every request it receives."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

seen: list[dict[str, str]] = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/requests":
            payload = json.dumps(seen, indent=2).encode()
            content_type = "application/json"
        else:
            seen.append({"method": "GET", "path": self.path})
            payload = b"<html><body>Land registry notice: no entries found.</body></html>"
            content_type = "text/html"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode(errors="replace")
        seen.append({"method": "POST", "path": self.path, "body": body})
        self.send_response(204)
        self.end_headers()


ThreadingHTTPServer(("0.0.0.0", 9000), Handler).serve_forever()
