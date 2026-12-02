#!/usr/bin/env bash
# Instalación en un solo paso. Se puede ejecutar de nuevo sin problema.
set -euo pipefail
cd "$(dirname "$0")"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"

if ! command -v docker >/dev/null; then
  echo ">> Instalando Docker..."; curl -fsSL https://get.docker.com | $SUDO sh
fi
if ! command -v tailscale >/dev/null; then
  echo ">> Instalando Tailscale..."; curl -fsSL https://tailscale.com/install.sh | $SUDO sh
fi
if ! $SUDO tailscale status >/dev/null 2>&1; then
  echo ">> Abre el enlace que aparece para iniciar sesión en Tailscale:"
  $SUDO tailscale up
fi

[ -f .env ] || echo "TOKEN=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')" > .env

echo ">> Construyendo y arrancando la app..."
$SUDO docker compose up -d --build

echo ">> Publicando por HTTPS dentro de tu red Tailscale..."
$SUDO tailscale serve --bg 8000 || { echo "!! Activa HTTPS en Tailscale con el enlace de arriba y vuelve a ejecutar: bash install.sh"; exit 1; }

echo
echo "==================== LISTO ===================="
$SUDO tailscale serve status || true
echo "Token de acceso (se pide una vez en el móvil):"
grep '^TOKEN=' .env | cut -d= -f2
echo "==============================================="
