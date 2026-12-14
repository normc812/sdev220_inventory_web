# ======================================================================
# File:     import_json.py
# Author:   N Blizard with AI assistance
# Purpose:  Custom command that imports the old desktop app's JSON data.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/management/commands/import_json.py
# ======================================================================

"""
import_json - Copy the Tkinter app's data/inventory.json into the database.  Card 24

Usage (from the folder that contains manage.py):

    python manage.py import_json data/inventory.json
    python manage.py import_json data/inventory.json --dry-run

Like the desktop app's load(), records are restored DIRECTLY. It does not
call receive()/use(), so history is not duplicated, and original
timestamps are kept.

Safety:
  * The JSON file is only read, never changed.
  * Refuses to run if the database already contains items or jobs.
  * Everything runs in one transaction: any error undoes the whole import.
  * --dry-run checks the file and reports counts, then undoes everything.
"""

import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from inventory.models import ClientJob, InventoryItem, InventoryTransaction


class DryRunRollback(Exception):
    """Raised on purpose to undo a --dry-run import."""


def to_decimal(value, field):
    try:
        return Decimal(str(value if value is not None else 0))
    except InvalidOperation:
        raise CommandError(f"Bad number in {field}: {value!r}")


def to_text(value):
    """None becomes an empty string; everything else becomes text."""
    return "" if value is None else str(value)


class Command(BaseCommand):
    help = "Import items, jobs, and transactions from the desktop app's inventory.json"

    def add_arguments(self, parser):
        parser.add_argument("path", help="Path to inventory.json")
        parser.add_argument("--dry-run", action="store_true",
                            help="Check the file without saving anything")

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")

        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise CommandError(f"{path} is not valid JSON: {error}")

        if document.get("format_version") != 1:
            raise CommandError("Unsupported format_version (expected 1).")

        if InventoryItem.objects.exists() or ClientJob.objects.exists():
            raise CommandError("The database already has data. Import into an empty database only.")

        try:
            with transaction.atomic():
                counts = self._import(document)
                if options["dry_run"]:
                    raise DryRunRollback
        except DryRunRollback:
            self.stdout.write(self.style.WARNING(
                "DRY RUN - nothing saved. Would import "
                f"{counts[0]} items, {counts[1]} jobs, {counts[2]} transactions."))
            return

        self.stdout.write(self.style.SUCCESS(
            f"Imported {counts[0]} items, {counts[1]} jobs, {counts[2]} transactions."))

    # ------------------------------------------------------------------

    def _import(self, document):
        items = {}
        for r in document.get("items", []):
            if r["item_id"] in items:
                raise CommandError(f"Duplicate item ID {r['item_id']}")
            items[r["item_id"]] = InventoryItem.objects.create(
                item_id=r["item_id"],
                name=r["name"],
                category=to_text(r.get("category")) or "part",
                quantity=to_decimal(r.get("quantity"), "quantity"),
                unit=to_text(r.get("unit")) or "each",
                location=to_text(r.get("location")),
                serial_number=to_text(r.get("serial_number")),
                status=to_text(r.get("status")) or "available",
                reorder_point=to_decimal(r.get("reorder_point"), "reorder_point"),
                notes=to_text(r.get("notes")),
            )

        jobs = {}
        for r in document.get("jobs", []):
            if r["job_id"] in jobs:
                raise CommandError(f"Duplicate job ID {r['job_id']}")
            jobs[r["job_id"]] = ClientJob.objects.create(
                job_id=r["job_id"],
                client_name=r["client_name"],
                contact_name=to_text(r.get("contact_name")),
                contact_info=to_text(r.get("contact_info")),
                description=to_text(r.get("description")),
                site_location=to_text(r.get("site_location")),
                status=to_text(r.get("status")) or "open",
                notes=to_text(r.get("notes")),
            )

        # The five action names the model accepts, e.g. "receive", "use".
        allowed_actions = {value for value, _label in InventoryTransaction.ACTION_CHOICES}

        count = 0
        for r in document.get("transactions", []):
            if r.get("action") not in allowed_actions:
                raise CommandError(
                    f"Transaction {r.get('transaction_id')} has unknown action {r.get('action')!r}. "
                    f"Allowed: {', '.join(sorted(allowed_actions))}")
            item = items.get(r["item_id"])
            if item is None:
                raise CommandError(f"Transaction {r.get('transaction_id')} refers to unknown item {r['item_id']}")
            job_id = r.get("job_id")
            if job_id and job_id not in jobs:
                raise CommandError(f"Transaction {r.get('transaction_id')} refers to unknown job {job_id}")

            stamp = datetime.fromisoformat(r["timestamp"])
            if timezone.is_naive(stamp):
                # Desktop timestamps had no time zone; treat them as local time.
                stamp = timezone.make_aware(stamp)

            InventoryTransaction.objects.create(
                legacy_id=to_text(r.get("transaction_id")),
                item=item,
                job=jobs.get(job_id) if job_id else None,
                timestamp=stamp,
                action=r["action"],
                quantity=to_decimal(r.get("quantity"), "quantity"),
                from_location=to_text(r.get("from_location")),
                to_location=to_text(r.get("to_location")),
                notes=to_text(r.get("notes")),
            )
            count += 1

        return len(items), len(jobs), count
