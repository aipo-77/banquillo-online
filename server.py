# Servidor local de Banquillo: sirve el juego y guarda las salas multijugador.
# Solo usa la biblioteca estándar de Python 3.
import json, os, re, socket, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DIR = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(DIR, "banquillo.html")
FILE = os.path.join(DIR, "salas.json")
PORT = int(os.environ.get("PORT", "8080"))
OK = re.compile(r"^[A-Za-z0-9_\-:.@+]{1,200}(/[A-Za-z0-9_\-:.@+]{1,200}){0,15}$")
lock = threading.Lock()
try:
    store = json.load(open(FILE, encoding="utf-8"))
except Exception:
    store = {}
# borra salas de hace más de 3 días
for k in [k for k, v in store.items() if k.count("/") == 1 and time.time() * 1000 - v.get("cr", 0) > 3 * 864e5]:
    for x in [x for x in store if x == k or x.startswith(k + "/")]:
        del store[x]

def save():
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(store, f)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ct="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(b)
    def path_arg(self):
        p = parse_qs(urlparse(self.path).query).get("p", [""])[0]
        return p if OK.match(p) else None
    def do_GET(self):
        u = urlparse(self.path).path
        if u in ("/", "/banquillo.html"):
            return self.send(200, open(HTML, "rb").read(), "text/html; charset=utf-8")
        if u == "/api/ping": return self.send(200, {"ok": True})
        p = self.path_arg()
        if p is None: return self.send(400, {"error": "ruta no válida"})
        with lock:
            if u == "/api/get": return self.send(200, store.get(p))
            if u == "/api/list":
                n = p.count("/") + 1
                return self.send(200, [[k.split("/")[-1], v] for k, v in store.items() if k.startswith(p + "/") and k.count("/") == n])
        self.send(404, {"error": "no encontrado"})
    def do_POST(self):
        u = urlparse(self.path).path; p = self.path_arg()
        n = int(self.headers.get("Content-Length", 0))
        if p is None or p.count("/") % 2 == 0 or n > 262144: return self.send(400, {"error": "petición no válida"})
        try: d = json.loads(self.rfile.read(n))
        except Exception: return self.send(400, {"error": "json no válido"})
        if not isinstance(d, dict): return self.send(400, {"error": "se esperaba un objeto"})
        with lock:
            if u == "/api/set": store[p] = d
            elif u == "/api/upd": store[p] = {**store.get(p, {}), **d}
            else: return self.send(404, {"error": "no encontrado"})
            save()
        self.send(200, {"ok": True})

def ips():
    out = set()
    try:
        for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET): out.add(i[4][0])
    except Exception: pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); out.add(s.getsockname()[0]); s.close()
    except Exception: pass
    return sorted(i for i in out if not i.startswith("127."))

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    print("\n  BANQUILLO · servidor multijugador\n")
    print(f"  Tú (este ordenador):   http://localhost:{PORT}")
    for i in ips(): print(f"  Tus amigos (misma red): http://{i}:{PORT}")
    print("\n  Crea una sala en 🌐 Multijugador y pásales el código.")
    print("  Deja esta ventana abierta mientras juguéis. Ctrl+C para cerrar.\n")
    threading.Timer(1, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
