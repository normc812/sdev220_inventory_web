# ======================================================================
# File:     test_export.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the CSV and JSON export downloads.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_export.py
# ======================================================================

"""Export tests: CSV / JSON downloads and their time-stamped file names."""

import io
import json
import zipfile

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .helpers import make_part

STAMP = r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}"


class ExportTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user("norm", password="test-pass-123")
        self.client.force_login(user)
        make_part("P-100")

    def get(self, **params):
        return self.client.get(reverse("export_data"), params)

    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.get().status_code, 302)

    def test_items_csv(self):
        response = self.get(data="items", format="csv")
        self.assertEqual(response.status_code, 200)
        self.assertRegex(response["Content-Disposition"],
                         rf'attachment; filename="inventory_items_{STAMP}\.csv"')
        self.assertIn("P-100", response.content.decode("utf-8-sig"))

    def test_everything_json(self):
        response = self.get(data="all", format="json")
        self.assertRegex(response["Content-Disposition"], rf"inventory_all_{STAMP}\.json")
        payload = json.loads(response.content)
        self.assertEqual(set(payload), {"items", "jobs", "history"})
        self.assertEqual(payload["items"][0]["item_id"], "P-100")

    def test_everything_csv_is_zip_of_three_files(self):
        response = self.get(data="all", format="csv")
        self.assertRegex(response["Content-Disposition"], rf"inventory_all_{STAMP}\.zip")
        names = zipfile.ZipFile(io.BytesIO(response.content)).namelist()
        self.assertEqual(len(names), 3)

    def test_bad_choice_rejected(self):
        self.assertEqual(self.get(data="items", format="xml").status_code, 400)
        self.assertEqual(self.get(data="secrets", format="csv").status_code, 400)
