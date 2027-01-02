from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
ADMIN_URL = env("DJANGO_ADMIN_URL", default="admin/").strip("/") + "/"

# --- Econt Shipping API (defaults to official Econt demo sandbox) ---
ECONT_API_URL = env("ECONT_API_URL", default="https://demo.econt.com/ee/services").rstrip("/")
ECONT_API_USER = env("ECONT_API_USER", default="iasp-dev")
ECONT_API_PASSWORD = env("ECONT_API_PASSWORD", default="1Asp-dev")

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'axes',

    'rest_framework',
    'corsheaders',

    'apps.catalog',
    'apps.orders',
    'apps.services',
    'apps.shop_info',
    'apps.core'
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env("DB_NAME"),
        'USER': env("DB_USER"),
        'PASSWORD': env("DB_PASSWORD"),
        'HOST': env("DB_HOST"),
        'PORT': env("DB_PORT"),
    }
}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'bg'

TIME_ZONE = 'Europe/Sofia'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="GSM Service <no-reply@localhost>")
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:3000").rstrip("/")

# Comma-separated staff emails notified on every new order
SHOP_NOTIFICATION_EMAILS = env.list("SHOP_NOTIFICATION_EMAILS", default=[])

# Optional: instant Telegram bot alerts on new orders (leave blank to disable)
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID", default="")

REST_FRAMEWORK = {
    "DEFAULT_THROTTLE_CLASSES": [],  # only applied where explicitly set, not globally
    "DEFAULT_THROTTLE_RATES": {
        "order_create": "100/hour",
        "order_detail": "15/hour",
        "econt_offices": "60/minute",
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 12,
    "NUM_PROXIES": env.int("DRF_NUM_PROXIES", default=0),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAdminUser",
    ],
}
# it's using Django's default local-memory cache, which means restarting the dev server clears the throttle history

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# --- Brute-force protection for Django Admin (django-axes) ---
AXES_FAILURE_LIMIT = 5          #lock out after 5 wrong passwords
AXES_COOLOFF_TIME = 1           #lock out for 1 hour
AXES_RESET_ON_SUCCESS = True    # clear failure counter after a valid login
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
# Tie Axes' proxy trust to the same DDRF_NUM_PROXIES setting from S1
# so attackers can't bypass login by spoofing X-Forwarded-For!
AXES_IPWARE_PROXY_COUNT = env.int("DRF_NUM_PROXIES", default=0)