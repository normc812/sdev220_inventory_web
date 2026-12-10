# =============================================================================
# Program Name: config/asg.py (Project-wide settings, Cards 03 and 27)
# Date:         2026-12-09
# Author:       nblizard with AI assistance
# GitHub URL:   https://github.com/normc812/sdev220_inventory_web
#
"""
ASGI config for config project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()
