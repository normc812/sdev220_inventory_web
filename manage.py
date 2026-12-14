#!/usr/bin/env python
# ======================================================================
# File:     manage.py
# Author:   N Blizard with AI assistance
# Purpose:  Django command-line entry point for running the server,
#           migrations and tests.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/manage.py
# ======================================================================

"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    # Tells Django which settings file to use. setdefault only fills this in
    # if it isn't already set, so the WSGI file or a command prompt can
    # override it.
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # Usually means the virtual environment isn't active: run
        # .venv\Scripts\activate (Windows) and try again.
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # sys.argv holds what you typed after "python manage.py",
    # e.g. ["manage.py", "test", "inventory"]. Django runs that command:
    # runserver, migrate, test, collectstatic, backup_db, and so on.
    execute_from_command_line(sys.argv)


# Run main() only when this file is started directly, not when it is imported.
if __name__ == '__main__':
    main()