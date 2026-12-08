#!/usr/bin/env bash
# Primera instalación en un solo paso. Para actualizar una instalación existente sigue docs/DESPLIEGUE.md.
set -euo pipefail
cd "$(dirname "$0")"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"

if ! command -v docker >/dev/null; then echo ">> Instalando Docker..."; curl -fsSL https://get.docker.com | $SUDO sh; fi
if ! command -v tailscale >/dev/null; then echo ">> Instalando Tailscale..."; curl -fsSL https://tailscale.com/install.sh | $SUDO sh; fi
if ! $SUDO tailscale status >/dev/null 2>&1; then echo ">> Abre el enlace que aparece para iniciar sesión en Tailscale:"; $SUDO tailscale up; fi

[ -f .env ] || cp .env.example .env
if $SUDO docker ps -a --format '{{.Names}}' | grep -qx registro-jornada; then
  echo ">> Copia de seguridad previa..."; bash scripts/backup.sh
fi

echo ">> Construyendo y arrancando la app..."
$SUDO docker compose up -d --build

if ! $SUDO docker compose exec -T jornada python app.py hay-usuarios; then
  echo ">> Crea ahora el usuario administrador (la contraseña no se muestra ni se guarda en ningún archivo):"
  $SUDO docker compose exec jornada python app.py crear-admin
fi

echo ">> Publicando por HTTPS dentro de tu red Tailscale..."
$SUDO tailscale serve --bg 8000 || { echo "!! Activa HTTPS en Tailscale con el enlace de arriba y vuelve a ejecutar: bash install.sh"; exit 1; }

echo; echo "==================== LISTO ===================="
$SUDO tailscale serve status || true
echo "Entra con el usuario y la contraseña que acabas de crear."
echo "==============================================="
