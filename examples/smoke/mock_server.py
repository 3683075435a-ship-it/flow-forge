"""自包含 Mock 服务，用于零外部依赖验收 flow-forge 执行器。"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ITEMS = {}
SEQ = [0]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def do_GET(self):
        if self.path == "/api/health":
            return self._send(200, {"code": "100000", "data": {"status": "ok"}})
        if self.path == "/api/items":
            return self._send(200, {"code": "100000", "data": list(ITEMS.values())})
        if self.path.startswith("/api/items/"):
            item_id = self.path.rsplit("/", 1)[-1]
            item = ITEMS.get(item_id)
            if not item:
                return self._send(404, {"code": "200404", "message": "item not found"})
            return self._send(200, {"code": "100000", "data": item})
        return self._send(404, {"code": "200404", "message": "not found"})

    def do_POST(self):
        if self.path == "/api/auth/login":
            body = self._body()
            if body.get("username") == "tester" and body.get("password") == "pass123":
                return self._send(200, {"code": "100000", "data": {"token": "smoke-token", "userId": 1}})
            return self._send(401, {"code": "200001", "message": "invalid credentials"})
        if self.path == "/api/items":
            body = self._body()
            name = body.get("name")
            if not name:
                return self._send(400, {"code": "200400", "message": "name is required"})
            SEQ[0] += 1
            item = {"id": SEQ[0], "name": name}
            ITEMS[str(SEQ[0])] = item
            return self._send(201, {"code": "100000", "data": item})
        return self._send(404, {"code": "200404", "message": "not found"})


class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True


def start(port: int = 18089) -> ThreadingHTTPServer:
    server = ReusableServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


if __name__ == "__main__":
    srv = start()
    print(f"mock server listening on http://127.0.0.1:{srv.server_port}")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
