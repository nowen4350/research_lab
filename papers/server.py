"""Read-only loopback interface with bounded jobs for long local Markdown searches."""

import json
import re
import secrets
import sys
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .library import Unavailable

ASSETS = {"": "text/html", "papers.css": "text/css", "papers.js": "text/javascript"}


class Jobs:
    def __init__(self, library):
        self.library = library
        self.lock = threading.Lock()
        self.short = ThreadPoolExecutor(max_workers=3)
        self.long = ThreadPoolExecutor(max_workers=1)
        self.items = OrderedDict()

    def close(self):
        for executor in (self.short, self.long):
            executor.shutdown(wait=True, cancel_futures=True)

    def handle(self, message):
        if not isinstance(message, dict):
            raise ValueError("Expected an object")
        if message.get("op") == "poll":
            key = message.get("id")
            with self.lock:
                if not isinstance(key, str) or key not in self.items:
                    raise ValueError("Search no longer active. Run it again")
                _, job = self.items[key]
        else:
            fingerprint = json.dumps(message, sort_keys=True)
            with self.lock:
                for key, (seen, existing) in self.items.items():
                    if seen == fingerprint:
                        job = existing
                        self.items.move_to_end(key)
                        break
                else:
                    if sum(not f.done() for _, f in self.items.values()) >= 8:
                        raise Unavailable("Search queue full. Please retry shortly")
                    if len(self.items) >= 80:
                        expired = next(k for k, (_, f) in self.items.items() if f.done())
                        del self.items[expired]
                    key = secrets.token_urlsafe(18)
                    query = message.get("query")
                    body = isinstance(query, dict) and query.get("scope") == "body"
                    job = (self.long if body else self.short).submit(self.library.request, message)
                    self.items[key] = (fingerprint, job)
        if not job.done():
            return {"id": key, "pending": True}
        try:
            return {"result": job.result()}
        except Exception:
            with self.lock:
                self.items.pop(key, None)
            raise


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Paper IDs, search terms and responses do not belong in access logs.
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(20)

    def send_bytes(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'none'; form-action 'self'; object-src 'none'; "
            "frame-ancestors 'self'; img-src 'self' data:",
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def json(self, data, status=200):
        self.send_bytes(json.dumps(data, ensure_ascii=False).encode(), "application/json", status)

    def allowed(self):
        origin = self.headers.get("Origin")
        host = self.headers.get("Host")
        return (
            host in self.server.hosts
            and (origin is None or origin in self.server.origins)
            and self.headers.get("Sec-Fetch-Site") != "cross-site"
        )

    def do_GET(self):
        if not self.allowed():
            return self.json({"error": "Unexpected host or origin"}, 403)
        path = urlsplit(self.path).path
        asset = path.removeprefix(self.server.base)
        if not path.startswith(self.server.base) or asset not in ASSETS:
            return self.json({"error": "Unknown page"}, 404)
        page = Path(__file__).with_name("static") / (asset or "index.html")
        self.send_bytes(page.read_bytes(), ASSETS[asset])

    do_HEAD = do_GET

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type() != "application/json":
            return self.json({"error": "Use the local JSON interface"}, 403)
        if self.path != self.server.base + "api":
            return self.json({"error": "Unknown endpoint"}, 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 16384:
                return self.json({"error": "Invalid request length"}, 413)
            message = json.loads(self.rfile.read(length))
            packet = self.server.jobs.handle(message)
        except (ValueError, LookupError, RecursionError) as exc:
            return self.json({"error": str(exc)[:220]}, 400)
        except Unavailable as exc:
            return self.json({"error": str(exc)}, 503)
        except Exception as exc:
            print("Local request failed", type(exc).__name__, file=sys.stderr, flush=True)
            return self.json(
                {"error": "Could not read the complete local collection. Check its installation."},
                503,
            )
        self.json(packet, 202 if packet.get("pending") else 200)


class PaperServer(ThreadingHTTPServer):
    def __init__(self, library, port=0, base="/", origin=None):
        if not re.fullmatch(r"/(?:[\w-]+/)*", base):
            raise ValueError("Choose a base path with leading and trailing slashes")
        if origin and not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", origin):
            raise ValueError("Supply an HTTPS origin with no trailing slash")
        super().__init__(("127.0.0.1", port), Handler)
        self.base = base
        self.jobs = Jobs(library)
        self.origins = {f"http://{host}:{self.server_port}" for host in ["127.0.0.1", "localhost"]}
        if origin:
            self.origins.add(origin)
        self.hosts = {urlsplit(o).netloc for o in self.origins}

    def server_close(self):
        super().server_close()
        if hasattr(self, "jobs"):
            self.jobs.close()


def serve(library, port, base, origin):
    with PaperServer(library, port, base, origin) as server:
        print(f"http://127.0.0.1:{server.server_port}{base}", flush=True)
        server.serve_forever()
