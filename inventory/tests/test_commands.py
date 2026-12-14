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

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from inventory.models import ClientJob, InventoryItem, InventoryTransaction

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
    "transactions": [
        {"transaction_id": "TX-1", "item_id": "P-001", "job_id": None, "timestamp": "2026-10-01T09:30:00",
         "action": "opening balance", "quantity": 100, "from_location": "", "to_location": "Shop", "notes": ""},
        {"transaction_id": "TX-2", "item_id": "P-001", "job_id": "JOB-101",
         "timestamp": "2026-10-02T10:00:00.123456", "action": "use", "quantity": 6,
         "from_location": "Shop", "to_location": "", "notes": ""},
    ],
}


class ImportJsonTests(TestCase):                     # Card 24
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "inventory.json"
        self.path.write_text(json.dumps(SAMPLE), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_import(self):
        call_command("import_json", str(self.path), stdout=StringIO())
        self.assertEqual(InventoryItem.objects.count(), 2)
        self.assertEqual(ClientJob.objects.count(), 1)
        self.assertEqual(InventoryTransaction.objects.count(), 2)
        self.assertEqual(InventoryItem.objects.get(item_id="P-001").quantity, Decimal("94"))
        use = InventoryTransaction.objects.get(legacy_id="TX-2")
        self.assertEqual(use.job.job_id, "JOB-101")

    def test_dry_run_saves_nothing(self):
        out = StringIO()
        call_command("import_json", str(self.path), "--dry-run", stdout=out)
        self.assertIn("DRY RUN", out.getvalue())
        self.assertEqual(InventoryItem.objects.count(), 0)

    def test_refuses_non_empty_database(self):
        call_command("import_json", str(self.path), stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("import_json", str(self.path), stdout=StringIO())

    def test_bad_reference_undoes_everything(self):
        bad = dict(SAMPLE, transactions=SAMPLE["transactions"] + [dict(SAMPLE["transactions"][0], item_id="NOPE")])
        self.path.write_text(json.dumps(bad), encoding="utf-8")
        with self.assertRaises(CommandError):
            call_command("import_json", str(self.path), stdout=StringIO())
        self.assertEqual(InventoryItem.objects.count(), 0)


class BackupTests(TestCase):                         # Card 31
    def test_backup_file_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "source.sqlite3"
            sqlite3.connect(db).close()
            call_command("backup_db", "--source", str(db), "--dir", tmp, stdout=StringIO())
            self.assertTrue(any(p.name.startswith("inventory_") for p in Path(tmp).iterdir()))
