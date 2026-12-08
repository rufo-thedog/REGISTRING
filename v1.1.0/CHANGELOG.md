# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y versionado semántico.

## [Sin publicar]

Previstas, aún sin implementar: **exportación de datos** a petición del administrador (CSV, JSON o PDF) y **generador de estadísticas** sobre las jornadas.

## [1.1.0]

### Añadido
- **Autenticación con usuario y contraseña** en lugar del token: pantalla de acceso, sesión persistente (cookie `HttpOnly`, `Secure`, `SameSite=Strict`), cierre de sesión y cambio de contraseña.
- Contraseñas con **scrypt**; límite de intentos (5 fallos, bloqueo de 15 minutos); protección CSRF; cabeceras de seguridad y CSP.
- Creación del administrador inicial por línea de órdenes (`crear-admin`) y recuperación de acceso (`reset-password`); sin contraseñas por defecto ni registro público.
- **Edición controlada** de entradas en el libro (UNLOCK, SAVE CHANGES, CANCEL) mediante `PUT /api/jornadas/<id>`, con validación en el servidor.
- **Registro de modificaciones** (`modificaciones`): valores anteriores y nuevos, usuario y fecha de cada edición. Nada se borra.
- Migración automática y no destructiva de SQLite, con copia previa si ya había datos; `scripts/backup.sh`.
- Documentación de la exportación y las estadísticas previstas.

### Cambiado
- Nueva identidad visual: carbón y negro con amarillo de advertencia, franja de peligro y paneles con esquina biselada.
- Nuevo icono: una **R** angular en amarillo sobre fondo oscuro (180, 192 y 512 px), apta como icono maskable.
- Service worker: versión propia, borrado de cachés antiguas, no cachea errores y la página se recarga sola al activarse una versión nueva.
- `docker-compose.yml` fija `name: registro-jornada` para que el volumen de datos no dependa del nombre de la carpeta.
- Navegación con tres pestañas: Fichar, Libro, Cuenta.

### Eliminado
- El acceso por `TOKEN` y la variable `TOKEN`. Se puede borrar de `.env`.

### Seguridad
- El puerto sigue publicado solo en `127.0.0.1`; el acceso externo es por Tailscale (HTTPS).

### Sin cambios
- La tabla `jornadas` y los registros existentes.

## [1.0.1]

### Añadido
- **Libro de registro:** consulta por meses, con semanas S1, S2…, total semanal (T1, T2…) y total mensual.
- Navegación entre meses, limitada al mes actual como máximo.
- Módulo de cálculo independiente de la interfaz (`calculo.js`), preparado para la exportación futura.

### Cambiado
- La aplicación pasa a llamarse **REGISTRING**.
- Interfaz renovada: estética industrial en negro y ámbar, bordes casi cuadrados y tipografía técnica.
- Corrección de centrado, márgenes y proporciones en móvil; botones y campos de tamaño equilibrado.
- La caché del service worker pasa a `registring-v1.0.1`.

### Sin cambios
- El servidor, el esquema de la base de datos y los registros existentes no se han modificado.

## [1.0.0]

### Añadido
- Fichaje de fecha, entrada y salida desde una sola pantalla.
- Validaciones: registros completos, sin duplicados, sin solapes y salida distinta de la entrada; jornadas que cruzan la medianoche con confirmación.
- PWA instalable con service worker.
- API mínima en Python (solo biblioteca estándar) con SQLite y autenticación por token.
- Despliegue con Docker Compose, acceso por Tailscale y script de instalación `install.sh`.
