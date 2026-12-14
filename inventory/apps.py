# ======================================================================
# File:     apps.py
# Author:   N Blizard with AI assistance
# Purpose:  Configuration for the inventory app.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/apps.py
# ======================================================================

# AppConfig is Django's base class for describing one app inside a project.
from django.apps import AppConfig


class InventoryConfig(AppConfig):
    # The app's Python package name. Django matches it to the "inventory"
    # entry in INSTALLED_APPS in config/settings.py.
    name = 'inventory'