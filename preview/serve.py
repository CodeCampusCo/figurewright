"""The preview and the checks: python3 preview/serve.py. FIGUREWRIGHT_PORT names another port, for the tools and checks too. Only this computer can reach it, and only the folders in OPEN."""
import http.server, os, sys

OPEN = ("preview", "check", "motions", "characters")

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
    def send_head(self):   # GET and HEAD. A web page elsewhere can point its own name at this computer: answer only to ours
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"): self.send_error(403); return None
        if os.path.relpath(os.path.realpath(self.translate_path(self.path)), ROOT).split(os.sep)[0] not in OPEN: self.send_error(404); return None   # where it really leads, links followed
        return super().send_head()
    def log_message(self, *_): pass

port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("FIGUREWRIGHT_PORT", 8797))
ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); os.chdir(ROOT)
print(f"http://127.0.0.1:{port}/preview/", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
