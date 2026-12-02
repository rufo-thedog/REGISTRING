import { validar } from "./validation.js";
import { guardar } from "./api.js";
import { abrirLibro } from "./libro.js";

const $ = (id) => document.getElementById(id);
const form = $("f"), msg = $("msg"), boton = $("guardar");
const hoy = () => new Date().toLocaleDateString("sv-SE"); // AAAA-MM-DD en hora local
const mostrar = (texto, tipo) => { msg.textContent = texto; msg.className = tipo || ""; };

$("fecha").value = hoy();

for (const b of document.querySelectorAll("nav button")) {
  b.addEventListener("click", () => {
    for (const x of document.querySelectorAll("nav button")) x.classList.toggle("on", x === b);
    $("v-fichar").hidden = b.dataset.v !== "fichar";
    $("v-libro").hidden = b.dataset.v !== "libro";
    if (b.dataset.v === "libro") abrirLibro();
  });
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  form.classList.remove("guardado");
  const registro = { fecha: $("fecha").value, entrada: $("entrada").value, salida: $("salida").value };
  const v = validar(registro);
  if (!v.ok) return mostrar(v.error, "error");
  if (v.diaSiguiente && !confirm(`La salida (${registro.salida}) es del día siguiente. ¿Guardar así?`)) return;
  boton.disabled = true;
  mostrar("Guardando…");
  try {
    await guardar(registro);
    form.classList.add("guardado");
    mostrar(`Guardado: ${registro.entrada} a ${registro.salida}`, "ok");
    $("entrada").value = $("salida").value = "";
  } catch (e) {
    mostrar(e.message, "error");
  } finally {
    boton.disabled = false;
  }
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
