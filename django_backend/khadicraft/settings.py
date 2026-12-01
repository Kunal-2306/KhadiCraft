import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv
import dj_database_url

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-change-me-in-production')
DEBUG = os.getenv('DEBUG', 'False') == 'True'

_allowed = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
# Render.com injects RENDER_EXTERNAL_HOSTNAME automatically
_render_host = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if _render_host and _render_host not in _allowed:
    _allowed.append(_render_host)
ALLOWED_HOSTS = _allowed

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    # Local apps
    'apps.authentication',
    'apps.products',
    'apps.orders',
    'apps.custom_orders',
    'apps.appointments',
    'apps.profiles',
    'apps.payments',
    'apps.wholesale',
    'apps.notifications',
    'apps.inventory',
    'apps.banners',
    'apps.reviews',
    'apps.settings',
    'apps.chatbot',
    'apps.tailor',
    'apps.admin_panel',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # must be right after SecurityMiddleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'khadicraft.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'khadicraft.wsgi.application'

# ── Database ──────────────────────────────────────────────────
DATABASE_URL = os.getenv('DATABASE_URL', '').strip().strip('"').strip("'")
if DATABASE_URL:
    try:
        db_config = dj_database_url.parse(DATABASE_URL, conn_max_age=600, ssl_require=True)
        if not db_config.get('NAME'):
            raise ValueError("DATABASE_URL parsed but NAME is empty — URL may be malformed.")
        DATABASES = {'default': db_config}
    except Exception as _db_err:
        import warnings
        warnings.warn(
            f"DATABASE_URL is set but could not be parsed ({_db_err}). "
            "Falling back to SQLite. Set a valid DATABASE_URL in Render → Environment.",
            stacklevel=2,
        )
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'khadicraft_db.sqlite3',
            }
        }
else:
    db_engine = os.getenv('DB_ENGINE', '').strip() or 'django.db.backends.sqlite3'
    if db_engine == 'django.db.backends.sqlite3':
        db_name = os.getenv('DB_NAME', '').strip() or 'khadicraft_db'
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / f'{db_name}.sqlite3',
            }
        }
    else:
        DATABASES = {
            'default': {
                'ENGINE': db_engine,
                'NAME': os.getenv('DB_NAME', '').strip() or 'khadicraft_db',
                'USER': os.getenv('DB_USER', '').strip() or 'postgres',
                'PASSWORD': os.getenv('DB_PASSWORD', ''),
                'HOST': os.getenv('DB_HOST', '').strip() or 'localhost',
                'PORT': os.getenv('DB_PORT', '').strip() or '5432',
            }
        }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── Cache (used for OTP rate limiting and resend cooldown) ─────
# In production (DATABASE_URL set) use the database cache so it is shared
# across all Gunicorn workers. LocMemCache is per-process only and breaks
# OTP rate-limiting with multiple workers.
if os.getenv('DATABASE_URL', '').strip():
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'khadicraft_cache_table',
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'khadicraft-otp-cache',
        }
    }

# ── Custom User Model ──────────────────────────────────────────
AUTH_USER_MODEL = 'authentication.User'

# ── REST Framework ─────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 15,
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
}

# ── JWT ────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=7),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# ── CORS ───────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = os.getenv(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:3000,http://localhost:5173'
).split(',')
CORS_ALLOW_CREDENTIALS = True

# CSRF — trust the same origins as CORS (needed behind Render/Vercel proxies)
CSRF_TRUSTED_ORIGINS = [
    o for o in CORS_ALLOWED_ORIGINS
    if o.startswith('http')
]

# ── Internationalization ───────────────────────────────────────
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# ── Static & Media ─────────────────────────────────────────────
STATIC_URL = os.getenv('STATIC_URL', '/static/')
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedStaticFilesStorage'

# Use S3 for media in production (when AWS vars are set by Antideploy)
if os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_ENDPOINT_URL_S3'):
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    AWS_ACCESS_KEY_ID     = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = os.getenv('BUCKET_NAME') or os.getenv('S3_BUCKET') or os.getenv('AWS_S3_BUCKET')
    AWS_S3_ENDPOINT_URL   = os.getenv('AWS_ENDPOINT_URL_S3')
    AWS_S3_REGION_NAME    = os.getenv('AWS_REGION', 'ap-southeast-1')
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL       = None
    AWS_S3_ADDRESSING_STYLE = 'path'
    MEDIA_URL = f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/media/"
else:
    MEDIA_URL  = os.getenv('MEDIA_URL', '/media/')
    MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Email ──────────────────────────────────────────────────────
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'KhadiCraft <noreply@khadicraft.com>')

# ── Razorpay ───────────────────────────────────────────────────
RAZORPAY_KEY_ID = os.getenv('RAZORPAY_KEY_ID') or os.getenv('RAZORPAY_KEY', '')
RAZORPAY_KEY_SECRET = os.getenv('RAZORPAY_KEY_SECRET') or os.getenv('RAZORPAY_SECRET', '')
RAZORPAY_WEBHOOK_SECRET = os.getenv('RAZORPAY_WEBHOOK_SECRET', '')
RAZORPAY_QR_EXPIRY_MINUTES = int(os.getenv('RAZORPAY_QR_EXPIRY_MINUTES', '15'))
# Legacy aliases for backwards compatibility
RAZORPAY_KEY = RAZORPAY_KEY_ID
RAZORPAY_SECRET = RAZORPAY_KEY_SECRET

# ── Brevo (transactional email OTP) ───────────────────────────
# Get free API key from https://app.brevo.com/settings/keys/api
BREVO_API_KEY     = os.getenv('BREVO_API_KEY', '')
BREVO_SENDER_EMAIL = os.getenv('BREVO_SENDER_EMAIL', DEFAULT_FROM_EMAIL)
BREVO_SENDER_NAME  = os.getenv('BREVO_SENDER_NAME', 'KhadiCraft by Goldy')

# ── YouPI-PG (self-hosted UPI gateway) ────────────────────────
# Server-side only — never expose these in frontend env vars.
YOUPI_API_URL          = os.getenv('YOUPI_API_URL', 'http://localhost:6100')
YOUPI_CHECKOUT_URL     = os.getenv('YOUPI_CHECKOUT_URL', 'http://localhost:7000')
YOUPI_MERCHANT_ID      = os.getenv('YOUPI_MERCHANT_ID', '')
YOUPI_MERCHANT_API_KEY = os.getenv('YOUPI_MERCHANT_API_KEY', '')
YOUPI_WEBHOOK_SECRET   = os.getenv('YOUPI_WEBHOOK_SECRET', '')
# Frontend return URL base (e.g. https://khadicraft.com or http://localhost:3000)
CUSTOMER_RETURN_URL    = os.getenv('CUSTOMER_RETURN_URL', 'http://localhost:3000')

# ── Anthropic ─────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
