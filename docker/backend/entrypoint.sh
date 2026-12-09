#!/bin/sh
# APEX backend entrypoint.
# Applies database migrations when RUN_MIGRATIONS=true (development default),
# then executes the container command.
set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "[entrypoint] Applying database migrations (alembic upgrade head)..."
    alembic upgrade head
fi

exec "$@"
