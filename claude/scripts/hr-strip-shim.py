#!/usr/bin/env python3
"""Stopgap: strip OpenAI-style `reasoning_effort` from Anthropic-bound requests.

Claude Code 2.1.353 sends `reasoning_effort`, which the current Anthropic
subscription gateway rejects with 400 "Extra inputs are not permitted".
This local shim forwards everything else untouched, streams responses
through (SSE-safe), and drops only that key. Delete once CC is fixed.
"""

import http.client
import json
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = "api.anthropic.com"
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "content-length",
    "host",
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _proxy(self, method):
        length = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(length) if length else b""
        if body and "/v1/messages" in self.path:
            try:
                payload = json.loads(body)
                if isinstance(payload, dict) and "reasoning_effort" in payload:
                    payload.pop("reasoning_effort")
                    body = json.dumps(payload).encode()
            except Exception:
                pass
        conn = http.client.HTTPSConnection(
            UPSTREAM, timeout=300, context=ssl.create_default_context()
        )
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_BY_HOP}
        if body:
            headers["Content-Length"] = str(len(body))
        conn.request(method, self.path, body=body or None, headers=headers)
        resp = conn.getresponse()
        self.send_response(resp.status)
        for key, value in resp.getheaders():
            if key.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(key, value)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        while True:
            chunk = resp.read(16384)
            if not chunk:
                break
            self.wfile.write(b"%x\r\n" % len(chunk) + chunk + b"\r\n")
            self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()
        conn.close()

    def do_POST(self):
        self._proxy("POST")

    def do_GET(self):
        self._proxy("GET")

    def do_DELETE(self):
        self._proxy("DELETE")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8899), Handler).serve_forever()
