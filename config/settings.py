# ======================================================================
# File:     settings.py
# Author:   N Blizard with AI assistance
# Purpose:  Project-wide Django settings for local use and PythonAnywhere.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/config/settings.py
# ======================================================================

"""
config/settings.py - Project-wide settings for the Consulting Inventory web app.

Card 03 (Configure project settings) and Card 27 (Production settings).

The same file works on your Windows PC and on PythonAnywhere. Anything that
must differ between the two (secret key, debug mode, allowed host names) is
read from ENVIRONMENT VARIABLES, with safe defaults for local development:

    DJANGO_SECRET_KEY      long random string        (required on the server)
    DJANGO_DEBUG           "1" = on, "0" = off        (default "1" locally)
    DJANGO_ALLOWED_HOSTS   comma-separated hosts      (default local only)

On PythonAnywhere these are set at the top of the WSGI file (see Card 29).
"""

import os
from pathlib import Path

# BASE_DIR is the folder that contains manage.py (e.g. ...\inventory_web).
# Every other path below is built from it so the project can be moved freely.
# __file__ is this file; .parent.parent climbs from config/settings.py to the project folder.
BASE_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

# Used by Django to sign sessions and security tokens. The default is only
# acceptable on your own PC; the server MUST supply its own secret value.
# os.environ.get(NAME, default) reads an environment variable, or uses the default.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-only-insecure-key-replace-on-the-server",
)

# DEBUG shows detailed error pages. Helpful locally, unsafe on the internet.
# It is on only when the variable is exactly "1", so a missing or other value
# on the server turns it off... except that the DEFAULT here is "1" (on).
# Always set DJANGO_DEBUG=0 on the server.
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# Host names this site may be reached at. Locally: 127.0.0.1 / localhost.
# On PythonAnywhere: "yourusername.pythonanywhere.com".
# The value is split at commas; strip() removes spaces and blanks are skipped.
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]


# ---------------------------------------------------------------------------
# Installed applications
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",          # built-in admin screens at /admin/
    "django.contrib.auth",           # users, passwords, login/logout
    "django.contrib.contenttypes",   # lets models refer to each other generically (used by auth and admin)
    "django.contrib.sessions",       # remembers who is logged in
    "django.contrib.messages",       # one-time "Saved!" style messages
    "django.contrib.staticfiles",    # CSS files
    "inventory",                     # <- OUR app (models, views, templates)
]

# Middleware runs on every request, top to bottom, and on every response,
# bottom to top.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",          # protects forms
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",   # stops other sites framing ours
]

# The first urls.py Django reads; it includes inventory/urls.py.
ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        # APP_DIRS=True means Django looks in inventory/templates/ automatically.
        "APP_DIRS": True,
        "OPTIONS": {
            # These make request, user and messages available in every template.
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Entry point that PythonAnywhere's web server uses to run the site.
WSGI_APPLICATION = "config.wsgi.application"


# ---------------------------------------------------------------------------
# Database - SQLite
# ---------------------------------------------------------------------------
# SQLite stores everything in ONE file: db.sqlite3 beside manage.py.
# It is built into Python, needs no server, and is ideal for a one-person
# business. Back it up with:  python manage.py backup_db   (Card 31)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# The type of the hidden "id" column that Django adds to each table.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------

# Rules applied when a password is created or changed: not too similar to the
# username, a minimum length, not a commonly used password, and not all digits.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# ---------------------------------------------------------------------------
# Language and time
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Indiana/Indianapolis"   # transaction timestamps shown in local time
USE_I18N = True                              # allow translated text
USE_TZ = True                                # stored in UTC, displayed in TIME_ZONE


# ---------------------------------------------------------------------------
# Static files (CSS)
# ---------------------------------------------------------------------------

STATIC_URL = "static/"      # web address prefix for CSS and images
# "collectstatic" copies all CSS (ours + Django admin's) into this folder.
# PythonAnywhere's Static Files mapping points /static/ here (Card 29).
STATIC_ROOT = BASE_DIR / "staticfiles"

# Text file with the allowed inventory locations (one per line).
LOCATIONS_FILE = BASE_DIR / "locations.txt"
# Safety copies made automatically just before a restore from backup.
BACKUP_DIR = BASE_DIR / "backups"

# ---------------------------------------------------------------------------
# Login behavior
# ---------------------------------------------------------------------------
# Every inventory page requires a login because the site is on the internet.

LOGIN_URL = "login"                 # where @login_required sends visitors
LOGIN_REDIRECT_URL = "item_list"    # where you land after logging in
LOGOUT_REDIRECT_URL = "login"       # where you land after logging out


# ---------------------------------------------------------------------------
# Extra protection when DEBUG is off (i.e. on the server)
# ---------------------------------------------------------------------------

if not DEBUG:
    SESSION_COOKIE_SECURE = True    # only send login cookie over HTTPS
    CSRF_COOKIE_SECURE = True       # same for the form-protection cookie