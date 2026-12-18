// Reglas básicas del cliente. El servidor repite y amplía estas comprobaciones.
export function validar({ fecha, entrada, salida }) {
  if (!fecha || !entrada || !salida) return { ok: false, error: "Completa fecha, entrada y salida." };
  if (entrada === salida) return { ok: false, error: "La salida no puede coincidir con la entrada." };
  // Las horas tienen formato HH:MM, así que la comparación de texto es válida.
  return { ok: true, diaSiguiente: salida < entrada };
}
