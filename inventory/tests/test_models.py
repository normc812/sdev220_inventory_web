# ======================================================================
# File:     test_models.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the item, job and history models.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_models.py
# ======================================================================

"""Model tests.   Cards 05, 06, 07"""

from decimal import Decimal

# ValidationError is what full_clean() raises when a model's data breaks a rule.
from django.core.exceptions import ValidationError
# ProtectedError is raised when deleting a record that other records depend on.
from django.db.models.deletion import ProtectedError
# TestCase gives every test its own empty test database that is rolled back afterward.
from django.test import TestCase

from inventory.models import ClientJob, InventoryItem, InventoryTransaction

# make_job and make_part create sample records (see helpers.py).
from .helpers import make_job, make_part


class ItemModelTests(TestCase):                      # Card 05
    # An unsaved item shows as "ID - name" and starts with sensible defaults.
    def test_str_and_defaults(self):
        item = InventoryItem(item_id="P-9", name="Cable tie")
        self.assertEqual(str(item), "P-9 - Cable tie")
        self.assertEqual(item.category, "part")
        self.assertEqual(item.unit, "each")
        self.assertEqual(item.status, "available")

    # full_clean() runs the model's validation rules without saving anything.
    def test_negative_quantity_invalid(self):
        item = InventoryItem(item_id="P-9", name="Cable tie", quantity=Decimal("-1"))
        with self.assertRaises(ValidationError):
            item.full_clean()

    # Only the listed categories are allowed; "snack" is not one of them.
    def test_invalid_category_invalid(self):
        item = InventoryItem(item_id="P-9", name="Cable tie", category="snack")
        with self.assertRaises(ValidationError):
            item.full_clean()

    # Low stock means quantity is at or below the reorder point, but not when the
    # reorder point is 0 (an item with no reorder point set is never flagged).
    def test_low_stock_flag(self):
        self.assertTrue(InventoryItem(quantity=5, reorder_point=5).is_low_stock)
        self.assertFalse(InventoryItem(quantity=6, reorder_point=5).is_low_stock)
        self.assertFalse(InventoryItem(quantity=0, reorder_point=0).is_low_stock)


class JobModelTests(TestCase):                       # Card 06
    # A new job shows as "ID - client", starts open, and is not closed.
    def test_str_default_status_and_closed(self):
        job = make_job()
        self.assertEqual(str(job), "JOB-101 - Acme Co.")
        self.assertEqual(job.status, "open")
        self.assertFalse(job.is_closed)

    # Job IDs must be unique, so a second job with the same ID fails validation.
    def test_duplicate_job_id_invalid(self):
        make_job()
        with self.assertRaises(ValidationError):
            ClientJob(job_id="JOB-101", client_name="X", description="Y").full_clean()


class TransactionModelTests(TestCase):               # Card 07
    # A transaction links to both an item and a job. Transactions are listed
    # newest first, and the job can look up its own transactions.
    def test_links_and_ordering(self):
        item = make_part()
        job = make_job()
        InventoryTransaction.objects.create(item=item, job=job, action="use", quantity=1)
        newest = item.transactions.first()
        self.assertEqual(newest.action, "use")              # newest first
        self.assertEqual(job.transactions.count(), 1)

    # Deleting an item that has history is blocked, so the audit trail can't be lost.
    def test_item_with_history_cannot_be_deleted(self):
        item = make_part()                                   # has opening balance
        with self.assertRaises(ProtectedError):
            item.delete()