# APEX backend — development image.
# Build context: repository root (see docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install dev/test dependencies by default so tests can run in the container.
ARG INSTALL_DEV=true

WORKDIR /app

COPY backend/requirements.txt backend/requirements-dev.txt ./
RUN if [ "$INSTALL_DEV" = "true" ]; then \
        pip install -r requirements-dev.txt; \
    else \
        pip install -r requirements.txt; \
    fi

# Unprivileged runtime user.
RUN groupadd --system apex && useradd --system --gid apex --home-dir /app apex

COPY docker/backend/entrypoint.sh /usr/local/bin/apex-entrypoint
RUN chmod 0755 /usr/local/bin/apex-entrypoint
COPY --chown=apex:apex backend/ ./

USER apex
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)" || exit 1

ENTRYPOINT ["apex-entrypoint"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
