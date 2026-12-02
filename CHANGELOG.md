# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y versionado semántico.

## [Sin publicar]

Previsto para 1.1.0: exportación mensual a PDF o Excel y mejoras de gestión.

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
