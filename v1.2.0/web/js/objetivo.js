// Objetivo semanal (pestaña Cuenta): valor vigente, historial y alta de un cambio con fecha de entrada en vigor.
import * as api from "./api.js";
import { formato } from "./calculo.js";
import { objetivoDe } from "./resumen.js";

const $ = (id) => document.getElementById(id);
const aviso = (t, tipo) => { $("omsg").textContent = t; $("omsg").className = tipo || ""; };
const lunesActual = () => {
  const h = new Date(), d = new Date(Date.UTC(h.getFullYear(), h.getMonth(), h.getDate()));
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
};

export async function cargarObjetivo() {
  try {
    const lista = await api.objetivos(), v = objetivoDe(lunesActual(), lista);
    $("o-actual").textContent = v === null ? "—" : formato(v);
    $("o-desde").min = lunesActual();
    $("o-hist").replaceChildren(...lista.map((o) => {
      const li = document.createElement("li");
      li.textContent = `${o.vigente_desde.startsWith("1970") ? "Valor inicial" : "Desde " + o.vigente_desde}: ${formato(o.minutos)} (${o.creado_por})`;
      return li;
    }));
  } catch (e) { aviso(e.message, "error"); }
}

$("fo").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const horas = parseFloat($("o-horas").value.replace(",", ".")), desde = $("o-desde").value;
  if (!(horas > 0) || !desde) return aviso("Indica las horas y la fecha de entrada en vigor.", "error");
  $("o-guardar").disabled = true;
  try {
    await api.crearObjetivo(horas, desde);
    aviso("Objetivo guardado.", "ok"); $("o-horas").value = ""; $("o-desde").value = "";
    await cargarObjetivo();
  } catch (e) { aviso(e.message, "error"); }
  finally { $("o-guardar").disabled = false; }
});
