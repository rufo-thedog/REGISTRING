"""REGISTRING v1.2.0: API, autenticación y servidor de la PWA. Solo biblioteca estándar de Python."""
import getpass, hashlib, hmac, json, os, re, secrets, sqlite3, sys, time, traceback
from datetime import date, datetime, timedelta
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

VERSION = "1.2.0"
DB = os.environ.get("DB_PATH", "data/jornadas.db")
WEB = os.environ.get("WEB_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web"))
SEGURA = os.environ.get("COOKIE_SECURE", "1") != "0"      # cookie Secure; 0 solo en desarrollo sin HTTPS
COOKIE = "__Host-sid" if SEGURA else "sid"
SESION_S = 30 * 86400
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
USUARIO = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
CSP = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"

ESQUEMA = """BEGIN;
CREATE TABLE IF NOT EXISTS jornadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL, entrada TEXT NOT NULL, salida TEXT NOT NULL,
    UNIQUE (fecha, entrada, salida));
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE COLLATE NOCASE, hash TEXT NOT NULL, creado_en TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sesiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, token_hash TEXT NOT NULL UNIQUE,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    csrf TEXT NOT NULL, expira INTEGER NOT NULL, renovada INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS modificaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, jornada_id INTEGER NOT NULL,
    cuando TEXT NOT NULL, usuario TEXT NOT NULL, antes TEXT NOT NULL, despues TEXT NOT NULL);
PRAGMA user_version = 2;
COMMIT;"""

# v1.2.0: eliminación lógica (columnas nuevas + unicidad solo entre jornadas activas) y objetivo semanal.
# SQLite no permite quitar la restricción UNIQUE de la tabla, así que se reconstruye conservando todos los registros e ids.
MIGRACION_V3 = """BEGIN;
CREATE TABLE jornadas_nueva (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL, entrada TEXT NOT NULL, salida TEXT NOT NULL,
    eliminada_en TEXT, eliminada_por TEXT);
INSERT INTO jornadas_nueva (id, fecha, entrada, salida) SELECT id, fecha, entrada, salida FROM jornadas;
DROP TABLE jornadas;
ALTER TABLE jornadas_nueva RENAME TO jornadas;
CREATE UNIQUE INDEX uq_jornada_activa ON jornadas (fecha, entrada, salida) WHERE eliminada_en IS NULL;
CREATE TABLE IF NOT EXISTS objetivos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, minutos INTEGER NOT NULL CHECK (minutos > 0),
    vigente_desde TEXT NOT NULL, creado_en TEXT NOT NULL, creado_por TEXT NOT NULL);
INSERT INTO objetivos (minutos, vigente_desde, creado_en, creado_por)
    VALUES (1800, '1970-01-01', strftime('%Y-%m-%dT%H:%M:%S', 'now'), 'sistema');
PRAGMA user_version = 3;
COMMIT;"""


class Rechazo(Exception):
    def __init__(self, codigo, mensaje):
        self.codigo, self.mensaje = codigo, mensaje


# ---------- Base de datos y migración ----------
def conectar():
    c = sqlite3.connect(DB, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def copia_seguridad(origen, etiqueta):
    d = os.path.join(os.path.dirname(os.path.abspath(DB)), "backup")
    os.makedirs(d, exist_ok=True)
    ruta = os.path.join(d, f"jornadas-{etiqueta}-{datetime.now():%Y%m%d-%H%M%S}.db")
    destino = sqlite3.connect(ruta)
    origen.backup(destino)
    destino.close()
    return ruta


def migrar():
    """Idempotente. Copia previa si ya había datos; la v3 reconstruye 'jornadas' sin perder registros."""
    os.makedirs(os.path.dirname(os.path.abspath(DB)), exist_ok=True)
    existia = os.path.exists(DB)
    c = conectar()
    v = c.execute("PRAGMA user_version").fetchone()[0]
    if v < 3:
        if existia and c.execute("SELECT 1 FROM sqlite_master WHERE name='jornadas'").fetchone():
            print("Copia previa a la migración:", copia_seguridad(c, "pre-v1.2.0"), flush=True)
        if v < 2:
            c.executescript(ESQUEMA)
        c.executescript(MIGRACION_V3)
    c.close()


# ---------- Contraseñas, sesiones y límite de intentos ----------
def hashear(p):
    sal = os.urandom(16)
    h = hashlib.scrypt(p.encode(), salt=sal, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${sal.hex()}${h.hex()}"


def verificar(p, guardado):
    try:
        _, n, r, pp, sal, h = guardado.split("$")
        calc = hashlib.scrypt(p.encode(), salt=bytes.fromhex(sal), n=int(n), r=int(r), p=int(pp), dklen=32)
        return hmac.compare_digest(calc.hex(), h)
    except (ValueError, TypeError):
        return False


DUMMY = hashear("relleno-para-igualar-tiempos")
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()   # solo para tokens aleatorios, nunca para contraseñas
_fallos = {}


def bloqueado(u):
    e = _fallos.get(u)
    return bool(e and e[1] > time.time())


def fallo(u):
    e = _fallos.setdefault(u, [0, 0])
    e[0] += 1
    if e[0] >= 5:
        e[0], e[1] = 0, time.time() + 900
    if len(_fallos) > 1000:
        for k in [k for k, v in _fallos.items() if v[1] < time.time() and v[0] == 0]:
            del _fallos[k]


def revisar_password(p):
    if not isinstance(p, str) or len(p) < 12:
        return "La contraseña debe tener al menos 12 caracteres."
    return "La contraseña es demasiado larga." if len(p) > 200 else None


def galleta(token, max_age=SESION_S):
    return f"{COOKIE}={token}; Max-Age={max_age}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SEGURA else "")


# ---------- Jornadas ----------
def intervalo(fecha, entrada, salida):
    base = date.fromisoformat(fecha).toordinal() * 1440
    a = base + int(entrada[:2]) * 60 + int(entrada[3:])
    b = base + int(salida[:2]) * 60 + int(salida[3:])
    return a, (b + 1440 if b < a else b)


def validar(d):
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


def escribir(c, f, e, s, id_=None, quien=""):
    """Crea (id_ None) o edita una jornada. Una edición guarda los valores anteriores en 'modificaciones'."""
    a, b = intervalo(f, e, s)
    d0 = date.fromisoformat(f).toordinal()
    fechas = tuple(date.fromordinal(d0 + i).isoformat() for i in (-1, 0, 1))
    c.execute("BEGIN IMMEDIATE")
    try:
        if id_ is not None:
            antes = c.execute("SELECT fecha, entrada, salida FROM jornadas WHERE id=? AND eliminada_en IS NULL", (id_,)).fetchone()
            if not antes:
                raise Rechazo(404, "La jornada no existe.")
            if tuple(antes) == (f, e, s):
                c.execute("ROLLBACK")
                return id_
        filas = c.execute("SELECT fecha, entrada, salida FROM jornadas WHERE fecha IN (?,?,?) AND eliminada_en IS NULL AND (? IS NULL OR id <> ?)", fechas + (id_, id_)).fetchall()
        if any(tuple(r) == (f, e, s) for r in filas):
            raise Rechazo(409, "Esta jornada ya está registrada.")
        for r in filas:
            a2, b2 = intervalo(*tuple(r))
            if a < b2 and a2 < b:
                raise Rechazo(409, f"Se solapa con la jornada del {r['fecha']} de {r['entrada']} a {r['salida']}.")
        if id_ is None:
            id_ = c.execute("INSERT INTO jornadas (fecha, entrada, salida) VALUES (?,?,?)", (f, e, s)).lastrowid
        else:
            c.execute("UPDATE jornadas SET fecha=?, entrada=?, salida=? WHERE id=?", (f, e, s, id_))
            c.execute("INSERT INTO modificaciones (jornada_id, cuando, usuario, antes, despues) VALUES (?,?,?,?,?)",
                      (id_, datetime.now().isoformat(timespec="seconds"), quien,
                       json.dumps(dict(antes)), json.dumps({"fecha": f, "entrada": e, "salida": s})))
        c.execute("COMMIT")
        return id_
    except sqlite3.IntegrityError:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise Rechazo(409, "Esta jornada ya está registrada.")
    except BaseException:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise


def eliminar(c, id_, quien):
    """Eliminación lógica: la fila se conserva con quién y cuándo, y queda registrada en 'modificaciones'."""
    c.execute("BEGIN IMMEDIATE")
    try:
        antes = c.execute("SELECT fecha, entrada, salida FROM jornadas WHERE id=? AND eliminada_en IS NULL", (id_,)).fetchone()
        if not antes:
            raise Rechazo(404, "La jornada no existe.")
        ahora = datetime.now().isoformat(timespec="seconds")
        c.execute("UPDATE jornadas SET eliminada_en=?, eliminada_por=? WHERE id=?", (ahora, quien, id_))
        c.execute("INSERT INTO modificaciones (jornada_id, cuando, usuario, antes, despues) VALUES (?,?,?,?,?)",
                  (id_, ahora, quien, json.dumps(dict(antes)), json.dumps({"eliminada": True})))
        c.execute("COMMIT")
        return id_
    except BaseException:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise


def validar_objetivo(d):
    """Horas por semana (múltiplos de 0,25) y lunes de entrada en vigor, nunca en semanas ya pasadas."""
    h, desde = d.get("horas"), d.get("desde")
    if isinstance(h, bool) or not isinstance(h, (int, float)):
        raise Rechazo(422, "Las horas no son válidas.")
    try:
        minutos = round(h * 60)
    except (ValueError, OverflowError):
        raise Rechazo(422, "Las horas no son válidas.")
    if minutos % 15 or not 60 <= minutos <= 4800:
        raise Rechazo(422, "Las horas deben estar entre 1 y 80, en múltiplos de 0,25.")
    try:
        if not (isinstance(desde, str) and FECHA.match(desde)):
            raise ValueError
        d0 = date.fromisoformat(desde)
    except ValueError:
        raise Rechazo(422, "La fecha no es válida.")
    if d0.weekday() != 0:
        raise Rechazo(422, "La fecha de entrada en vigor debe ser un lunes.")
    hoy = date.today()
    if d0 < hoy - timedelta(days=hoy.weekday()):
        raise Rechazo(422, "No se puede aplicar a semanas ya pasadas: los balances anteriores no cambian.")
    return minutos, desde


# ---------- HTTP ----------
class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json"}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def end_headers(self):
        for k, v in (("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                     ("X-Frame-Options", "DENY"), ("Content-Security-Policy", CSP)):
            self.send_header(k, v)
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)

    def responder(self, codigo, obj, cookie=None):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        cookie = cookie or (galleta(self.renovar) if self.renovar else None)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(cuerpo)

    def cuerpo(self):
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            raise Rechazo(415, "Se esperaba JSON.")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 4096:
                raise Rechazo(413, "Petición demasiado grande.")
            d = json.loads(self.rfile.read(n) or b"null")
        except ValueError:
            raise Rechazo(422, "Datos no válidos.")
        if not isinstance(d, dict):
            raise Rechazo(422, "Datos no válidos.")
        return d

    def sesion(self, c, escribe):
        try:
            m = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
        except Exception:
            m = None
        ahora = int(time.time())
        f = c.execute("SELECT s.id, s.csrf, s.renovada, u.id AS uid, u.nombre FROM sesiones s JOIN usuarios u ON u.id = s.usuario_id "
                      "WHERE s.token_hash=? AND s.expira>?", (sha(m.value), ahora)).fetchone() if m and m.value else None
        if not f:
            raise Rechazo(401, "Sesión no iniciada.")
        if escribe and not hmac.compare_digest(self.headers.get("X-CSRF-Token", "").encode(), f["csrf"].encode()):
            raise Rechazo(403, "Petición no válida.")
        if ahora - f["renovada"] > 86400:   # sesión deslizante: se renueva como mucho una vez al día
            c.execute("UPDATE sesiones SET expira=?, renovada=? WHERE id=?", (ahora + SESION_S, ahora, f["id"]))
            self.renovar = m.value
        return f

    def login(self, c):
        d = self.cuerpo()
        u, p = str(d.get("usuario", "")).strip()[:64], str(d.get("password", ""))[:200]
        if not u or not p:
            raise Rechazo(422, "Introduce usuario y contraseña.")
        if bloqueado(u.lower()):
            raise Rechazo(429, "Demasiados intentos fallidos. Espera 15 minutos.")
        fila = c.execute("SELECT id, nombre, hash FROM usuarios WHERE nombre=?", (u,)).fetchone()
        if not (verificar(p, fila["hash"] if fila else DUMMY) and fila):
            fallo(u.lower())
            raise Rechazo(401, "Usuario o contraseña incorrectos.")
        _fallos.pop(u.lower(), None)
        ahora, token, csrf = int(time.time()), secrets.token_urlsafe(32), secrets.token_urlsafe(24)
        c.execute("DELETE FROM sesiones WHERE expira < ?", (ahora,))
        c.execute("INSERT INTO sesiones (token_hash, usuario_id, csrf, expira, renovada) VALUES (?,?,?,?,?)",
                  (sha(token), fila["id"], csrf, ahora + SESION_S, ahora))
        self.responder(200, {"usuario": fila["nombre"], "csrf": csrf, "version": VERSION}, galleta(token))

    def cambiar_password(self, c, f):
        d = self.cuerpo()
        actual, nueva = str(d.get("actual", ""))[:200], d.get("nueva")
        clave = f["nombre"].lower()
        if bloqueado(clave):
            raise Rechazo(429, "Demasiados intentos fallidos. Espera 15 minutos.")
        if not verificar(actual, c.execute("SELECT hash FROM usuarios WHERE id=?", (f["uid"],)).fetchone()["hash"]):
            fallo(clave)
            raise Rechazo(403, "La contraseña actual no es correcta.")
        if (err := revisar_password(nueva)):
            raise Rechazo(422, err)
        if nueva == actual:
            raise Rechazo(422, "La contraseña nueva debe ser distinta.")
        c.execute("UPDATE usuarios SET hash=? WHERE id=?", (hashear(nueva), f["uid"]))
        c.execute("DELETE FROM sesiones WHERE usuario_id=? AND id<>?", (f["uid"], f["id"]))
        self.responder(200, {"ok": True})

    def api(self, c, m, ruta):
        if (m, ruta) == ("POST", "/api/login"):
            return self.login(c)
        f = self.sesion(c, m != "GET")
        if (m, ruta) == ("GET", "/api/sesion"):
            return self.responder(200, {"usuario": f["nombre"], "csrf": f["csrf"], "version": VERSION})
        if (m, ruta) == ("POST", "/api/logout"):
            c.execute("DELETE FROM sesiones WHERE id=?", (f["id"],))
            return self.responder(200, {"ok": True}, galleta("", 0))
        if (m, ruta) == ("POST", "/api/password"):
            return self.cambiar_password(c, f)
        if (m, ruta) == ("GET", "/api/jornadas"):
            return self.responder(200, [dict(r) for r in c.execute("SELECT id, fecha, entrada, salida FROM jornadas WHERE eliminada_en IS NULL ORDER BY fecha, entrada")])
        if (m, ruta) == ("POST", "/api/jornadas"):
            fe, en, sa = validar(self.cuerpo())
            return self.responder(201, {"id": escribir(c, fe, en, sa, None, f["nombre"]), "fecha": fe, "entrada": en, "salida": sa})
        if (m, ruta) == ("GET", "/api/objetivos"):
            return self.responder(200, [dict(r) for r in c.execute("SELECT id, minutos, vigente_desde, creado_en, creado_por FROM objetivos ORDER BY vigente_desde DESC, id DESC")])
        if (m, ruta) == ("POST", "/api/objetivos"):
            minutos, desde = validar_objetivo(self.cuerpo())
            c.execute("INSERT INTO objetivos (minutos, vigente_desde, creado_en, creado_por) VALUES (?,?,?,?)",
                      (minutos, desde, datetime.now().isoformat(timespec="seconds"), f["nombre"]))
            return self.responder(201, {"minutos": minutos, "vigente_desde": desde})
        mt = re.fullmatch(r"/api/jornadas/(\d+)", ruta)
        if m == "PUT" and mt:
            fe, en, sa = validar(self.cuerpo())
            return self.responder(200, {"id": escribir(c, fe, en, sa, int(mt.group(1)), f["nombre"]), "fecha": fe, "entrada": en, "salida": sa})
        if m == "DELETE" and mt:
            return self.responder(200, {"id": eliminar(c, int(mt.group(1)), f["nombre"])})
        raise Rechazo(404, "No encontrado.")

    def manejar(self, m):
        self.renovar = None
        ruta = self.path.split("?")[0]
        if not ruta.startswith("/api/"):
            return super().do_GET() if m == "GET" else self.responder(405, {"error": "Método no permitido."})
        c = conectar()
        try:
            self.api(c, m, ruta)
        except Rechazo as r:
            self.responder(r.codigo, {"error": r.mensaje})
        except Exception:
            traceback.print_exc()
            self.responder(500, {"error": "Error interno."})
        finally:
            c.close()

    do_GET = lambda self: self.manejar("GET")
    do_POST = lambda self: self.manejar("POST")
    do_PUT = lambda self: self.manejar("PUT")
    do_DELETE = lambda self: self.manejar("DELETE")


# ---------- Línea de órdenes (se ejecuta dentro del contenedor) ----------
def pedir_password():
    p = getpass.getpass("Contraseña (mínimo 12 caracteres): ")
    if p != getpass.getpass("Repite la contraseña: "):
        raise SystemExit("Las contraseñas no coinciden.")
    if (err := revisar_password(p)):
        raise SystemExit(err)
    return p


def cli(cmd):
    migrar()
    c = conectar()
    hay = c.execute("SELECT 1 FROM usuarios").fetchone()
    if cmd == "hay-usuarios":
        sys.exit(0 if hay else 1)
    if cmd == "crear-admin":
        if hay:
            raise SystemExit("Ya existe un usuario. Para recuperar el acceso usa: reset-password")
        n = input("Nombre de usuario (3-32: letras, números, . _ -): ").strip()
        if not USUARIO.match(n):
            raise SystemExit("Nombre de usuario no válido.")
        c.execute("INSERT INTO usuarios (nombre, hash, creado_en) VALUES (?,?,?)", (n, hashear(pedir_password()), datetime.now().isoformat(timespec="seconds")))
        print("Usuario creado.")
    elif cmd == "reset-password":
        n = input("Nombre de usuario: ").strip()
        f = c.execute("SELECT id FROM usuarios WHERE nombre=?", (n,)).fetchone()
        if not f:
            raise SystemExit("No existe ese usuario.")
        c.execute("UPDATE usuarios SET hash=? WHERE id=?", (hashear(pedir_password()), f["id"]))
        c.execute("DELETE FROM sesiones WHERE usuario_id=?", (f["id"],))
        print("Contraseña actualizada y sesiones cerradas.")
    else:
        raise SystemExit("Órdenes: crear-admin | reset-password | hay-usuarios")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli(sys.argv[1])
    else:
        migrar()
        c = conectar()
        if not c.execute("SELECT 1 FROM usuarios").fetchone():
            print("AVISO: no hay usuarios. Crea el administrador: docker compose exec jornada python app.py crear-admin", flush=True)
        c.close()
        ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
