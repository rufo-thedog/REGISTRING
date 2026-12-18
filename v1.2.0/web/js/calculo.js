// Cálculo puro (sin DOM). resumenMes() devuelve la estructura que usará la exportación futura.
export const MESES = ["ENERO","FEBRERO","MARZO","ABRIL","MAYO","JUNIO","JULIO","AGOSTO","SEPTIEMBRE","OCTUBRE","NOVIEMBRE","DICIEMBRE"];
const HORA = /^([01]\d|2[0-3]):[0-5]\d$/;
const min = (h) => +h.slice(0, 2) * 60 + +h.slice(3);

// Minutos trabajados; null si el registro está incompleto. Salida menor que entrada = día siguiente.
export function duracion(entrada, salida) {
  if (!HORA.test(entrada || "") || !HORA.test(salida || "") || entrada === salida) return null;
  const a = min(entrada), b = min(salida);
  return b < a ? b + 1440 - a : b - a;
}

export const formato = (m) => `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min`;

// Semanas de lunes a domingo, recortadas al mes: S1 empieza el día 1 aunque no sea lunes.
// Una jornada pertenece a la fecha en que entra, aunque termine al día siguiente.
export function resumenMes(registros, año, mes) {
  const dias = new Date(Date.UTC(año, mes, 0)).getUTCDate();
  const desfase = (new Date(Date.UTC(año, mes - 1, 1)).getUTCDay() + 6) % 7; // lunes = 0
  const semanas = Array.from({ length: Math.floor((dias - 1 + desfase) / 7) + 1 }, (_, i) => ({ n: i + 1, dias: [], totalMin: 0 }));
  const pref = `${año}-${String(mes).padStart(2, "0")}-`;
  const delMes = registros.filter((r) => typeof r.fecha === "string" && r.fecha.startsWith(pref) && semanas[Math.floor((+r.fecha.slice(8, 10) - 1 + desfase) / 7)]);
  delMes.sort((x, y) => (x.fecha + (x.entrada || "")).localeCompare(y.fecha + (y.entrada || "")));
  let incompletos = 0;
  for (const r of delMes) {
    const s = semanas[Math.floor((+r.fecha.slice(8, 10) - 1 + desfase) / 7)];
    const minutos = duracion(r.entrada, r.salida);
    s.dias.push({ ...r, minutos, incompleto: minutos === null });
    if (minutos === null) incompletos++; else s.totalMin += minutos;
  }
  return { año, mes, semanas, incompletos, totalMin: semanas.reduce((t, s) => t + s.totalMin, 0) };
}
