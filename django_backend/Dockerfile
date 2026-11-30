# ============================================================
# django_backend/Dockerfile — KhadiCraft Django REST API
# ============================================================

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY . .

# collectstatic at build time — uses a dummy SECRET_KEY, no DB needed
RUN DATABASE_URL="" \
    SECRET_KEY="collectstatic-build-only-not-used-at-runtime" \
    python manage.py collectstatic --no-input

# Create media dir for local dev (production uses S3)
RUN mkdir -p /app/media

# At runtime Render injects $PORT, $DATABASE_URL, $SECRET_KEY etc.
# We run migrate + createcachetable before starting gunicorn.
CMD sh -c "\
  python manage.py migrate --no-input && \
  python manage.py createcachetable && \
  python manage.py loaddata apps/products/fixtures/initial_products.json --ignoreconflicts 2>/dev/null || true && \
  gunicorn khadicraft.wsgi:application \
    --bind 0.0.0.0:${PORT:-8000} \
    --workers 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -"
