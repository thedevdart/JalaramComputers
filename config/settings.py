import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')


def _csv_env(name, default=''):
    return [x.strip() for x in os.environ.get(name, default).split(',') if x.strip()]


def _int_env(name, default):
    # Vercel (and some other hosts) keep a variable set with an empty string
    # rather than omitting it when its field is left blank in the dashboard,
    # so `os.environ.get(name, default)` alone would return '' instead of
    # falling back to `default`.
    value = os.environ.get(name, '').strip()
    return int(value) if value else default


def _host_from_url(url):
    if not url:
        return None
    from urllib.parse import urlparse
    return urlparse(url.strip()).hostname


def _expand_host_aliases(hosts):
    """If www.example.com is allowed, also allow example.com (and vice versa)."""
    expanded = list(hosts)
    for host in hosts:
        if host.startswith('.') or host in ('localhost', '127.0.0.1', 'testserver'):
            continue
        if host.startswith('www.'):
            apex = host[4:]
            if apex and apex not in expanded:
                expanded.append(apex)
        elif '.' in host:
            www = f'www.{host}'
            if www not in expanded:
                expanded.append(www)
    return expanded


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-dev-only-change-in-production')
DEBUG = os.environ.get('DEBUG', 'true').lower() in ('1', 'true', 'yes')

RAILWAY_PUBLIC_DOMAIN = os.environ.get('RAILWAY_PUBLIC_DOMAIN', '').strip()
VERCEL_URL = os.environ.get('VERCEL_URL', '').strip()
ON_VERCEL = bool(os.environ.get('VERCEL'))
ALLOWED_HOSTS = _csv_env('ALLOWED_HOSTS', 'localhost,127.0.0.1')
_site_host = _host_from_url(os.environ.get('SITE_URL', ''))
if _site_host:
    ALLOWED_HOSTS.append(_site_host)
if RAILWAY_PUBLIC_DOMAIN:
    ALLOWED_HOSTS.append(RAILWAY_PUBLIC_DOMAIN)
if os.environ.get('RAILWAY_ENVIRONMENT'):
    ALLOWED_HOSTS.append('.railway.app')
if VERCEL_URL:
    ALLOWED_HOSTS.append(VERCEL_URL)
if ON_VERCEL:
    ALLOWED_HOSTS.append('.vercel.app')
ALLOWED_HOSTS = list(dict.fromkeys(_expand_host_aliases(ALLOWED_HOSTS)))

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'shop',
]

# Cloudinary (used only for the Product video upload field). Registered only
# when the packages are installed so a missing dependency never crashes boot.
try:
    import cloudinary  # noqa: F401
    import cloudinary_storage  # noqa: F401
    INSTALLED_APPS += ['cloudinary_storage', 'cloudinary']
except Exception:
    pass

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'shop.middleware.PageViewMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# PostgreSQL via DATABASE_URL (Railway injects this; on Vercel, point it at
# your Supabase connection string — use the *pooled* (pgbouncer, port 6543)
# string, not the direct one, since each serverless invocation opens a fresh
# connection and Postgres has a low direct-connection limit).
DATABASE_URL = os.environ.get('DATABASE_URL', '')
_on_railway = bool(os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PUBLIC_DOMAIN'))
_using_pooler = 'pgbouncer=true' in DATABASE_URL or ':6543' in DATABASE_URL
if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            # Serverless invocations don't share a process long enough for
            # pooled connections to help, and pgbouncer manages pooling itself.
            conn_max_age=0 if (ON_VERCEL or _using_pooler) else 600,
            conn_health_checks=True,
        )
    }
    if _using_pooler:
        # Transaction-mode pgbouncer (Supabase's pooler) doesn't support
        # server-side cursors — without this, `.iterator()` and large
        # querysets raise errors.
        DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
        # `?pgbouncer=true` in the URL is a hint for other clients (e.g.
        # Prisma); psycopg2 doesn't accept it as a connect() kwarg and would
        # raise "invalid connection option" if it's left in OPTIONS.
        DATABASES['default'].get('OPTIONS', {}).pop('pgbouncer', None)
elif os.environ.get('USE_SQLITE', '').lower() in ('1', 'true', 'yes'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
elif _on_railway or ON_VERCEL:
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured(
        'DATABASE_URL is required. Add a PostgreSQL database (e.g. Supabase) and set DATABASE_URL.'
    )
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('POSTGRES_DB', 'jalaram'),
            'USER': os.environ.get('POSTGRES_USER', 'postgres'),
            'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'pass'),
            'HOST': os.environ.get('POSTGRES_HOST', 'localhost'),
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
            'OPTIONS': {
                'connect_timeout': 5,
            },
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-in'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/assets/'
STATICFILES_DIRS = [BASE_DIR / 'public' / 'assets']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Uploaded media (product videos). On Cloudinary, file URLs are absolute and
# served by Cloudinary; MEDIA_ROOT/_URL are only used by the local fallback.
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Cloudinary credentials. Set either CLOUDINARY_URL (one value, recommended) or
# the three CLOUDINARY_* vars. When none are set, uploads fall back to local disk.
CLOUDINARY_STORAGE = {
    'CLOUD_NAME': os.environ.get('CLOUDINARY_CLOUD_NAME', ''),
    'API_KEY': os.environ.get('CLOUDINARY_API_KEY', ''),
    'API_SECRET': os.environ.get('CLOUDINARY_API_SECRET', ''),
}

# WhiteNoise serves collected static files in production (DEBUG=False).
# Compressed (not manifest) storage so the hard-coded /assets/ URLs keep working.
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}
WHITENOISE_MAX_AGE = 31536000

# Serve public/data and other public root files
PUBLIC_DIR = BASE_DIR / 'public'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Site / email settings
SITE_URL = os.environ.get('SITE_URL') or (
    f'https://{RAILWAY_PUBLIC_DOMAIN}' if RAILWAY_PUBLIC_DOMAIN
    else f'https://{VERCEL_URL}' if VERCEL_URL
    else 'http://localhost:8000'
)

_csrf_origins = _csv_env('CSRF_TRUSTED_ORIGINS')
if RAILWAY_PUBLIC_DOMAIN:
    _csrf_origins.append(f'https://{RAILWAY_PUBLIC_DOMAIN}')
if VERCEL_URL:
    _csrf_origins.append(f'https://{VERCEL_URL}')
if ON_VERCEL:
    _csrf_origins.append('https://*.vercel.app')
for host in ALLOWED_HOSTS:
    if host.startswith('.') or host in ('localhost', '127.0.0.1', 'testserver'):
        continue
    _csrf_origins.append(f'https://{host}')
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(_csrf_origins))
SHOP_NAME = os.environ.get('SHOP_NAME', 'Jalaram Computers')
SHOP_PHONE = os.environ.get('SHOP_PHONE', '9892848643')
SHOP_EMAIL = os.environ.get('SHOP_EMAIL', 'support@jalaramcomputers.com')
ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'support@jalaramcomputers.com')

GOOGLE_OAUTH_CLIENT_ID = os.environ.get('GOOGLE_OAUTH_CLIENT_ID', '').strip()
GOOGLE_OAUTH_CLIENT_SECRET = os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET', '').strip()
# Optional override — must match Google Console “Authorized redirect URIs” exactly.
GOOGLE_OAUTH_REDIRECT_URI = os.environ.get('GOOGLE_OAUTH_REDIRECT_URI', '').strip()

# Service booking promo codes. Add new codes here — never in client-side JS.
# Format: {'CODE': discount_in_rupees}
SERVICE_PROMO_CODES: dict = {
    'FIXNOW': 500,
}

# SMTP_SECURE=false (default): STARTTLS on port 587 — correct for Gmail /
# Google Workspace app passwords. SMTP_SECURE=true: implicit SSL on port 465.
_smtp_secure = os.environ.get('SMTP_SECURE', 'false').lower() in ('1', 'true', 'yes')
EMAIL_HOST = os.environ.get('SMTP_HOST', '')
EMAIL_PORT = _int_env('SMTP_PORT', 465 if _smtp_secure else 587)
EMAIL_USE_SSL = _smtp_secure
EMAIL_USE_TLS = not _smtp_secure
EMAIL_HOST_USER = os.environ.get('SMTP_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('SMTP_PASS', '')
DEFAULT_FROM_EMAIL = os.environ.get('MAIL_FROM', EMAIL_HOST_USER or 'noreply@jalaramcomputers.com')
# Without this, an unreachable/misconfigured SMTP host hangs the connect() call
# indefinitely — order/booking requests would hang instead of failing fast.
EMAIL_TIMEOUT = _int_env('SMTP_TIMEOUT', 10)

# Brevo HTTPS email API — use this on Railway, which blocks outbound SMTP
# ports on some plans ("Network is unreachable"). Free at brevo.com: verify
# support@jalaramcomputers.com as a sender, create an API key, set it here.
# When the key is present it replaces SMTP entirely; MAIL_FROM must be the
# verified sender address.
# Tolerate a paste that accidentally included surrounding quotes or spaces.
BREVO_API_KEY = os.environ.get('BREVO_API_KEY', '').strip().strip('"').strip("'").strip()
if BREVO_API_KEY:
    EMAIL_BACKEND = 'shop.email_backend.BrevoApiBackend'

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False

LOGIN_URL = '/account'

# ── Production hardening (applied only when DEBUG is off) ──
if not DEBUG:
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'true').lower() in ('1', 'true', 'yes')
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True