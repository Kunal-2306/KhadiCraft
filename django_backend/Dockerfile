# ============================================================
# django_backend/Dockerfile
# KhadiCraft Django REST API
# ============================================================

FROM python:3.11-slim

# Prevents Python from writing .pyc files and buffers stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies (for psycopg2-binary and Pillow)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY . .

# Create media directory (used for local dev; production uses S3)
RUN mkdir -p /app/media

# Collect static files at build time
# SECRET_KEY is set to a dummy value here only for collectstatic —
# the real SECRET_KEY from Render env vars is used at runtime.
RUN SECRET_KEY=collectstatic-only-dummy-key python manage.py collectstatic --no-input

# Entrypoint: run migrations + createcachetable then start gunicorn
# Uses $PORT injected by Render (defaults to 8000 for local Docker use)
CMD sh -c "python manage.py migrate --no-input && \
           python manage.py createcachetable --no-input && \
           gunicorn khadicraft.wsgi:application \
             --bind 0.0.0.0:${PORT:-8000} \
             --workers 2 \
             --timeout 120"
