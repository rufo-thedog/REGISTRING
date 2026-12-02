# Despliegue

## Requisitos

- Un servidor Linux (físico o máquina virtual) con acceso a internet y usuario con `sudo`.
- Una cuenta de Tailscale.
- El móvil con la app de Tailscale instalada y la misma cuenta.

`install.sh` instala Docker y Tailscale si no están.

## Primera instalación

1. **Copia el proyecto al servidor** desde tu equipo:
   ```bash
   scp registro-jornada.tar.gz USUARIO@IP_SERVIDOR:~
   ```
2. **Entra y descomprime:**
   ```bash
   ssh USUARIO@IP_SERVIDOR
   tar xzf registro-jornada.tar.gz
   cd registro-jornada
   ```
3. **Ejecuta la instalación:**
   ```bash
   bash install.sh
   ```
   - Si pide iniciar sesión en Tailscale, abre el enlace en un navegador.
   - Si pide activar HTTPS, abre el enlace, actívalo y vuelve a ejecutar `bash install.sh`. Es seguro repetirlo.
4. Al final verás la dirección `https://…ts.net` y el **token**. Guárdalos.

### Instalación manual (sin el script)

```bash
cp .env.example .env            # edita TOKEN con un valor largo y aleatorio
docker compose up -d --build
sudo tailscale serve --bg 8000
```

## Instalar en el móvil

1. Con Tailscale activo, abre la dirección HTTPS en el navegador.
2. Añádela a la pantalla de inicio (Compartir → Añadir a pantalla de inicio en iOS; menú → Instalar aplicación en Android).
3. Al guardar la primera jornada, introduce el token.

## Actualizar

Descomprime la versión nueva sobre la misma carpeta (se conserva `.env`) y ejecuta de nuevo:

```bash
tar xzf registro-jornada.tar.gz
cd registro-jornada
bash install.sh
```

Los datos viven en el volumen `jornadas_data` y no se tocan al reconstruir. Después, cierra la app en el móvil y ábrela de nuevo para cargar la versión nueva.

## Copia de seguridad

```bash
docker exec registro-jornada python -c "import sqlite3; s=sqlite3.connect('/data/jornadas.db'); d=sqlite3.connect('/data/copia.db'); s.backup(d)"
docker cp registro-jornada:/data/copia.db ./copia-$(date +%F).db
docker exec registro-jornada rm /data/copia.db
```

Guarda la copia fuera del servidor. Puedes automatizarla con `cron`.

## Restaurar una copia

```bash
docker compose stop
docker cp ./copia-AAAA-MM-DD.db registro-jornada:/data/jornadas.db
docker compose start
docker exec -u root registro-jornada chown app /data/jornadas.db
docker compose restart
```

## Problemas habituales

| Síntoma | Causa probable | Solución |
|---|---|---|
| «No hay conexión con el servidor» | Tailscale apagado en el móvil o servidor caído | Activa Tailscale; en el servidor, `docker compose ps` |
| «El token no es correcto» | Token distinto al de `.env` | Mira `.env` en el servidor y borra los datos del sitio en el móvil para volver a introducirlo |
| La app no se actualiza | Versión anterior en caché | Cierra la app del todo y ábrela de nuevo |
| `tailscale serve` pide activar HTTPS | HTTPS no habilitado en tu red Tailscale | Abre el enlace que muestra y actívalo |
| No se puede instalar la PWA | Se accede sin HTTPS | Usa la dirección `https://…ts.net`, no la IP |
