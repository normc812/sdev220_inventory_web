# =============================================================================
# Program Name: config/urls.py (Top-level URL routes, Card 17)
# Date:         2026-12-09
# Author:       nblizard with AI assistance
# GitHub URL:   https://github.com/normc812/sdev220_inventory_web
# =============================================================================

"""
config/urls.py - Top-level URL routes.   (Card 17)


Django reads this list top to bottom and sends each web address to the
matching handler:


    /admin/      -> Django"s built-in admin screens
    /accounts/   -> login, logout, password change (built into Django)
    everything   -> our inventory app (inventory/urls.py)
"""


# admin: Django"s built-in site for managing database records.
from django.contrib import admin

# include: pulls in another file"s list of URL routes.
# path: defines one URL pattern and where it should go.
from django.urls import include, path


# Django checks this list from top to bottom and uses the first match.
# Order matters: the catch-all "" route must stay LAST, or it would
# swallow the admin and accounts addresses before they were checked.
urlpatterns = [
    # Any address starting with /admin/ goes to the Django admin site.
    path("admin/", admin.site.urls),

    # Any address starting with /accounts/ uses Django"s ready-made
    # authentication views (login, logout, password change/reset).
    # Note: the login page needs a template at registration/login.html.
    path("accounts/", include("django.contrib.auth.urls")),

    # Everything else is handed to the inventory app's own urls.py.
    # The empty "" prefix means inventory URLs start at the site root.
    path("", include("inventory.urls")),
]