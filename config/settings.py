import os
from pathlib import Path
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-99square-properties-secret-key-production-ready')

DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = ['*']
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]
if RENDER_EXTERNAL_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(f'https://{RENDER_EXTERNAL_HOSTNAME}')

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    # Custom 99SquareProperties Apps
    'properties.apps.PropertiesConfig',
    'enquiries.apps.EnquiriesConfig',
    'subscribers.apps.SubscribersConfig',
    'chatbot.apps.ChatbotConfig',
    'blog.apps.BlogConfig',
    'dashboard.apps.DashboardConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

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
                'properties.context_processors.global_site_settings',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database: Supabase PostgreSQL via DATABASE_URL or local SQLite fallback
DATABASE_URL = os.getenv('DATABASE_URL')
if DATABASE_URL:
    raw_url = DATABASE_URL.strip().strip("'\"")
    # Clean leading "DATABASE_URL=" if accidentally pasted
    if raw_url.startswith('DATABASE_URL='):
        raw_url = raw_url[len('DATABASE_URL='):].strip().strip("'\"")
    # Strip any extra text after space (e.g. arrows or notes)
    if ' ' in raw_url:
        raw_url = raw_url.split()[0]
    # Remove literal brackets around password if left e.g. :[password]@
    if ':[' in raw_url and ']@' in raw_url:
        raw_url = raw_url.replace(':[', ':').replace(']@', '@')
    
    is_supabase_pooler = ':6543' in raw_url or 'pooler.supabase.com' in raw_url

    try:
        db_config = dj_database_url.parse(
            raw_url,
            conn_max_age=0 if is_supabase_pooler else 600,
            conn_health_checks=True,
            ssl_require=True if ('supabase' in raw_url or 'postgres' in raw_url) else False,
        )
        if 'supabase' in raw_url or is_supabase_pooler:
            db_config.setdefault('OPTIONS', {})['sslmode'] = 'require'
            db_config.setdefault('OPTIONS', {})['connect_timeout'] = 10
            db_config['DISABLE_SERVER_SIDE_CURSORS'] = True

        # Pre-flight host reachability check to avoid unhandled runtime 500 crashes
        db_host = db_config.get('HOST')
        db_port = int(db_config.get('PORT') or 5432)
        can_connect = True

        if db_host and db_host not in ('localhost', '127.0.0.1'):
            import socket
            try:
                addr_info = socket.getaddrinfo(db_host, db_port, socket.AF_INET, socket.SOCK_STREAM)
                test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                test_sock.settimeout(2.5)
                test_sock.connect(addr_info[0][4])
                test_sock.close()
            except Exception as net_err:
                print(f"[DATABASE NOTICE] Cannot connect to PostgreSQL at {db_host}:{db_port} ({net_err}). Falling back safely to local database.")
                can_connect = False

        if can_connect:
            DATABASES = {'default': db_config}
        else:
            DATABASES = {
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': BASE_DIR / 'db.sqlite3',
                }
            }
    except Exception as exc:
        print(f"Warning: could not parse DATABASE_URL ({exc}), falling back to SQLite")
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3',
            }
        }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 6},
    },
]

# Authentication Backends: Enable login with either Username or Email
AUTHENTICATION_BACKENDS = [
    'services.auth_backends.EmailOrUsernameModelBackend',
    'django.contrib.auth.backends.ModelBackend',
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
WHITENOISE_USE_FINDERS = True

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Email Automation Settings
# In dev/demo mode, console backend logs emails cleanly.
# Production Resend/SendGrid/SMTP credentials can be loaded via env.
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.resend.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', 'resend')
EMAIL_HOST_PASSWORD = os.getenv('RESEND_API_KEY', '')
DEFAULT_FROM_EMAIL = os.getenv('EMAIL_FROM', '99SquareProperties <enquiry@99squareproperties.com>')
ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', 'nischaymk9225@gmail.com')
SITE_URL = os.getenv('SITE_URL', 'http://127.0.0.1:8000')

# Business metadata
COMPANY_NAME = "99 Square Properties"
COMPANY_PHONE = "08884980222"
COMPANY_PHONE_RAW = "08884980222"
COMPANY_EMAIL = "enquiry@99squareproperties.com"
COMPANY_ADDRESS = "Near Nayara Petrol Bunk, Byrohalli Road, Ramohalli, Kengeri Hobli, Bengaluru, Karnataka - 560074"
COMPANY_MAPS_URL = "https://maps.app.goo.gl/hGau31pXvjp1NKp7A"
COMPANY_RERA = "PRM/KA/RERA/1251/310/PR/241126/006421"

# Production Console Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} [{name}:{lineno}] {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}
