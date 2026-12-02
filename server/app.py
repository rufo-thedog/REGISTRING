"""API mínima y servidor de la PWA. Solo biblioteca estándar de Python."""
import hmac, json, os, re, sqlite3
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

DB = os.environ.get("DB_PATH", "data/jornadas.db")
TOKEN = os.environ.get("TOKEN", "")
WEB = os.environ.get("WEB_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web"))
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class Rechazo(Exception):
    def __init__(self, codigo, mensaje):
        self.codigo, self.mensaje = codigo, mensaje


def conectar():
    c = sqlite3.connect(DB, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    return c


def iniciar_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB)), exist_ok=True)
    c = conectar()
    c.execute("""CREATE TABLE IF NOT EXISTS jornadas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,      -- AAAA-MM-DD
        entrada TEXT NOT NULL,    -- HH:MM
        salida TEXT NOT NULL,     -- HH:MM; si es menor que la entrada, es del día siguiente
        UNIQUE (fecha, entrada, salida))""")
    c.close()


def intervalo(fecha, entrada, salida):
    """Minutos absolutos de inicio y fin; la salida menor que la entrada cuenta como día siguiente."""
    base = date.fromisoformat(fecha).toordinal() * 1440
    a = base + int(entrada[:2]) * 60 + int(entrada[3:])
    b = base + int(salida[:2]) * 60 + int(salida[3:])
    return a, (b + 1440 if b < a else b)


def validar(d):
    if not isinstance(d, dict):
        raise Rechazo(422, "Datos no válidos.")
    f, e, s = (d.get(k) for k in ("fecha", "entrada", "salida"))
    if not all(isinstance(x, str) and x for x in (f, e, s)):
        raise Rechazo(422, "Completa fecha, entrada y salida.")
    try:
        if not FECHA.match(f):
            raise ValueError
        date.fromisoformat(f)
    except ValueError:
        raise Rechazo(422, "La fecha no es válida.")
    if not (HORA.match(e) and HORA.match(s)):
        raise Rechazo(422, "La hora no es válida.")
    if e == s:
        raise Rechazo(422, "La salida no puede coincidir con la entrada.")
    return f, e, s


def guardar(f, e, s):
    a, b = intervalo(f, e, s)
    d0 = date.fromisoformat(f).toordinal()
    fechas = tuple(date.fromordinal(d0 + i).isoformat() for i in (-1, 0, 1))
    c = conectar()
    try:
        c.execute("BEGIN IMMEDIATE")
        filas = c.execute("SELECT fecha, entrada, salida FROM jornadas WHERE fecha IN (?,?,?)", fechas).fetchall()
        if any((r["fecha"], r["entrada"], r["salida"]) == (f, e, s) for r in filas):
            raise Rechazo(409, "Esta jornada ya está registrada.")
        for r in filas:
            a2, b2 = intervalo(r["fecha"], r["entrada"], r["salida"])
            if a < b2 and a2 < b:
                raise Rechazo(409, f"Se solapa con la jornada del {r['fecha']} de {r['entrada']} a {r['salida']}.")
        nuevo = c.execute("INSERT INTO jornadas (fecha, entrada, salida) VALUES (?,?,?)", (f, e, s)).lastrowid
        c.execute("COMMIT")
        return nuevo
    except BaseException:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise
    finally:
        c.close()


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def responder(self, codigo, obj):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def autorizado(self):
        dado = self.headers.get("Authorization", "").encode()
        return hmac.compare_digest(dado, ("Bearer " + TOKEN).encode())

    def do_POST(self):
        try:
            if self.path != "/api/jornadas":
                raise Rechazo(404, "No encontrado.")
            if not self.autorizado():
                raise Rechazo(401, "Token no válido.")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 4096:
                raise Rechazo(413, "Petición demasiado grande.")
            try:
                datos = json.loads(self.rfile.read(n) or b"null")
            except ValueError:
                raise Rechazo(422, "Datos no válidos.")
            f, e, s = validar(datos)
            self.responder(201, {"id": guardar(f, e, s), "fecha": f, "entrada": e, "salida": s})
        except Rechazo as r:
            self.responder(r.codigo, {"error": r.mensaje})

    def do_GET(self):
        if not self.path.startswith("/api/"):
            return super().do_GET()
        if self.path != "/api/jornadas":
            return self.responder(404, {"error": "No encontrado."})
        if not self.autorizado():
            return self.responder(401, {"error": "Token no válido."})
        c = conectar()
        filas = [dict(r) for r in c.execute("SELECT * FROM jornadas ORDER BY fecha, entrada")]
        c.close()
        self.responder(200, filas)


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Define la variable de entorno TOKEN.")
    iniciar_db()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
