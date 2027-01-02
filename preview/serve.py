"""The preview and the checks: python3 preview/serve.py. FIGUREWRIGHT_PORT names another port, for the tools and checks too. Only this computer can reach it, and only the folders in OPEN and OWN."""
import http.server, io, os, sys

OPEN = ("preview", "check", "motions", "characters")
OWN = ["local", "motions"]   # a user's own motions, out of git: the list and the clips, nothing else

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
    def send_head(self):   # GET and HEAD. A web page elsewhere can point its own name at this computer: answer only to ours
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"): self.send_error(403); return None
        path = self.translate_path(self.path); path = next((f for i in ("index.html", "index.htm") if os.path.isfile(f := os.path.join(path, i))), path)   # what a folder is answered with
        where = os.path.relpath(os.path.realpath(path), ROOT).split(os.sep)   # where it really leads, links followed
        if where[0] not in OPEN and where != [*OWN, "motions.json"] and not (where[:2] == OWN and where[-1].endswith(".vrma") and os.path.isfile(os.path.join(*where))): self.send_error(404); return None
        here = where[2:] if where[0] == "characters" and os.path.isdir(os.path.join(*where[:2])) else None   # within a character
        if here == ["out", f"{where[1]}.vrm"] and self.command == "HEAD" and not os.path.exists(os.path.join(*where)): self.send_response(204); self.end_headers(); return None   # not built yet: the page waits for it
        none = b"[]" if where == [*OWN, "motions.json"] else b"null" if where == ["characters", "index.json"] or here in (["sheet.json"], ["out", "ask.json"]) else None
        if none and not os.path.exists(os.path.join(*where)):   # the page asks for what need not be there, and a browser notes each 404 as an error
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(none))); self.end_headers(); return io.BytesIO(none)
        return super().send_head()
    def log_message(self, *_): pass

port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("FIGUREWRIGHT_PORT", 8797))
ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); os.chdir(ROOT)
print(f"http://127.0.0.1:{port}/preview/", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
