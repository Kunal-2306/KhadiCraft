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

# Collect static files at build time
RUN python manage.py collectstatic --no-input

# Create media directory
RUN mkdir -p /app/media

# Run migrations then start Gunicorn
# (migrations also run at deploy via Procfile/render.yaml)
EXPOSE 8000

CMD ["gunicorn", "khadicraft.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "2", \
     "--timeout", "120"]
