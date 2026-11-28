# ---------- Imagen de producción de la app web ----------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    DATA_DIR=/app/data

WORKDIR /app

# Dependencias primero (aprovecha la caché de capas de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml wsgi.py ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

COPY data ./data
# Si la imagen se construye sin datos procesados, los genera desde el snapshot
RUN [ -f data/productos.csv ] || python -m alkosto_scraper.pipeline --offline

ARG GIT_SHA=local
ENV GIT_SHA=${GIT_SHA}

RUN useradd --create-home app && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/health')"

CMD gunicorn wsgi:app --bind 0.0.0.0:${PORT} --workers 2 --access-logfile -
