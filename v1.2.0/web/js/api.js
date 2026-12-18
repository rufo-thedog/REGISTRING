// Acceso al servidor. La sesión viaja en una cookie HttpOnly; aquí solo se guarda en memoria el token CSRF.
let csrf = "";

async function llamar(metodo, ruta, cuerpo) {
  let r;
  try {
    r = await fetch(ruta, {
      method: metodo, credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
      body: cuerpo ? JSON.stringify(cuerpo) : undefined,
    });
  } catch {
    throw new Error("No hay conexión con el servidor. Comprueba que Tailscale está activo.");
  }
  const datos = await r.json().catch(() => ({}));
  if (r.status === 401 && ruta !== "/api/login") { csrf = ""; document.dispatchEvent(new Event("sesion-caducada")); }
  if (!r.ok) throw new Error(datos.error || "No se pudo completar la operación.");
  return datos;
}

export const sesion = async () => { const d = await llamar("GET", "/api/sesion"); csrf = d.csrf; return d; };
export const login = async (usuario, password) => { const d = await llamar("POST", "/api/login", { usuario, password }); csrf = d.csrf; return d; };
export const logout = async () => { await llamar("POST", "/api/logout", {}); csrf = ""; };
export const cambiarPassword = (actual, nueva) => llamar("POST", "/api/password", { actual, nueva });
export const guardar = (registro) => llamar("POST", "/api/jornadas", registro);
export const editar = (id, registro) => llamar("PUT", `/api/jornadas/${id}`, registro);
export const listar = () => llamar("GET", "/api/jornadas");
export const eliminar = (id) => llamar("DELETE", `/api/jornadas/${id}`);
export const objetivos = () => llamar("GET", "/api/objetivos");
export const crearObjetivo = (horas, desde) => llamar("POST", "/api/objetivos", { horas, desde });
