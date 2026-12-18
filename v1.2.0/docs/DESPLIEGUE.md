# Despliegue

Infraestructura de referencia: servidor Proxmox *La Colmena*, máquina virtual `homelab01` (Debian), aplicación en Docker Compose (contenedor `registro-jornada`, publicado en `127.0.0.1:8000`), acceso por Tailscale Serve y base de datos SQLite en el volumen Docker `jornadas_data`.

> **Regla de oro:** nunca ejecutes `docker compose down -v` ni `docker volume rm`. Borran los datos.

## Primera instalación

Solo si aún no hay nada instalado:

```bash
git clone https://github.com/TU_USUARIO/registring.git registro-jornada
cd registro-jornada
bash install.sh
```

El script instala Docker y Tailscale si faltan, arranca la app, **te pide crear el usuario administrador** y publica la app por HTTPS. Si pide activar HTTPS en Tailscale, abre el enlace, actívalo y repite `bash install.sh`.

---

## Actualizar de 1.1.0 a 1.2.0

Hazlo en fases y no pases a la siguiente hasta que la anterior haya ido bien. **Nunca uses `docker compose down -v`.**

1. **Copia de seguridad** (desde la carpeta de la 1.1.0): `bash scripts/backup.sh`. Anota cuántos registros hay:
   ```bash
   docker exec registro-jornada python -c "import sqlite3; print('registros:', sqlite3.connect('/data/jornadas.db').execute('select count(*) from jornadas').fetchone()[0])"
   ```
2. **Coloca la versión nueva:** copia la carpeta `v1.2.0/` junto a la anterior y pasa tu configuración: `cp .env v1.2.0/` y `cd v1.2.0`.
3. **Comprueba el volumen** antes de reconstruir: `docker inspect registro-jornada --format '{{range .Mounts}}{{.Name}}{{end}}'` debe responder `registro-jornada_jornadas_data`. Si no, detente.
4. **Migración y reconstrucción:** `docker compose up -d --build`. La migración es automática: copia previa en `/data/backup/jornadas-pre-v1.2.0-FECHA.db`, reconstrucción de `jornadas` conservando todos los registros y creación de `objetivos`. Verás «Copia previa a la migración» en `docker compose logs --tail 20 jornada`.
5. **Verifica:** el recuento de registros debe coincidir con el anotado. En el móvil, abre el Libro: debe verse el resumen con tus datos. Ficha una jornada de prueba, elimínala con UNLOCK → DELETE y comprueba que desaparece.
6. **Volver atrás:** la 1.1.0 mostraría de nuevo las jornadas eliminadas, así que hay que restaurar la copia: `docker compose stop`, `docker cp backups/FECHA/jornadas.db registro-jornada:/data/jornadas.db`, `docker compose start`, `docker exec -u root registro-jornada chown app /data/jornadas.db`, y desde la carpeta de la 1.1.0 `docker compose up -d --build`. Se pierde lo registrado desde la copia.

---

## Actualizar de 1.0.x a 1.1.0

Cinco fases distintas. No pases a la siguiente hasta que la anterior haya ido bien.

### A. Subir los cambios a GitHub (en tu equipo)

Desde la carpeta de tu repositorio local:

```bash
tar xzf registro-jornada.tar.gz --strip-components=1   # copia los archivos nuevos sobre el repositorio
git status                                             # revisa: no debe aparecer .env ni ninguna base de datos
git diff --stat
git add -A
git commit -m "REGISTRING v1.1.0: usuario y contraseña, edición controlada, icono R"
git tag -a v1.1.0 -m "REGISTRING v1.1.0"
git push origin main --follow-tags
```

### B. Preparar el servidor y descargar los cambios

1. Entra: `ssh USUARIO@homelab01` (o la IP del servidor) y `cd` a la carpeta del proyecto.
2. **Comprueba el volumen de datos** (el que contiene tus registros):
   ```bash
   docker inspect registro-jornada --format '{{range .Mounts}}{{.Name}}{{end}}'
   ```
   Debe responder `registro-jornada_jornadas_data`. **Si responde otra cosa, detente** y revisa antes de seguir: usar otro nombre de proyecto crearía un volumen vacío.
3. **Copia de seguridad** (funciona también con la 1.0.x):
   ```bash
   mkdir -p backups/pre-1.1.0
   docker exec registro-jornada python -c "import sqlite3; s=sqlite3.connect('/data/jornadas.db'); d=sqlite3.connect('/data/copia-tmp.db'); s.backup(d); d.close()"
   docker cp registro-jornada:/data/copia-tmp.db backups/pre-1.1.0/jornadas.db
   docker exec registro-jornada rm -f /data/copia-tmp.db
   cp docker-compose.yml .env backups/pre-1.1.0/
   docker exec registro-jornada python -c "import sqlite3; print('registros:', sqlite3.connect('/data/jornadas.db').execute('select count(*) from jornadas').fetchone()[0])"
   ```
   **Anota el número de registros.** Copia también la carpeta `backups/` fuera del servidor.
4. **Descarga la versión nueva.** Si la carpeta es un clon de Git: `git pull`. Si se creó descomprimiendo un archivo, conserva la antigua y clona la nueva **con el mismo nombre de carpeta**:
   ```bash
   cd ..
   mv registro-jornada registro-jornada-v1.0.1
   git clone https://github.com/TU_USUARIO/registring.git registro-jornada
   cp registro-jornada-v1.0.1/.env registro-jornada/ 2>/dev/null || cp registro-jornada/.env.example registro-jornada/.env
   cp -r registro-jornada-v1.0.1/backups registro-jornada/ 2>/dev/null || true
   cd registro-jornada
   ```

### C. Migración de la base de datos

**Es automática** al arrancar el contenedor, y segura:

- Si la base ya tenía datos, antes de tocar nada crea una copia en `/data/backup/jornadas-pre-v1.1.0-FECHA.db` (dentro del volumen).
- Solo **añade** las tablas `usuarios`, `sesiones` y `modificaciones`; la tabla `jornadas` no se modifica.
- Es idempotente: arrancar de nuevo no repite nada. La versión del esquema queda en `PRAGMA user_version = 2`.

### D. Reconstruir y reiniciar el contenedor (sin perder datos)

```bash
docker compose up -d --build
```

Esto reconstruye la imagen y recrea el contenedor; el volumen se conserva. Si es la primera vez, el registro mostrará un aviso porque aún no hay usuarios.

**Crea el administrador** (pide usuario y contraseña de mínimo 12 caracteres, sin eco):

```bash
docker compose exec jornada python app.py crear-admin
```

Tailscale Serve no necesita cambios; comprueba con `tailscale serve status`.

### E. Comprobar que funciona

```bash
docker compose ps                                   # estado: running
docker compose logs --tail 20 jornada               # debe aparecer «Copia previa a la migración…»
docker exec registro-jornada python -c "import sqlite3; print('registros:', sqlite3.connect('/data/jornadas.db').execute('select count(*) from jornadas').fetchone()[0])"
```

El número de registros **debe coincidir** con el anotado en B.3. Después, desde el móvil con Tailscale activo:

1. Abre la app: debe pedir usuario y contraseña. Entra.
2. En **Libro** comprueba que están tus registros y el total mensual.
3. Ficha una jornada de prueba y edítala con UNLOCK → SAVE CHANGES.
4. Cierra la app del todo y ábrela: debe seguir con la sesión iniciada y mostrar la versión v1.1.0.

No des el despliegue por completado hasta que estos cuatro puntos y el recuento coincidan.

### Si algo sale mal

- **No arranca o falla la migración:** `docker compose logs jornada` y envíame el mensaje. Los datos siguen en el volumen y en `backups/pre-1.1.0/`.
- **Volver a la versión anterior:** `git log --oneline`, `git checkout <commit-anterior>` y `docker compose up -d --build`. La 1.0.x ignora las tablas nuevas y necesita `TOKEN` en `.env`.
- **Restaurar la copia** (solo si los datos están dañados):
  ```bash
  docker compose stop
  docker cp backups/pre-1.1.0/jornadas.db registro-jornada:/data/jornadas.db
  docker compose start
  docker exec -u root registro-jornada chown app /data/jornadas.db
  docker compose restart
  ```

## Copias de seguridad habituales

```bash
bash scripts/backup.sh
```

Guarda la base de datos y los archivos de configuración en `backups/FECHA/`. Se puede programar con `cron`. Copia esa carpeta fuera del servidor.

## Instalar en el móvil

Con Tailscale activo, abre la dirección HTTPS, añade la app a la pantalla de inicio (iOS: Compartir → Añadir a pantalla de inicio; Android: menú → Instalar aplicación) e inicia sesión. Si ya la tenías instalada, no hace falta reinstalarla: se actualiza sola y se recarga al abrirla.

## Problemas habituales

| Síntoma | Causa probable | Solución |
|---|---|---|
| «No hay conexión con el servidor» | Tailscale apagado en el móvil o contenedor parado | Activa Tailscale; `docker compose ps` |
| «Usuario o contraseña incorrectos» | Datos erróneos | Revisa mayúsculas; tras 5 fallos hay que esperar 15 min |
| No recuerdo la contraseña | — | `docker compose exec jornada python app.py reset-password` |
| La app muestra la versión antigua | Caché del móvil | Cierra la app del todo y ábrela; se recarga sola al detectar la nueva |
| No se puede iniciar sesión | Se accede por `http` o por IP | Usa la dirección `https://…ts.net`: la cookie es `Secure` |
| `tailscale serve` pide activar HTTPS | HTTPS no habilitado en Tailscale | Abre el enlace que muestra y actívalo |
