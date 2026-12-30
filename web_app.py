"""NOX web UI — mobile-friendly chat page + API proxy.

Run:  python web_app.py          (serves on 0.0.0.0:8000)
Open the printed URL in your phone browser, paste your API key in
Settings, and chat. The key is never written to disk — the browser
sends it with each request and this server only forwards it to the
provider API (same as the CLI, but through a web page).
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from core.providers.openai_compatible import OpenAICompatibleProvider, ProviderError

WEB_DIR = Path(__file__).parent / "web"
HOST, PORT = "0.0.0.0", int(os.environ.get("PORT", "8000"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict) -> None:
        self._send(code, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            page = (WEB_DIR / "index.html").read_bytes()
            self._send(200, page, "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            self._json(400, {"error": "invalid JSON body"})
            return

        api_key = str(data.get("api_key", "")).strip()
        base_url = str(data.get("base_url", "")).strip()
        model = str(data.get("model", "")).strip()
        messages = data.get("messages") or []
        if not api_key or not base_url or not model:
            self._json(400, {"error": "أدخل مفتاح الـ API ورابطه واسم الموديل من الإعدادات"})
            return
        if not messages:
            self._json(400, {"error": "no messages"})
            return

        last_user = next(
            (m for m in reversed(messages) if m.get("role") == "user"), None
        )
        if last_user is None:
            self._json(400, {"error": "no user message"})
            return

        provider = OpenAICompatibleProvider(
            api_key=api_key,
            base_url=base_url,
            model=model,
            system_prompt=str(data.get("system_prompt", "")),
            max_history=20,
        )
        try:
            reply = provider.generate(str(last_user.get("content", "")), messages[:-1])
        except ProviderError as e:
            self._json(502, {"error": str(e)})
            return
        self._json(200, {"reply": reply, "usage": provider.last_usage})

    def log_message(self, fmt: str, *args) -> None:  # keep console clean
        print(f"[web] {self.address_string()} {fmt % args}")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"NOX web UI: http://{HOST}:{PORT}  (open this on your phone browser)")
    server.serve_forever()


if __name__ == "__main__":
    main()
