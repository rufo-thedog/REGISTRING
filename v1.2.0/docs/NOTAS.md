# Notas

Espacio libre en texto plano para anotar lo que haga falta: ideas, dudas, problemas, decisiones y recordatorios. Edita este archivo directamente; no hay formato obligatorio. Añade la fecha al principio de cada entrada para poder seguir la historia.

## Notas generales

- (escribe aquí)

## Ideas

- **Exportación de datos** a petición del administrador (CSV, JSON o PDF). Prevista, no implementada.
- **Generador de estadísticas** con información agregada de las jornadas. Previsto, no implementado.
- Comparación entre horas trabajadas y horas previstas; horas extraordinarias.

## Pendiente

- Pantalla para consultar el historial de modificaciones (hoy solo se guarda en la base de datos).
- Cola de registros sin conexión (guardar en el móvil y enviar al volver la red).
- (escribe aquí)

## Problemas conocidos

- Sin conexión a Tailscale no se puede guardar ni consultar el libro.
- El bloqueo por intentos fallidos vive en memoria: se reinicia al reiniciar el contenedor, y cualquiera con acceso a la red Tailscale puede bloquear el acceso 15 minutos.
- Aplicación de un solo usuario: todos los registros pertenecen a la misma cuenta.
- Recuperar una contraseña olvidada exige acceso al servidor (`reset-password`).
- Si se edita una jornada cambiándola de mes, deja de verse en el mes actual del libro.
- 1.2.0: el balance semanal solo se muestra en semanas completas del mes y ya terminadas; las semanas partidas entre dos meses y la semana en curso muestran «—». Regla pendiente de decidir para una versión futura.
- 1.2.0: el objetivo semanal solo puede cambiar con fecha de lunes y no retroactiva; no hay forma de corregir semanas pasadas.
- 1.2.0: las jornadas eliminadas siguen en la base de datos y no se pueden restaurar desde la aplicación ni consultar en pantalla.
- 1.2.0: volver a la 1.1.0 exige restaurar la copia previa, porque la 1.1.0 mostraría las jornadas eliminadas.
- (escribe aquí)

## Registro de decisiones

- Servidor propio con SQLite, acceso solo por Tailscale y token personal (hasta la 1.0.x).
- Semanas de lunes a domingo recortadas al mes; la jornada cuenta en su fecha de entrada.
- 1.1.0: sesión con cookie y contraseña con scrypt (sin dependencias); alta del administrador solo por terminal; edición con historial y sin borrado.
- Icono: una R angular, no el símbolo biohazard.
- 1.2.0: eliminación lógica con columnas en `jornadas` (y no una tabla aparte); una jornada cuenta en el mes de su fecha de inicio; semanas de lunes a domingo como hasta ahora; sin roles (un único usuario).

## Diario

AAAA-MM-DD: (escribe aquí)
