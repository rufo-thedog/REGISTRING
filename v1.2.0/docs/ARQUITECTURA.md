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

Tablas añadidas en 1.1.0 (la tabla `jornadas` no cambia):

| Tabla | Contenido |
|---|---|
| `usuarios` | `id`, `nombre` (único, sin distinguir mayúsculas), `hash` (scrypt), `creado_en` |
| `sesiones` | hash SHA-256 del token de sesión, usuario, token CSRF, caducidad y última renovación |
| `modificaciones` | `jornada_id`, `cuando`, `usuario`, `antes` y `despues` (JSON) de cada edición |

## Autenticación y sesiones

- Contraseña: `hashlib.scrypt` (n=2¹⁴, r=8, p=1) con sal de 16 bytes; formato `scrypt$n$r$p$sal$hash`, verificación en tiempo constante. Si el usuario no existe se verifica contra un hash de relleno para no revelarlo por el tiempo de respuesta.
- Sesión: token aleatorio de 256 bits en cookie `__Host-sid` (`HttpOnly`, `Secure`, `SameSite=Strict`); en base de datos solo se guarda su SHA-256. Caduca a los 30 días y se renueva como mucho una vez al día. Al cambiar la contraseña se cierran las demás sesiones.
- CSRF: cada sesión tiene un token que el cliente envía en `X-CSRF-Token` en toda petición que modifica datos; además se exige `Content-Type: application/json`.
- Límite de intentos: contador en memoria por nombre de usuario (5 fallos, 15 minutos).
- Alta del administrador: solo por línea de órdenes dentro del contenedor, nunca por la web. Solo permite crear el primer usuario.

## Migración

`migrar()` se ejecuta al arrancar y en cada orden de línea. Si `PRAGMA user_version` es menor que 2, hace una copia con la API de copia de SQLite (si ya existían datos) y crea las tablas nuevas con `CREATE TABLE IF NOT EXISTS`. No altera ni borra `jornadas`. La versión 1.0.x ignora las tablas nuevas, por lo que volver atrás es posible.

## Edición

`PUT /api/jornadas/<id>` aplica las mismas validaciones que la creación (excluyendo la propia jornada al buscar duplicados y solapes), dentro de una transacción. Si algo cambia, guarda los valores anteriores en `modificaciones`. No hay borrado.

## Eliminación lógica (1.2.0)

`jornadas` gana `eliminada_en` y `eliminada_por`. `DELETE /api/jornadas/<id>` rellena ambos y añade una fila a `modificaciones` (`antes` con los valores y `despues` con `{"eliminada": true}`). Todas las consultas del servidor filtran `eliminada_en IS NULL` (listado, solapes y edición); como el cliente solo recibe jornadas activas, el cálculo de `calculo.js` no cambia. La unicidad `(fecha, entrada, salida)` es ahora un índice único parcial sobre las jornadas activas, así que se puede volver a registrar una jornada eliminada. No hay ruta de restauración.

## Objetivo semanal y balance (1.2.0)

Tabla `objetivos` (`minutos`, `vigente_desde`, `creado_en`, `creado_por`), con una fila inicial de 30 h desde `1970-01-01`. El objetivo de una semana es el último cambio con `vigente_desde` anterior o igual al lunes de esa semana (a igual fecha, el último registrado). Por eso un cambio no altera semanas anteriores. El servidor exige que `vigente_desde` sea lunes y no anterior a la semana actual, lo que evita el caso de un cambio a mitad de semana. El balance (`resumen.js`) es horas menos objetivo y solo se calcula en semanas completas dentro del mes y ya terminadas.

## Migración a esquema 3 (1.2.0)

Con `user_version` menor que 3, `migrar()` hace una copia previa (`pre-v1.2.0`) y ejecuta `MIGRACION_V3` en una transacción: crea `jornadas_nueva`, copia todos los registros con sus ids, sustituye la tabla, crea el índice parcial, crea `objetivos` y fija `user_version = 3`. Es necesaria la reconstrucción porque SQLite no permite quitar la restricción `UNIQUE` de una tabla existente.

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
- **Exportación y estadísticas (previstas, sin implementar):** nuevas rutas protegidas por sesión, a petición del administrador.
- **Exportación:** nueva ruta de servidor o módulo de cliente que reciba el resultado de `resumenMes`.
- **Cola sin conexión:** guardar pendientes en IndexedDB y enviarlos al recuperar la red (aún no implementada).

## Decisiones tomadas

| Decisión | Motivo |
|---|---|
| PWA en lugar de app nativa | Android e iOS con una sola base de código, sin tiendas |
| Servidor propio con SQLite | Los datos no dependen del navegador del móvil y se pueden copiar |
| Python estándar, sin dependencias | Menos que mantener y que actualizar |
| Sesión con cookie en lugar de token en `localStorage` | Un script no puede leer la cookie `HttpOnly`; el token en el navegador era un secreto permanente |
| scrypt de la biblioteca estándar | Algoritmo apropiado para contraseñas sin añadir dependencias (Argon2id exigiría instalar una) |
| Edición con historial, sin borrado | Cero pérdida accidental de información |
| Tailscale en lugar de exponer a internet | Sin puertos abiertos; HTTPS automático para la PWA |
| No editar directamente el Excel existente | Riesgo de perder formato o fórmulas; la exportación generará un archivo nuevo |
| Una jornada por registro, varias por día | Permite jornadas partidas |
