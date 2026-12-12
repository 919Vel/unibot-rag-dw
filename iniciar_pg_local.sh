#!/usr/bin/env bash
# Script auxiliar opcional para iniciar un PostgreSQL 18 local en modo usuario (sin sudo).
# Útil para pruebas locales si aún no conectas Supabase o Neon.
# Uso:
#   ./iniciar_pg_local.sh start
#   ./iniciar_pg_local.sh stop
#   ./iniciar_pg_local.sh status

set -euo pipefail

PG_BIN="/usr/lib/postgresql/18/bin"
PG_DATA="$(pwd)/.pgdata"
PG_PORT="${PG_PORT:-5433}"
DB_NAME="${PG_DB:-unibot_dw}"

if [ ! -x "$PG_BIN/pg_ctl" ]; then
    echo "No se encontró PostgreSQL 18 en $PG_BIN."
    exit 1
fi

accion="${1:-status}"

case "$accion" in
    start)
        if [ ! -d "$PG_DATA" ]; then
            "$PG_BIN/initdb" -D "$PG_DATA" --auth=trust --encoding=UTF8 --locale=C.UTF-8 >/dev/null
            echo "listen_addresses = 'localhost'" >> "$PG_DATA/postgresql.conf"
            echo "port = $PG_PORT" >> "$PG_DATA/postgresql.conf"
            echo "unix_socket_directories = '/tmp'" >> "$PG_DATA/postgresql.conf"
        fi
        if ! "$PG_BIN/pg_ctl" -D "$PG_DATA" status >/dev/null 2>&1; then
            "$PG_BIN/pg_ctl" -D "$PG_DATA" -l "$PG_DATA/postgres.log" start >/dev/null
        fi
        if ! "$PG_BIN/psql" -h localhost -p "$PG_PORT" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1; then
            "$PG_BIN/createdb" -h localhost -p "$PG_PORT" "$DB_NAME"
        fi
        echo "PostgreSQL 18 local activo en localhost:$PG_PORT (base: $DB_NAME)"
        echo "DATABASE_URL_ADMIN=postgresql://$USER@localhost:$PG_PORT/$DB_NAME"
        echo "DATABASE_URL=postgresql://unibot_lector:unibot_ro_2027@localhost:$PG_PORT/$DB_NAME"
        ;;
    stop)
        if [ -d "$PG_DATA" ]; then
            "$PG_BIN/pg_ctl" -D "$PG_DATA" stop >/dev/null 2>&1 || true
            echo "PostgreSQL local detenido."
        fi
        ;;
    status)
        if [ -d "$PG_DATA" ]; then
            "$PG_BIN/pg_ctl" -D "$PG_DATA" status || true
        else
            echo "No hay instancia local inicializada en $PG_DATA."
        fi
        ;;
    *)
        echo "Uso: $0 {start|stop|status}"
        exit 1
        ;;
esac
