"""The web server. Standard library only."""
import argparse, errno, io, json, os, re, socket, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from PIL import Image
from . import __version__, codes, fonts, layout, media, printing, simulator
from .store import Store, StoreError

STATIC = os.path.join(os.path.dirname(__file__), "static")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".webmanifest": "application/manifest+json"}
MAX_BODY = 5_000_000


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "LabelPrinter", ""
    protocol_version = "HTTP/1.1"
    timeout = 60
    store = None

    def log_message(self, *a): pass

    def out(self, code, body, ctype="application/json; charset=utf-8", **head):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'")
        head.setdefault("Cache_Control", "no-store")
        for k, v in head.items(): self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)

    def fail(self, code, text): self.out(code, {"error": text})

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        u = urlsplit(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/api/catalog":
                return self.out(200, {**media.CATALOG, "fonts": {n: {"bold": bool(f[1]), "italic": bool(f[2])} for n, f in fonts.FAMILIES.items()}, "codes": codes.KINDS})
            if u.path == "/api/status": return self.out(200, self.status())
            if u.path == "/api/designs": return self.out(200, self.store.all())
            if u.path == "/api/job": return self.out(200, printing.job_state(q.get("id", "")))
            if u.path == "/api/sim.png": return self.sim(q.get("id", ""))
            if u.path == "/api/backup":
                return self.out(200, self.store.backup(), Content_Disposition='attachment; filename="label-printer-backup.json"')
            if u.path == "/healthz": return self.out(200, {"ok": True, "version": __version__})
            name = "index.html" if u.path == "/" else u.path.lstrip("/")
            if re.fullmatch(r"[\w-]+\.\w+", name) and os.path.splitext(name)[1] in TYPES and os.path.isfile(os.path.join(STATIC, name)):
                with open(os.path.join(STATIC, name), "rb") as f:
                    return self.out(200, f.read(), TYPES[os.path.splitext(name)[1]], Cache_Control="no-cache")
            self.fail(404, "Not found.")
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception as e: self.oops(e)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= MAX_BODY:
                self.close_connection = True
                return self.fail(413, "That's too big.")
            raw = self.rfile.read(n)
            # Another website can't add this header, so it can't print or delete from a visitor's browser.
            if self.headers.get("X-Label-Printer") != "1": return self.fail(403, "This has to come from the Label Printer page.")
            try: b = json.loads(raw or b"{}")
            except ValueError: return self.fail(400, "That couldn't be read.")
            if not isinstance(b, dict): return self.fail(400, "That couldn't be read.")
            p = urlsplit(self.path).path
            if p == "/api/preview": return self.out(200, layout.describe(layout.render(b)))
            if p == "/api/print": return self.print(b)
            if p == "/api/save":
                layout.render(b.get("design"))                       # refuse to keep something that can't be drawn
                return self.out(200, self.store.save(b.get("name"), b["design"], b.get("id")))
            if p == "/api/delete": self.store.delete(b.get("id")); return self.out(200, {"ok": True})
            if p == "/api/settings": self.store.change_settings(b); return self.out(200, self.status())
            if p == "/api/restore": return self.out(200, {"restored": self.store.restore(b)})
            if p == "/api/cancel": printing.cancel(str(b.get("id", ""))); return self.out(200, {"ok": True})
            self.fail(404, "Not found.")
        except (media.BadDesign, StoreError) as e: self.fail(400, str(e))
        except printing.PrintError as e: self.fail(502, str(e))
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception as e: self.oops(e)

    def oops(self, e):
        print(f"{type(e).__name__}: {e}", file=sys.stderr, flush=True)
        try: self.fail(500, "Something went wrong on the label server.")
        except OSError: pass

    def status(self):
        s, found = self.store.settings(), printing.queues()
        side = {}
        for kind in ("label", "tape"):
            q = printing.choose(kind, s, found)
            if q == printing.SIM: side[kind] = {"queue": q, "ok": True, "text": "Practice printer"}
            elif not q: side[kind] = {"queue": None, "ok": False, "text": "No Dymo found for " + ("labels" if kind == "label" else "tape")}
            else: side[kind] = {"queue": q, **printing.queue_state(q)}
        return {"version": __version__, "printers": side, "queues": found, "settings": s, "driver": simulator.driver_installed(),
                "mirror": bool(self.store.mirror), "mirror_problem": self.store.mirror_problem}

    def print(self, b):
        r = layout.render(b.get("design"))
        copies = int(media.num(b.get("copies", 1), 1, 99, "Copies"))
        stop = [p["text"] for p in r.problems if p["stop"]]
        if stop: return self.fail(400, stop[0])
        if r.empty: return self.fail(400, "There's nothing to print yet.")
        if not r.fits and b.get("anyway") is not True:
            return self.out(409, {"error": "This doesn't fit. The red part won't print.", "fit": True})
        s = self.store.settings()
        kind = r.media.kind
        q = printing.SIM if b.get("practice") is True else printing.choose(kind, s)
        if not q: return self.fail(409, "No Dymo is set up for " + ("labels" if kind == "label" else "tape") + " on this computer. Try the practice printer, or see Settings.")
        job = printing.send(r, copies, q, s)
        if q != printing.SIM:
            self.store.change_settings({"loaded": {**s["loaded"], kind: b["design"]["media"]}})
        self.out(200, {**job, "practice": q == printing.SIM})

    def sim(self, id):
        j = printing.simulated(id)
        if not j: return self.fail(404, "That practice print is gone.")
        im = j["image"].convert("L").point(lambda v: 0 if v else 255)
        if j["rot"]: im = im.transpose({90: Image.Transpose.ROTATE_90, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_270}[j["rot"]])
        buf = io.BytesIO(); im.save(buf, "PNG"); self.out(200, buf.getvalue(), "image/png")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64
    address_family = socket.AF_INET6 if socket.has_dualstack_ipv6() else socket.AF_INET
    def server_bind(self):
        if self.address_family == socket.AF_INET6:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def listen(port):
    """Listen on IPv6 and IPv4 together, or on IPv4 alone where IPv6 is switched off."""
    try:
        return Server(("::", port), Handler)
    except OSError as e:
        if e.errno in (errno.EADDRINUSE, errno.EACCES): raise
        Server.address_family = socket.AF_INET
        return Server(("0.0.0.0", port), Handler)


def main():
    a = argparse.ArgumentParser(prog="labelprinter", description="Design and print labels on a Dymo from any browser at home.")
    a.add_argument("--port", type=int, default=int(os.environ.get("LABEL_PORT", 8420)))
    a.add_argument("--data", default=os.environ.get("LABEL_DATA", os.path.expanduser("~/.local/share/label-printer")))
    a.add_argument("--mirror", default=os.environ.get("LABEL_BACKUP_DIR", ""))
    o = a.parse_args()
    Handler.store = Store(o.data, o.mirror)
    try:
        srv = listen(o.port)
    except OSError as e:
        sys.exit(f"Can't use port {o.port}: {e.strerror}. Set another with LABEL_PORT.")
    print(f"Label Printer {__version__} is on port {o.port}", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
