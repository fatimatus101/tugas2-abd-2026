# Dockerfile untuk menjalankan dashboard secara LOKAL dan membuktikan reprodusibilitas.
# Deploy publik memakai Streamlit Community Cloud, yang TIDAK membaca file ini
# (lihat docs/tutorial_deploy.md). Jika menambah paket sistem lewat apt-get di sini,
# tambahkan juga ke packages.txt agar tersedia di Streamlit Community Cloud.
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/appuser

# Native libraries required by GeoPandas / Pyogrio.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgdal-dev \
    gdal-bin \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

# Render does not require a specific UID. Use a dedicated non-root user
# and make runtime data directories writable by that user.
RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid appuser --create-home --shell /usr/sbin/nologin appuser && \
    mkdir -p /app/data/raw /app/data/processed /app/data/interim /app/reports && \
    chown -R appuser:appuser /app /home/appuser

COPY --chown=appuser:appuser . .

USER appuser

# Render expects the service to listen on $PORT (default 10000).
EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:${PORT:-10000}/_stcore/health || exit 1

CMD ["sh", "-c", "streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-10000} --server.headless=true --browser.gatherUsageStats=false"]
