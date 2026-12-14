# ======================================================================
# File:     test_commands.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the backup and import management commands.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_commands.py
# ======================================================================

"""Management command tests.   Cards 24, 31"""

import json
import sqlite3
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

# call_command runs a management command from inside a test, as if typed at the command line.
from django.core.management import call_command
from django.core.management.base import CommandError
# TestCase gives every test its own empty test database that is rolled back afterward.
from django.test import TestCase

from inventory.models import ClientJob, InventoryItem, InventoryTransaction

# Sample export data in the same format the import_json command reads:
# two items (a bulk part and a tool), one job, and two transactions.
# It deliberately mixes number styles (94.0, 20, 1) and empty or None notes
# to check that the importer accepts them.
SAMPLE = {
    "format_version": 1,
    "items": [
        {"item_id": "P-001", "name": "RJ45", "category": "part", "quantity": 94.0, "unit": "each",
         "location": "Shop", "serial_number": "", "status": "available", "reorder_point": 20, "notes": ""},
        {"item_id": "T-001", "name": "Multimeter", "category": "tool", "quantity": 1, "unit": "each",
         "location": "Truck", "serial_number": "SN1", "status": "available", "reorder_point": 0, "notes": None},
    ],
    "jobs": [
        {"job_id": "JOB-101", "client_name": "Acme", "contact_name": "", "contact_info": "",
         "description": "Install", "site_location": "Columbus", "status": "open", "notes": ""},
    ],
    # Transactions refer to items and jobs by their IDs. TX-1 is the opening
    # balance of 100; TX-2 uses 6 on the job (100 - 6 = 94, matching the item above).
    # TX-2's timestamp includes microseconds to check that format is accepted too.
    "transactions": [
        {"transaction_id": "TX-1", "item_id": "P-001", "job_id": None, "timestamp": "2026-10-01T09:30:00",
         "action": "opening balance", "quantity": 100, "from_location": "", "to_location": "Shop", "notes": ""},
        {"transaction_id": "TX-2", "item_id": "P-001", "job_id": "JOB-101",
         "timestamp": "2026-10-02T10:00:00.123456", "action": "use", "quantity": 6,
         "from_location": "Shop", "to_location": "", "notes": ""},
    ],
}


class ImportJsonTests(TestCase):                     # Card 24
    # Before each test: write the sample data to a JSON file in a temporary folder.
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "inventory.json"
        self.path.write_text(json.dumps(SAMPLE), encoding="utf-8")

    # After each test: delete the temporary folder and file.
    def tearDown(self):
        self.tmp.cleanup()

    # A normal import creates every record and links them correctly.
    # stdout=StringIO() captures the command's messages so they don't print during tests.
    def test_import(self):
        call_command("import_json", str(self.path), stdout=StringIO())
        self.assertEqual(InventoryItem.objects.count(), 2)
        self.assertEqual(ClientJob.objects.count(), 1)
        self.assertEqual(InventoryTransaction.objects.count(), 2)
        # The float 94.0 in the file becomes the exact Decimal 94.
        self.assertEqual(InventoryItem.objects.get(item_id="P-001").quantity, Decimal("94"))
        # The old transaction ID is kept in legacy_id, and the job link is restored.
        use = InventoryTransaction.objects.get(legacy_id="TX-2")
        self.assertEqual(use.job.job_id, "JOB-101")

    # --dry-run reads and checks the file but saves nothing.
    def test_dry_run_saves_nothing(self):
        out = StringIO()
        call_command("import_json", str(self.path), "--dry-run", stdout=out)
        self.assertIn("DRY RUN", out.getvalue())
        self.assertEqual(InventoryItem.objects.count(), 0)

    # The importer refuses to run on a database that already has data, so a
    # second import is rejected instead of creating duplicates.
    def test_refuses_non_empty_database(self):
        call_command("import_json", str(self.path), stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("import_json", str(self.path), stdout=StringIO())

    # Adds a transaction that points to an item ("NOPE") that doesn't exist.
    # The import must fail and roll back, leaving no partly imported data.
    def test_bad_reference_undoes_everything(self):
        bad = dict(SAMPLE, transactions=SAMPLE["transactions"] + [dict(SAMPLE["transactions"][0], item_id="NOPE")])
        self.path.write_text(json.dumps(bad), encoding="utf-8")
        with self.assertRaises(CommandError):
            call_command("import_json", str(self.path), stdout=StringIO())
        self.assertEqual(InventoryItem.objects.count(), 0)


class BackupTests(TestCase):                         # Card 31
    # backup_db copies a database file into a folder under a name starting with "inventory_".
    def test_backup_file_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Create an empty SQLite file to stand in for the real database.
            db = Path(tmp) / "source.sqlite3"
            sqlite3.connect(db).close()
            # --source is the database to copy; --dir is where the backup goes.
            call_command("backup_db", "--source", str(db), "--dir", tmp, stdout=StringIO())
            # The backup is the only file in the folder with the "inventory_" prefix.
            self.assertTrue(any(p.name.startswith("inventory_") for p in Path(tmp).iterdir()))