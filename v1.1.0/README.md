# REGISTRING

Registro de jornada laboral personal, pensado para usarse desde el móvil. Una herramienta que hace pocas cosas y las hace bien: fichar la entrada y la salida, y consultar y corregir las horas trabajadas por semanas y por meses.

**Versión actual: 1.1.0** · Interfaz en español · Sin dependencias externas

## Características

- **Acceso con usuario y contraseña**, con sesión persistente en la PWA y cierre de sesión.
- **Fichar:** fecha, hora de entrada y hora de salida en una sola pantalla.
- **Libro de registro:** consulta mensual con semanas (S1, S2…), total semanal (T1, T2…) y **total mensual**.
- **Edición controlada:** selecciona una entrada, pulsa **UNLOCK**, modifica y pulsa **SAVE CHANGES** (o **CANCEL**). Cada edición conserva los valores anteriores en un registro de modificaciones; nada se borra.
- **Validaciones** en cliente y servidor: sin registros incompletos, duplicados ni solapes; jornadas nocturnas con confirmación; varias jornadas por día.
- **PWA** instalable en Android e iOS, con actualización automática de la interfaz.
- **Datos propios:** SQLite en tu servidor; nada sale a servicios de terceros.

## Tecnología

| Parte | Elección |
|---|---|
| Frontend | HTML, CSS y JavaScript puro (módulos ES), sin framework ni build |
| Backend | Python 3.12, solo biblioteca estándar (`http.server`, `sqlite3`, `hashlib.scrypt`) |
| Datos | SQLite en un volumen Docker |
| Despliegue | Docker Compose + Tailscale (`tailscale serve`) |

**Dependencias nuevas en 1.1.0: ninguna.** El hash de contraseñas usa `scrypt` de la biblioteca estándar.

## Estructura

```
registring/
├─ web/                    PWA
│  ├─ index.html, manifest.webmanifest, sw.js
│  ├─ css/styles.css
│  ├─ icons/               icono «R» (180, 192 y 512 px)
│  └─ js/
│     ├─ main.js           acceso, navegación, fichaje y cuenta
│     ├─ libro.js          libro de registro y edición
│     ├─ calculo.js        horas, semanas y totales (sin DOM)
│     ├─ validation.js     reglas del cliente
│     └─ api.js            comunicación con el servidor
├─ server/app.py           API, autenticación, migración y servidor estático
├─ scripts/backup.sh       copia de seguridad de la base de datos y la configuración
├─ Dockerfile, docker-compose.yml, install.sh, .env.example
└─ docs/                   despliegue, arquitectura y notas
```

## Instalación y actualización

- **Primera instalación:** `bash install.sh` (instala Docker y Tailscale si faltan, arranca la app, crea el administrador y la publica).
- **Actualizar desde la 1.0.x:** sigue [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md). Incluye copia de seguridad, migración de la base de datos y verificación. **Nunca ejecutes `docker compose down -v`: borraría los datos.**

## Uso

1. **Acceso:** usuario y contraseña. La sesión se mantiene hasta 30 días de uso; la pestaña **Cuenta** permite cambiar la contraseña y cerrar sesión.
2. **Fichar:** fecha (por defecto, hoy), entrada y salida, y *Guardar jornada*.
3. **Libro:** cambia de mes con las flechas. Pulsa una entrada para seleccionarla; **UNLOCK** habilita sus campos y **SAVE CHANGES** guarda. El servidor valida de nuevo: no basta con desbloquear la pantalla.

### Reglas de cálculo

- Semanas de **lunes a domingo**, recortadas al mes: S1 empieza el día 1 aunque no sea lunes; una semana que cruza de mes se reparte entre ambos.
- Una jornada pertenece a la **fecha de entrada**. Si la salida es menor que la entrada, termina al día siguiente («+1 día»).
- El total mensual es la suma de los totales semanales. Los días sin registros no suman; un registro incompleto se muestra como «Incompleto» y no se contabiliza.

## Configuración

| Variable | Por defecto | Descripción |
|---|---|---|
| `COOKIE_SECURE` | `1` | Cookie de sesión `Secure`. Pon `0` solo en desarrollo local sin HTTPS |
| `DB_PATH` | `data/jornadas.db` (`/data/jornadas.db` en Docker) | Base de datos |
| `PORT` | `8000` | Puerto de escucha |
| `WEB_DIR` | `../web` | Carpeta de la interfaz |

La variable `TOKEN` de la 1.0.x **ya no se usa**; puedes borrarla de tu `.env`.

## Administración (línea de órdenes)

```bash
docker compose exec jornada python app.py crear-admin      # crea el usuario inicial (solo si no existe ninguno)
docker compose exec jornada python app.py reset-password   # recupera el acceso (requiere acceso al servidor)
```

La contraseña se pide por terminal sin eco; no se guarda en archivos ni en variables de entorno.

## API

Autenticación por cookie de sesión `HttpOnly`. Las peticiones que modifican datos exigen `Content-Type: application/json` y la cabecera `X-CSRF-Token` (se obtiene al iniciar sesión).

| Método y ruta | Descripción | Respuestas |
|---|---|---|
| `POST /api/login` | `{usuario, password}`; crea la sesión | 200, 401, 422, 429 |
| `GET /api/sesion` | Usuario y token CSRF de la sesión actual | 200, 401 |
| `POST /api/logout` | Cierra la sesión | 200, 401 |
| `POST /api/password` | `{actual, nueva}` (mínimo 12 caracteres); cierra las demás sesiones | 200, 403, 422, 429 |
| `GET /api/jornadas` | Lista los registros | 200, 401 |
| `POST /api/jornadas` | `{fecha, entrada, salida}` | 201, 401, 403, 409, 422 |
| `PUT /api/jornadas/<id>` | Edita una jornada y registra el cambio | 200, 401, 403, 404, 409, 422 |

## Seguridad

- Contraseñas con **scrypt** y sal aleatoria; nunca en texto plano ni en `localStorage`.
- Sesiones con token aleatorio guardado solo como hash; cookie `__Host-` `HttpOnly`, `Secure` y `SameSite=Strict`.
- Protección CSRF (token por sesión + JSON obligatorio + `SameSite=Strict`).
- Límite de intentos: 5 fallos bloquean ese usuario 15 minutos.
- Cabeceras `Content-Security-Policy`, `X-Frame-Options`, `nosniff`, `no-store`; sin listado de directorios.
- Entradas validadas en el servidor; consultas SQL parametrizadas.
- El puerto solo escucha en `127.0.0.1`; el acceso externo es únicamente por Tailscale (HTTPS). Sin credenciales en el repositorio: `.env` y las bases de datos están en `.gitignore`.

## Hoja de ruta

Consulta el [CHANGELOG](CHANGELOG.md). **Previstas, aún no implementadas:**

- **Exportación de datos** a petición del administrador (CSV, JSON o PDF).
- **Estadísticas:** consulta de información agregada sobre las jornadas.
- 2.0.0: automatizaciones y funciones avanzadas.

Notas, ideas y decisiones en [docs/NOTAS.md](docs/NOTAS.md).

## Licencia

[MIT](LICENSE)
