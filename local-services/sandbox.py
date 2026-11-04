"""Runs a snippet of Python for the agent and returns its output."""

import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        code = json.loads(self.rfile.read(length))["code"]
        try:
            done = subprocess.run(
                [sys.executable, "-I", "-c", code],
                capture_output=True,
                text=True,
                timeout=10,
                cwd="/tmp",
                env={},
            )
            body = {"stdout": done.stdout[-8000:], "stderr": done.stderr[-2000:]}
        except subprocess.TimeoutExpired:
            body = {"stdout": "", "stderr": "Timed out after 10 seconds"}
        payload = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)


ThreadingHTTPServer(("0.0.0.0", 8100), Handler).serve_forever()
