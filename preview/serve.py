"""The preview and the checks: python3 preview/serve.py [port]. Only this computer can reach it."""
import http.server, os, sys

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
    def send_head(self):   # GET and HEAD. A web page elsewhere can point its own name at this computer: answer only to ours
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"): self.send_error(403); return None
        return super().send_head()
    def log_message(self, *_): pass

port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("FIGUREWRIGHT_PORT", 8797))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
print(f"http://127.0.0.1:{port}/preview/", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
