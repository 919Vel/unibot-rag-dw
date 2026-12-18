#!/usr/bin/env bash
# Arranca PostgreSQL local (.pgdata) si está detenido y lanza el bot de Telegram.
# Uso:
#   ./iniciar_local.sh                  # perfil definido en .env (por defecto: local)
#   ./iniciar_local.sh --perfil gemini  # fuerza Gemini API
#   ./iniciar_local.sh --perfil local   # fuerza Ollama local
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

exec "$DIR/.venv/bin/python" "$DIR/bot_telegram.py" "$@"
