# Arquitectura

## Visión general

```
Móvil (PWA) ──HTTPS──> Tailscale serve ──> contenedor Docker (127.0.0.1:8000)
                                              ├─ sirve web/ (archivos estáticos)
                                              └─ API /api/jornadas ──> SQLite (volumen /data)
```

Principio rector: una aplicación que hace una sola cosa, la hace bien y conserva los datos de forma fiable. Por eso no hay frameworks, no hay paso de compilación y el servidor usa solo la biblioteca estándar de Python.

## Modelo de datos

Tabla `jornadas`:

| Campo | Tipo | Notas |
|---|---|---|
| `id` | entero | Clave primaria |
| `fecha` | texto `AAAA-MM-DD` | Fecha de entrada |
| `entrada` | texto `HH:MM` | |
| `salida` | texto `HH:MM` | Si es menor que la entrada, es del día siguiente |

Restricción `UNIQUE (fecha, entrada, salida)`. La duración nunca se almacena: se calcula al leer, así los registros no pueden quedar incoherentes.

## Validación y concurrencia

El cliente comprueba lo básico para dar respuesta inmediata. El servidor repite todas las comprobaciones y es quien decide: formato de fecha y hora, duplicados y solapes (incluidas jornadas nocturnas del día anterior y siguiente). La comprobación y la inserción se hacen dentro de una transacción `BEGIN IMMEDIATE`.

## Cálculo del libro

`web/js/calculo.js` es puro (sin DOM). `resumenMes(registros, año, mes)` devuelve el mes ya estructurado:

```
{ año, mes, totalMin, incompletos,
  semanas: [ { n, totalMin, dias: [ { fecha, entrada, salida, minutos, incompleto } ] } ] }
```

La pantalla (`libro.js`) solo lo pinta. Una exportación futura (PDF o Excel) debe consumir esta misma estructura.

## Puntos de extensión

- **Almacenamiento:** todo el acceso a datos pasa por `web/js/api.js`. Cambiar de servidor o añadir una caché local no afecta a la interfaz.
- **Exportación:** nueva ruta de servidor o módulo de cliente que reciba el resultado de `resumenMes`.
- **Cola sin conexión:** guardar pendientes en IndexedDB y enviarlos al recuperar la red (aún no implementada).

## Decisiones tomadas

| Decisión | Motivo |
|---|---|
| PWA en lugar de app nativa | Android e iOS con una sola base de código, sin tiendas |
| Servidor propio con SQLite | Los datos no dependen del navegador del móvil y se pueden copiar |
| Python estándar, sin dependencias | Menos que mantener y que actualizar |
| Tailscale en lugar de exponer a internet | Sin puertos abiertos; HTTPS automático para la PWA |
| No editar directamente el Excel existente | Riesgo de perder formato o fórmulas; la exportación generará un archivo nuevo |
| Una jornada por registro, varias por día | Permite jornadas partidas |
