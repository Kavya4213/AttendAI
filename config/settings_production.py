import os
from django.core.exceptions import ImproperlyConfigured
from .settings import *


# ==========================================
# PRODUCTION CONFIGURATION
# ==========================================

DEBUG = False


# ==========================================
# SECRET KEY
# ==========================================

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must be configured."
    )


# ==========================================
# ALLOWED HOSTS
# ==========================================

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", ""
    ).split(",")
    if host.strip()
]

if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Configure specific production hostnames."
    )


# ==========================================
# HTTPS SECURITY
# ==========================================

SECURE_SSL_REDIRECT = True

SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = "same-origin"


# ==========================================
# SESSION SECURITY
# ==========================================

SESSION_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True

SESSION_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_AGE = 1800

SESSION_EXPIRE_AT_BROWSER_CLOSE = True


# ==========================================
# CSRF SECURITY
# ==========================================

CSRF_COOKIE_SECURE = True

CSRF_COOKIE_HTTPONLY = True

CSRF_COOKIE_SAMESITE = "Lax"


# ==========================================
# CLICKJACKING PROTECTION
# ==========================================

X_FRAME_OPTIONS = "DENY"