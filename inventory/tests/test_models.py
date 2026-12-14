# ======================================================================
# File:     test_models.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the item, job and history models.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_models.py
# ======================================================================

"""Model tests.   Cards 05, 06, 07"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from inventory.models import ClientJob, InventoryItem, InventoryTransaction

from .helpers import make_job, make_part


class ItemModelTests(TestCase):                      # Card 05
    def test_str_and_defaults(self):
        item = InventoryItem(item_id="P-9", name="Cable tie")
        self.assertEqual(str(item), "P-9 - Cable tie")
        self.assertEqual(item.category, "part")
        self.assertEqual(item.unit, "each")
        self.assertEqual(item.status, "available")

    def test_negative_quantity_invalid(self):
        item = InventoryItem(item_id="P-9", name="Cable tie", quantity=Decimal("-1"))
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_invalid_category_invalid(self):
        item = InventoryItem(item_id="P-9", name="Cable tie", category="snack")
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_low_stock_flag(self):
        self.assertTrue(InventoryItem(quantity=5, reorder_point=5).is_low_stock)
        self.assertFalse(InventoryItem(quantity=6, reorder_point=5).is_low_stock)
        self.assertFalse(InventoryItem(quantity=0, reorder_point=0).is_low_stock)


class JobModelTests(TestCase):                       # Card 06
    def test_str_default_status_and_closed(self):
        job = make_job()
        self.assertEqual(str(job), "JOB-101 - Acme Co.")
        self.assertEqual(job.status, "open")
        self.assertFalse(job.is_closed)

    def test_duplicate_job_id_invalid(self):
        make_job()
        with self.assertRaises(ValidationError):
            ClientJob(job_id="JOB-101", client_name="X", description="Y").full_clean()


class TransactionModelTests(TestCase):               # Card 07
    def test_links_and_ordering(self):
        item = make_part()
        job = make_job()
        InventoryTransaction.objects.create(item=item, job=job, action="use", quantity=1)
        newest = item.transactions.first()
        self.assertEqual(newest.action, "use")              # newest first
        self.assertEqual(job.transactions.count(), 1)

    def test_item_with_history_cannot_be_deleted(self):
        item = make_part()                                   # has opening balance
        with self.assertRaises(ProtectedError):
            item.delete()
