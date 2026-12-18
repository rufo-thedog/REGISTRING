import { validar } from "./validation.js";
import * as api from "./api.js";
import { abrirLibro } from "./libro.js";
import { cargarObjetivo } from "./objetivo.js";

const $ = (id) => document.getElementById(id);
const aviso = (el, texto, tipo) => { el.textContent = texto; el.className = tipo || ""; };
const hoy = () => new Date().toLocaleDateString("sv-SE"); // AAAA-MM-DD en hora local
try { localStorage.removeItem("token"); } catch {}       // restos del acceso por token de la v1.0.x

function irA(v) {
  for (const b of document.querySelectorAll("nav button")) b.classList.toggle("on", b.dataset.v === v);
  for (const s of ["fichar", "libro", "cuenta"]) $("v-" + s).hidden = s !== v;
  if (v === "libro") abrirLibro();
  if (v === "cuenta") cargarObjetivo();
}
function mostrarLogin() { $("app").hidden = true; $("v-login").hidden = false; }
function mostrarApp(usuario) {
  $("v-login").hidden = true; $("app").hidden = false;
  $("quien").textContent = usuario; $("fecha").value = hoy(); irA("fichar");
}
document.addEventListener("sesion-caducada", mostrarLogin);
for (const b of document.querySelectorAll("nav button")) b.addEventListener("click", () => irA(b.dataset.v));

$("fl").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("entrar").disabled = true; aviso($("lgmsg"), "Comprobando…");
  try {
    mostrarApp((await api.login($("usuario").value.trim(), $("password").value)).usuario);
    aviso($("lgmsg"), "");
  } catch (e) { aviso($("lgmsg"), e.message, "error"); }
  finally { $("password").value = ""; $("entrar").disabled = false; }
});

$("f").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("f").classList.remove("guardado");
  const registro = { fecha: $("fecha").value, entrada: $("entrada").value, salida: $("salida").value };
  const v = validar(registro);
  if (!v.ok) return aviso($("msg"), v.error, "error");
  if (v.diaSiguiente && !confirm(`La salida (${registro.salida}) es del día siguiente. ¿Guardar así?`)) return;
  $("guardar").disabled = true; aviso($("msg"), "Guardando…");
  try {
    await api.guardar(registro);
    $("f").classList.add("guardado");
    aviso($("msg"), `Guardado: ${registro.entrada} a ${registro.salida}`, "ok");
    $("entrada").value = $("salida").value = "";
  } catch (e) { aviso($("msg"), e.message, "error"); }
  finally { $("guardar").disabled = false; }
});

$("fp").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if ($("p-nueva").value !== $("p-repite").value) return aviso($("pmsg"), "Las contraseñas nuevas no coinciden.", "error");
  $("cambiar").disabled = true;
  try {
    await api.cambiarPassword($("p-actual").value, $("p-nueva").value);
    aviso($("pmsg"), "Contraseña cambiada. Se han cerrado las demás sesiones.", "ok");
    $("fp").reset();
  } catch (e) { aviso($("pmsg"), e.message, "error"); }
  finally { $("cambiar").disabled = false; }
});

$("salir").addEventListener("click", async () => {
  try { await api.logout(); } catch {}
  mostrarLogin();
});

api.sesion().then((d) => mostrarApp(d.usuario)).catch((e) => {
  mostrarLogin();
  if (!/Sesión no iniciada/.test(e.message)) aviso($("lgmsg"), e.message, "error");
});

if ("serviceWorker" in navigator) {
  const habia = !!navigator.serviceWorker.controller;
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).then((r) => r.update());
  navigator.serviceWorker.addEventListener("controllerchange", () => { if (habia) location.reload(); }); // aplica la versión nueva
}
