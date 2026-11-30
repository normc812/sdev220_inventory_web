"""
config/urls.py - Top-level URL routes.   (Card 17)

Django reads this list top to bottom and sends each web address to the
matching handler:

    /admin/      -> Django's built-in admin screens
    /accounts/   -> login, logout, password change (built into Django)
    everything   -> our inventory app (inventory/urls.py)
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("inventory.urls")),
]
