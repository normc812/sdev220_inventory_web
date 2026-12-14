# ======================================================================
# File:     backup_db.py
# Author:   N Blizard with AI assistance
# Purpose:  Custom command that saves a backup copy of the database.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/management/commands/backup_db.py
# ======================================================================

"""
backup_db - Make a dated copy of the SQLite database.   Card 31

Usage:
    python manage.py backup_db                  -> backups/inventory_YYYY-MM-DD_HHMM.sqlite3
    python manage.py backup_db --dir D:\\Backups

Uses SQLite's own backup feature, so the copy is consistent even if the
site is in use at that moment. Restore by stopping the site and copying a
backup over db.sqlite3.
"""

import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Create a dated backup copy of the SQLite database"

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=str(settings.BASE_DIR / "backups"),
                            help="Folder to write the backup into")
        parser.add_argument("--source", default=str(settings.DATABASES["default"]["NAME"]),
                            help="Database file to copy (normally db.sqlite3)")

    def handle(self, *args, **options):
        source_path = Path(options["source"])
        if not source_path.exists():
            raise CommandError(f"Database not found: {source_path}")
        folder = Path(options["dir"])
        folder.mkdir(parents=True, exist_ok=True)
        stamp = timezone.localtime().strftime("%Y-%m-%d_%H%M")
        target_path = folder / f"inventory_{stamp}.sqlite3"

        source = sqlite3.connect(source_path)
        target = sqlite3.connect(target_path)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()

        self.stdout.write(self.style.SUCCESS(f"Backup written: {target_path}"))
