import { listar, editar, eliminar, objetivos } from "./api.js";
import { validar } from "./validation.js";
import { conBalance, textoResumen, numJornadas, signo } from "./resumen.js";
import { resumenMes, formato, MESES } from "./calculo.js";

const $ = (id) => document.getElementById(id);
const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const hoy = () => { const h = new Date(); return [h.getFullYear(), h.getMonth() + 1]; };
let datos = [], lista = [], resumenActual = "", año, mes, sel = null, abierto = false;

function etiqueta(d) {
  const [y, m, dd] = d.fecha.split("-").map(Number);
  return `${DIAS[new Date(Date.UTC(y, m - 1, dd)).getUTCDay()]} ${String(dd).padStart(2, "0")}/${String(m).padStart(2, "0")}\n${d.entrada || "--:--"} – ${d.salida || "--:--"}`;
}

const aviso = (p, t, c) => { p.textContent = t; p.className = "emsg " + (c || ""); };

// Editor de una entrada: bloqueado por defecto; UNLOCK habilita los campos; el servidor valida de nuevo al guardar.
function editor(d) {
  const td = el("td", "edit"); td.colSpan = 2;
  const campo = (id, rot, tipo, val) => { const l = el("label", "campo", rot), i = el("input"); i.id = id; i.type = tipo; i.value = val; i.disabled = !abierto; l.append(i); return l; };
  const g = el("div", "horas3"), acc = el("div", "acciones"), m = el("p", "emsg");
  g.append(campo("e-fecha", "Fecha", "date", d.fecha), campo("e-entrada", "Entrada", "time", d.entrada), campo("e-salida", "Salida", "time", d.salida));
  if (!abierto) {
    const u = el("button", "unlock", "UNLOCK"); u.type = "button";
    u.onclick = () => { abierto = true; pintar(); };
    acc.append(u);
  } else {
    const s = el("button", "guardar2", "SAVE CHANGES"), c = el("button", "cancelar", "CANCEL");
    s.type = c.type = "button";
    c.onclick = () => { abierto = false; pintar(); };
    s.onclick = async () => {
      const reg = { fecha: $("e-fecha").value, entrada: $("e-entrada").value, salida: $("e-salida").value }, v = validar(reg);
      if (!v.ok) return aviso(m, v.error, "error");
      if (v.diaSiguiente && !confirm(`La salida (${reg.salida}) es del día siguiente. ¿Guardar así?`)) return;
      s.disabled = true; aviso(m, "Guardando…");
      try {
        await editar(d.id, reg); datos = await listar(); sel = null; abierto = false; pintar();
        $("lmsg").className = "ok"; $("lmsg").textContent = "Cambios guardados.";
      } catch (e) { aviso(m, e.message, "error"); s.disabled = false; }
    };
    const x = el("button", "borrar", "DELETE"); x.type = "button";
    x.onclick = async () => {
      if (!confirm(`¿Eliminar la jornada del ${d.fecha} (${d.entrada} – ${d.salida})?\nDesaparecerá de la aplicación y no se podrá restaurar desde ella.`)) return;
      x.disabled = true; aviso(m, "Eliminando…");
      try {
        await eliminar(d.id); datos = await listar(); sel = null; abierto = false; pintar();
        $("lmsg").className = "ok"; $("lmsg").textContent = "Jornada eliminada.";
      } catch (e) { aviso(m, e.message, "error"); x.disabled = false; }
    };
    acc.append(s, c, x);
  }
  td.append(g, acc, m);
  return td;
}

function elegir(id) { sel = sel === id ? null : id; abierto = false; pintar(); }

function pintar() {
  const r = resumenMes(datos, año, mes), [ha, hm] = hoy();
  $("mes").textContent = `${MESES[mes - 1]} ${año}`;
  const filas = conBalance(r, lista, new Date().toLocaleDateString("sv-SE"));
  resumenActual = textoResumen(r, filas, MESES[mes - 1]);
  $("res-horas").textContent = formato(r.totalMin);
  $("res-jornadas").textContent = String(numJornadas(r));
  $("res-semanas").replaceChildren();
  for (const f of filas) {
    $("res-semanas").insertRow().append(el("td", null, `Semana ${f.n}`), el("td", "h", formato(f.totalMin)),
      el("td", f.balance === null ? "h vacio" : f.balance < 0 ? "h neg" : "h", f.balance === null ? "—" : signo(f.balance)));
  }
  $("selmes").value = `${año}-${String(mes).padStart(2, "0")}`;
  $("manual").hidden = true; $("cmsg").textContent = "";
  $("sig").disabled = año * 12 + mes >= ha * 12 + hm;
  const caja = $("semanas"); caja.replaceChildren();
  for (const s of r.semanas) {
    const sec = el("section", "semana"), t = el("table");
    const cab = t.createTHead().insertRow();
    cab.append(el("th", null, "Fecha y horario"), el("th", "h", "Horas trabajadas"));
    const cuerpo = t.createTBody();
    if (!s.dias.length) { const c = el("td", "vacio", "Sin registros"); c.colSpan = 2; cuerpo.insertRow().append(c); }
    for (const d of s.dias) {
      const fila = cuerpo.insertRow(); fila.className = "reg" + (d.id === sel ? " sel" : ""); fila.tabIndex = 0;
      fila.append(el("td", "f", etiqueta(d)), el("td", d.incompleto ? "h inc" : "h", d.incompleto ? "Incompleto" : formato(d.minutos)));
      fila.onclick = () => elegir(d.id);
      fila.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); elegir(d.id); } };
      if (d.id === sel) cuerpo.insertRow().append(editor(d));
    }
    const tot = el("p", "t"); tot.append(el("span", null, `T${s.n} · Total de la semana`), el("strong", null, formato(s.totalMin)));
    sec.append(el("h3", null, `S${s.n}`), t, tot); caja.append(sec);
  }
  $("total").replaceChildren(el("span", "et", "TOTAL MENSUAL"), el("strong", null, formato(r.totalMin)));
  $("lmsg").className = r.incompletos ? "error" : "";
  $("lmsg").textContent = r.incompletos ? `${r.incompletos} registro(s) incompleto(s) sin contabilizar.` : "";
}

export async function abrirLibro() {
  if (!año) [año, mes] = hoy();
  sel = null; abierto = false;
  try { [datos, lista] = await Promise.all([listar(), objetivos()]); pintar(); }
  catch (e) { $("semanas").replaceChildren(); $("lmsg").className = "error"; $("lmsg").textContent = e.message; }
}

function mover(d) { sel = null; abierto = false; mes += d; if (mes < 1) { mes = 12; año--; } if (mes > 12) { mes = 1; año++; } pintar(); }
$("ant").addEventListener("click", () => mover(-1));
$("sig").addEventListener("click", () => mover(1));

// Copiar el resumen como texto plano; si el navegador no lo permite, se muestra el texto para copiarlo a mano.
async function copiar(texto) {
  try { await navigator.clipboard.writeText(texto); return true; } catch {}
  const t = document.createElement("textarea");
  t.value = texto; t.setAttribute("readonly", ""); t.className = "oculto"; document.body.append(t); t.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch {}
  t.remove(); return ok;
}
$("copiar").addEventListener("click", async () => {
  const ok = await copiar(resumenActual);
  $("cmsg").className = ok ? "ok" : "error";
  $("cmsg").textContent = ok ? "Resumen copiado." : "No se pudo copiar automáticamente. Selecciona el texto y cópialo.";
  $("manual").hidden = ok;
  if (!ok) { $("manual").value = resumenActual; $("manual").select(); }
});
$("selmes").addEventListener("change", () => {
  const v = $("selmes").value, [ha, hm] = hoy();
  if (!/^\d{4}-\d{2}$/.test(v)) return;
  const [a, m] = v.split("-").map(Number);
  if (m < 1 || m > 12 || a * 12 + m > ha * 12 + hm) return pintar();
  año = a; mes = m; sel = null; abierto = false; pintar();
});
