import { listar } from "./api.js";
import { resumenMes, formato, MESES } from "./calculo.js";

const $ = (id) => document.getElementById(id);
const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const hoy = () => { const h = new Date(); return [h.getFullYear(), h.getMonth() + 1]; };
let datos = [], año, mes;

function etiqueta(d) {
  const [y, m, dd] = d.fecha.split("-").map(Number);
  const sig = d.entrada && d.salida && d.salida < d.entrada ? " (+1 día)" : "";
  return `${DIAS[new Date(Date.UTC(y, m - 1, dd)).getUTCDay()]} ${String(dd).padStart(2, "0")}/${String(m).padStart(2, "0")}\n${d.entrada || "--:--"} – ${d.salida || "--:--"}${sig}`;
}

function pintar() {
  const r = resumenMes(datos, año, mes), [ha, hm] = hoy();
  $("mes").textContent = `${MESES[mes - 1]} ${año}`;
  $("sig").disabled = año * 12 + mes >= ha * 12 + hm;
  const caja = $("semanas"); caja.replaceChildren();
  for (const s of r.semanas) {
    const sec = el("section", "semana"), t = el("table");
    const cab = t.createTHead().insertRow();
    cab.append(el("th", null, "Fecha y horario"), el("th", "h", "Horas trabajadas"));
    const cuerpo = t.createTBody();
    if (!s.dias.length) { const c = el("td", "vacio", "Sin registros"); c.colSpan = 2; cuerpo.insertRow().append(c); }
    for (const d of s.dias) cuerpo.insertRow().append(el("td", "f", etiqueta(d)), el("td", d.incompleto ? "h inc" : "h", d.incompleto ? "Incompleto" : formato(d.minutos)));
    const tot = el("p", "t"); tot.append(el("span", null, `T${s.n} · Total de la semana`), el("strong", null, formato(s.totalMin)));
    sec.append(el("h3", null, `S${s.n}`), t, tot); caja.append(sec);
  }
  $("total").replaceChildren(el("span", "et", "TOTAL MENSUAL"), el("strong", null, formato(r.totalMin)));
  $("lmsg").className = r.incompletos ? "error" : "";
  $("lmsg").textContent = r.incompletos ? `${r.incompletos} registro(s) incompleto(s) sin contabilizar.` : "";
}

export async function abrirLibro() {
  if (!año) [año, mes] = hoy();
  try { datos = await listar(); pintar(); }
  catch (e) { $("semanas").replaceChildren(); $("lmsg").className = "error"; $("lmsg").textContent = e.message; }
}

function mover(d) { mes += d; if (mes < 1) { mes = 12; año--; } if (mes > 12) { mes = 1; año++; } pintar(); }
$("ant").addEventListener("click", () => mover(-1));
$("sig").addEventListener("click", () => mover(1));
