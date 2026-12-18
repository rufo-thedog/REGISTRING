// Resumen mensual y balance semanal. Usa la estructura de resumenMes() sin modificarla.
import { formato } from "./calculo.js";

const iso = (t) => new Date(t).toISOString().slice(0, 10);
export const signo = (m) => (m > 0 ? "+" : m < 0 ? "-" : "") + formato(Math.abs(m));
export const numJornadas = (r) => r.semanas.reduce((t, s) => t + s.dias.filter((d) => !d.incompleto).length, 0);

// Objetivo en vigor en una semana: el último cambio con fecha <= lunes de esa semana (a igual fecha, el último registrado).
export function objetivoDe(lunes, lista) {
  const v = lista.filter((o) => o.vigente_desde <= lunes)
    .sort((a, b) => (a.vigente_desde === b.vigente_desde ? b.id - a.id : a.vigente_desde < b.vigente_desde ? 1 : -1));
  return v.length ? v[0].minutos : null;
}

// Balance solo en semanas completas dentro del mes (lunes a domingo) y ya terminadas; en las demás, null.
export function conBalance(r, lista, hoy) {
  const desfase = (new Date(Date.UTC(r.año, r.mes - 1, 1)).getUTCDay() + 6) % 7;
  const dias = new Date(Date.UTC(r.año, r.mes, 0)).getUTCDate();
  return r.semanas.map((s) => {
    const ini = (s.n - 1) * 7 - desfase + 1; // día del mes del lunes (puede ser <= 0)
    const lunes = iso(Date.UTC(r.año, r.mes - 1, ini)), domingo = iso(Date.UTC(r.año, r.mes - 1, ini + 6));
    const obj = ini >= 1 && ini + 6 <= dias && domingo < hoy ? objetivoDe(lunes, lista) : null;
    return { n: s.n, totalMin: s.totalMin, balance: obj === null ? null : s.totalMin - obj };
  });
}

export function textoResumen(r, filas, nombreMes) {
  return [
    `RESUMEN MENSUAL - ${nombreMes} ${r.año}`, `Horas trabajadas: ${formato(r.totalMin)}`, `Jornadas: ${numJornadas(r)}`, "", "Semanas:",
    ...filas.map((f) => `S${f.n}: ${formato(f.totalMin)} | balance: ${f.balance === null ? "—" : signo(f.balance)}`),
  ].join("\n");
}
