# REGISTRING

Registro de jornada laboral personal, pensado para usarse desde el móvil. Una herramienta que hace pocas cosas y las hace bien: fichar la entrada y la salida, y consultar las horas trabajadas por semanas y por meses.

**Versión actual: 1.0.1** · Interfaz en español · Sin dependencias externas

## Características

- **Fichar:** fecha, hora de entrada y hora de salida en una sola pantalla.
- **Libro de registro:** consulta mensual con semanas (S1, S2…), total semanal (T1, T2…) y **total mensual**, listo para comunicarlo a la empresa.
- **Validaciones:** no se guardan registros incompletos ni duplicados, no se permiten solapes y la salida debe diferir de la entrada. Las jornadas que acaban después de medianoche se admiten con confirmación.
- **Varias jornadas por día** (jornada partida).
- **PWA:** se instala en la pantalla de inicio de Android e iOS.
- **Datos propios:** SQLite en tu propio servidor; nada sale a servicios de terceros.
- **Acceso privado:** pensado para usarse a través de Tailscale, con token personal.

## Tecnología

| Parte | Elección |
|---|---|
| Frontend | HTML, CSS y JavaScript puro (módulos ES), sin framework ni build |
| Backend | Python 3.12, solo biblioteca estándar (`http.server`, `sqlite3`) |
| Datos | SQLite en un volumen Docker |
| Despliegue | Docker Compose + Tailscale (`tailscale serve`) |

## Estructura

```
registring/
├─ web/                    PWA
│  ├─ index.html
│  ├─ manifest.webmanifest
│  ├─ sw.js                service worker (interfaz sin conexión)
│  ├─ css/styles.css
│  ├─ icons/
│  └─ js/
│     ├─ main.js           navegación y fichaje
│     ├─ libro.js          pantalla del libro de registro
│     ├─ calculo.js        cálculo de horas, semanas y totales (sin DOM)
│     ├─ validation.js     reglas del cliente
│     └─ api.js            acceso al servidor (repositorio)
├─ server/app.py           API + servidor de archivos estáticos
├─ Dockerfile
├─ docker-compose.yml
├─ install.sh              instalación en un paso
├─ .env.example
└─ docs/                   despliegue, arquitectura y notas
```

## Instalación rápida

En un servidor Linux con acceso a internet:

```bash
tar xzf registro-jornada.tar.gz   # o clona el repositorio
cd registring
bash install.sh
```

El script instala Docker y Tailscale si faltan, crea el token, arranca la aplicación y la publica por HTTPS dentro de tu red Tailscale. La guía completa, con instalación en el móvil, actualización y copias de seguridad, está en [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md).

## Uso

1. **Fichar:** elige la fecha (por defecto, hoy), la entrada y la salida, y pulsa *Guardar jornada*.
2. **Libro de registro:** cambia de mes con las flechas. Cada semana muestra sus días, las horas de cada uno y su total. Al final aparece el **total mensual**.

### Reglas de cálculo

- Las semanas van de **lunes a domingo** y se recortan al mes: S1 empieza el día 1 aunque no sea lunes. Una semana que cruza de mes se reparte entre ambos meses, cada uno con sus propios días.
- Una jornada pertenece a la **fecha de entrada**. Si la salida es menor que la entrada, termina al día siguiente (se marca «+1 día»).
- El total mensual es la suma de los totales semanales.
- Los días sin registros no suman horas. Un registro incompleto se muestra como «Incompleto» y no se contabiliza.

## Configuración

Variables de entorno del servidor:

| Variable | Por defecto | Descripción |
|---|---|---|
| `TOKEN` | *(obligatoria)* | Token de acceso. En Docker se toma del archivo `.env` |
| `DB_PATH` | `data/jornadas.db` (`/data/jornadas.db` en Docker) | Ruta de la base de datos |
| `PORT` | `8000` | Puerto de escucha |
| `WEB_DIR` | `../web` | Carpeta de la interfaz |

## API

Todas las rutas exigen la cabecera `Authorization: Bearer <TOKEN>`.

| Método y ruta | Descripción | Respuestas |
|---|---|---|
| `POST /api/jornadas` | Guarda `{ "fecha": "AAAA-MM-DD", "entrada": "HH:MM", "salida": "HH:MM" }` | 201, 401, 409 (duplicado o solape), 413, 422 |
| `GET /api/jornadas` | Lista todos los registros, ordenados por fecha y entrada | 200, 401 |

## Desarrollo local

```bash
TOKEN=dev python3 server/app.py
# abre http://localhost:8000
```

Los datos se guardan en `data/jornadas.db`. El service worker funciona en `localhost` sin HTTPS.

## Seguridad

- El token vive en `.env` (ignorado por Git) y en el navegador del móvil tras el primer uso.
- El puerto solo escucha en `127.0.0.1`; el acceso externo se hace únicamente a través de Tailscale.
- No publiques el servidor directamente en internet sin una capa adicional de autenticación.

## Versiones y hoja de ruta

Consulta el [CHANGELOG](CHANGELOG.md). Previsto: **1.1.0** exportación mensual (PDF/Excel) y mejoras de gestión; **2.0.0** automatizaciones y funciones avanzadas. Notas, ideas y decisiones en [docs/NOTAS.md](docs/NOTAS.md).

## Licencia

[MIT](LICENSE)
