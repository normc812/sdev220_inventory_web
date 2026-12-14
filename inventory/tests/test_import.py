# ======================================================================
# File:     test_import.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for restoring data from backup files.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_import.py
# ======================================================================

"""Restore tests: round trips, bad files, rollback, safety copy, permissions."""

import json
import tempfile
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from inventory import exports
from inventory.models import InventoryItem, InventoryTransaction

from .helpers import make_part


class RestoreTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.backup_dir = Path(folder.name)
        override = override_settings(BACKUP_DIR=self.backup_dir)
        override.enable()
        self.addCleanup(override.disable)

        staff = get_user_model().objects.create_user("norm", password="x", is_staff=True)
        self.client.force_login(staff)
        make_part("P-100", quantity="5", location="Shop")
        self.history_count = InventoryTransaction.objects.count()

    def upload(self, content, name, confirm=True):
        data = {"file": SimpleUploadedFile(name, content)}
        if confirm:
            data["confirm"] = "on"
        return self.client.post(reverse("import_data"), data)

    def test_json_round_trip_replaces_data(self):
        content, _, _ = exports.build_export("all", "json")
        make_part("P-200")                                  # added after the backup
        response = self.upload(content, "backup.json")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(InventoryItem.objects.values_list("item_id", flat=True)), ["P-100"])
        self.assertEqual(InventoryItem.objects.get().quantity, Decimal("5"))
        self.assertEqual(InventoryTransaction.objects.count(), self.history_count)

    def test_zip_round_trip(self):
        content, _, _ = exports.build_export("all", "csv")
        make_part("P-200")
        self.upload(content, "backup.zip")
        self.assertEqual(list(InventoryItem.objects.values_list("item_id", flat=True)), ["P-100"])

    def test_safety_copy_is_written(self):
        content, _, _ = exports.build_export("all", "json")
        self.upload(content, "backup.json")
        self.assertEqual(len(list(self.backup_dir.glob("before_restore_*.json"))), 1)

    def test_partial_file_rejected_and_data_kept(self):
        response = self.upload(b'{"items": []}', "partial.json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(InventoryItem.objects.filter(item_id="P-100").exists())

    def test_bad_row_rolls_everything_back(self):
        content, _, _ = exports.build_export("all", "json")
        payload = json.loads(content)
        payload["history"][0]["item_id"] = "NOPE"           # fails after the old data is deleted
        response = self.upload(json.dumps(payload).encode(), "bad.json")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "unknown item_id")
        self.assertTrue(InventoryItem.objects.filter(item_id="P-100").exists())
        self.assertEqual(InventoryTransaction.objects.count(), self.history_count)

    def test_confirmation_required(self):
        content, _, _ = exports.build_export("all", "json")
        make_part("P-200")
        response = self.upload(content, "backup.json", confirm=False)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(InventoryItem.objects.filter(item_id="P-200").exists())

    def test_non_staff_forbidden(self):
        user = get_user_model().objects.create_user("helper", password="x")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("import_data")).status_code, 403)
