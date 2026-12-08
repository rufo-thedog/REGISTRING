#!/usr/bin/env bash
# Copia de seguridad de la base de datos y de la configuración, sin detener la aplicación.
set -euo pipefail
cd "$(dirname "$0")/.."
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
C=registro-jornada; D="backups/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$D"
$SUDO docker exec "$C" python -c "import sqlite3; s=sqlite3.connect('/data/jornadas.db'); d=sqlite3.connect('/data/copia-tmp.db'); s.backup(d); d.close()"
$SUDO docker cp "$C:/data/copia-tmp.db" "$D/jornadas.db"
$SUDO docker exec "$C" rm -f /data/copia-tmp.db
cp docker-compose.yml "$D/"; if [ -f .env ]; then cp .env "$D/"; chmod 600 "$D/.env"; fi
$SUDO chown -R "$(id -u):$(id -g)" "$D"
echo "Copia guardada en $D"
