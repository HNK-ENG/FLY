import os
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
)

environ.Env.read_env(os.path.join(BASE_DIR, ".env"))

SECRET_KEY = env("SECRET_KEY", default="insecure-dev-key")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework.authtoken",
    "django_filters",
    "drf_spectacular",
    "shop.apps.ShopConfig",
]

MIDDLEWARE = [
    # Must stay above any middleware that can return a response (e.g.
    # CommonMiddleware) so CORS headers are added to those responses too.
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Browser frontends (the micro frontends) on other origins that may call this
# API. Comma-separated full origins, e.g.
# CORS_ALLOWED_ORIGINS=http://localhost:5173,https://shop.example.com
# Empty by default so no cross-origin access is granted unless configured.
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# Base URL of the frontend. Used to build the login links sent to users,
# e.g. FRONTEND_BASE_URL=https://shop.example.com (no trailing slash).
FRONTEND_BASE_URL = env("FRONTEND_BASE_URL", default="http://localhost:5173").rstrip("/")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", default="fly_shop"),
        "USER": env("POSTGRES_USER", default="fly_user"),
        "PASSWORD": env("POSTGRES_PASSWORD", default="fly_password"),
        "HOST": env("POSTGRES_HOST", default="localhost"),
        "PORT": env("POSTGRES_PORT", default="5432"),
    }
}

AUTH_USER_MODEL = "shop.User"

# How many days a login stays valid before the user has to log in again.
AUTH_TOKEN_EXPIRY_DAYS = 30

# TEST ONLY: turns on the endpoints in shop/test_api.py that delete users and
# orders. Only docker-compose.test.yml sets it; never enable it elsewhere.
ENABLE_TEST_API = env.bool("ENABLE_TEST_API", default=False)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "shop.authentication.ExpiringTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Overridable per environment, e.g. raised by docker-compose.test.yml so
    # an e2e run isn't throttled. Dev and prod keep these defaults.
    "DEFAULT_THROTTLE_RATES": {
        "auth_signup": env("THROTTLE_AUTH_SIGNUP", default="5/hour"),
        "auth_login": env("THROTTLE_AUTH_LOGIN", default="10/hour"),
        "auth_verify": env("THROTTLE_AUTH_VERIFY", default="20/hour"),
    },
    "DEFAULT_PAGINATION_CLASS": "shop.pagination.StandardResultsSetPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "shop.exceptions.custom_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "FLY E-Commerce API",
    "DESCRIPTION": "Backend REST API for the FLY e-commerce platform.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# AWS S3 - same bucket is used from local dev and production.
AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY", default="")
AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", default="eu-central-1")
AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME", default="fly-product-images")
# Optional: set to a CloudFront domain later to serve images through a CDN
# instead of directly from S3. Leave blank to use the standard S3 URL.
AWS_S3_PUBLIC_URL = env("AWS_S3_PUBLIC_URL", default="")
