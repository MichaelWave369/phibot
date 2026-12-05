"""Serve the local workstation on a single explicit loopback address."""
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import re

from foundry import canonical, digest, parse, propose
from .corpus import OBJECTIVES, brief

UI = Path(__file__).with_name("ui")
ASSETS = {"/": ("index.html", "text/html"), "/studio.css": ("studio.css", "text/css"),
          "/studio.js": ("studio.js", "text/javascript")}


def composition(model, intent):
    intent = brief(intent)
    initial = propose(model, intent)
    refined, trace = model.refine(initial.artifact, intent)
    result = replace(initial, artifact=refined, artifact_sha256=digest(canonical(refined)))
    return {
        "initial": {"proposal": initial.to_dict(), "svg": model.render(initial.artifact),
                    "critique": model.report(initial.artifact, intent)},
        "refined": {"proposal": result.to_dict(), "svg": model.render(refined),
                    "critique": model.report(refined, intent)},
        "refinement": {"initial_sha256": initial.artifact_sha256, "steps": trace},
    }


def serve(model, port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be 1–65535")
    host = f"127.0.0.1:{port}"
    origin = f"http://{host}"

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def answer(self, status, data, content_type="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' blob:; "
                             "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
                             "form-action 'none'")
            self.end_headers()
            self.wfile.write(data)

        def fail(self, status, message):
            self.answer(status, canonical({"error": message}))

        def do_GET(self):
            if self.headers.get_all("Host") != [host]:
                self.fail(403, "expected loopback Host")
                return
            if self.path in ASSETS:
                name, kind = ASSETS[self.path]
                self.answer(200, (UI / name).read_bytes(), kind)
            elif self.path == "/api/model":
                self.answer(200, canonical({"version": model.version,
                                            "checkpoint_sha256": model.checkpoint_sha256,
                                            "backend": "Rust" if model.native else "NumPy",
                                            "objectives": list(OBJECTIVES)}))
            else:
                self.fail(404, "unknown route")

        def do_POST(self):
            if (self.headers.get_all("Host") != [host] or self.headers.get_all("Origin") != [origin]
                    or self.headers.get_all("Content-Type") != ["application/json"]
                    or "Transfer-Encoding" in self.headers):
                self.fail(403, "expected same-origin JSON request")
                return
            if self.path != "/api/generate":
                self.fail(404, "unknown route")
                return
            sizes = self.headers.get_all("Content-Length")
            if not sizes or len(sizes) != 1 or not re.fullmatch(r"[0-9]{1,4}", sizes[0]):
                self.fail(400, "invalid body length")
                return
            size = int(sizes[0])
            if not 1 <= size <= 8192:
                self.fail(413, "brief exceeds size limit")
                return
            try:
                data = canonical(composition(model, parse(self.rfile.read(size))))
            except (ValueError, RecursionError, UnicodeError) as exc:
                self.fail(400, str(exc))
                return
            self.answer(200, data)

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"ΦDesigner Observatory {origin}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
