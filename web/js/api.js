// Repositorio remoto. Si algún día cambia el almacenamiento, solo cambia este archivo.
const leerToken = () => { try { return localStorage.getItem("token") || ""; } catch { return ""; } };
const guardarToken = (t) => { try { localStorage.setItem("token", t); } catch {} };

async function enviar(opciones, token) {
  try {
    return await fetch("/api/jornadas", { ...opciones, headers: { "Content-Type": "application/json", Authorization: "Bearer " + token } });
  } catch {
    throw new Error("No hay conexión con el servidor. Comprueba que Tailscale está activo.");
  }
}

async function llamar(opciones) {
  let token = leerToken();
  let r = token ? await enviar(opciones, token) : { status: 401 };
  if (r.status === 401) {
    token = (prompt("Introduce el token de acceso") || "").trim();
    if (!token) throw new Error("Hace falta el token.");
    r = await enviar(opciones, token);
    if (r.status === 401) throw new Error("El token no es correcto.");
    guardarToken(token);
  }
  const datos = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(datos.error || "No se pudo completar la operación.");
  return datos;
}

export const guardar = (registro) => llamar({ method: "POST", body: JSON.stringify(registro) });
export const listar = () => llamar({ method: "GET" });
