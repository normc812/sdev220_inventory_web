# ======================================================================
# File:     test_services.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the receive, use, move and adjust business rules.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_services.py
# ======================================================================

"""Business-rule tests.   Cards 09-15"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from inventory import services
from inventory.models import InventoryItem

from .helpers import make_job, make_part, make_tool


class ValidationHelperTests(TestCase):               # Card 09
    def test_to_quantity(self):
        self.assertEqual(services.to_quantity("2.5"), Decimal("2.5"))
        self.assertEqual(services.to_quantity("0", allow_zero=True), Decimal("0"))
        for bad in ("0", "-1", "abc", "", "nan", "inf"):
            with self.assertRaises(ValidationError, msg=bad):
                services.to_quantity(bad)

    def test_required_text(self):
        self.assertEqual(services.required_text("  Shop ", "Location"), "Shop")
        with self.assertRaises(ValidationError):
            services.required_text("   ", "Location")


class AddItemTests(TestCase):                        # Card 10
    def test_opening_balance_recorded(self):
        item = make_part(quantity="10")
        self.assertEqual(item.transactions.count(), 1)
        self.assertEqual(item.transactions.first().action, "opening balance")

    def test_zero_quantity_has_no_opening_balance(self):
        item = make_part(quantity="0")
        self.assertEqual(item.transactions.count(), 0)

    def test_duplicate_id_rejected(self):
        make_part()
        with self.assertRaises(ValidationError):
            make_part()
        self.assertEqual(InventoryItem.objects.count(), 1)

    def test_blank_name_rejected(self):
        with self.assertRaises(ValidationError):
            services.add_item(InventoryItem(item_id="P-2", name="  "))


class ReceiveTests(TestCase):                        # Card 11
    def test_receive_adds_stock_and_one_transaction(self):
        item = services.receive(make_part(quantity="10"), "2", notes="PO 55")
        self.assertEqual(item.quantity, Decimal("12"))
        t = item.transactions.first()
        self.assertEqual((t.action, t.quantity, t.to_location, t.notes),
                         ("receive", Decimal("2"), "Shop", "PO 55"))
        self.assertEqual(item.transactions.count(), 2)

    def test_bad_quantities_change_nothing(self):
        item = make_part(quantity="10")
        for bad in (0, -3, "abc"):
            with self.assertRaises(ValidationError):
                services.receive(item, bad)
        item.refresh_from_db()
        self.assertEqual(item.quantity, Decimal("10"))
        self.assertEqual(item.transactions.count(), 1)


class UseTests(TestCase):                            # Card 12
    def test_use_with_job(self):
        job = make_job()
        item = services.use(make_part(quantity="10"), 6, job=job)
        self.assertEqual(item.quantity, Decimal("4"))
        self.assertEqual(job.transactions.count(), 1)

    def test_use_exact_amount_reaches_zero(self):
        item = services.use(make_part(quantity="10"), 10)
        self.assertEqual(item.quantity, Decimal("0"))

    def test_overdraw_rejected_and_unchanged(self):
        item = make_part(quantity="10")
        with self.assertRaises(ValidationError):
            services.use(item, 11)
        item.refresh_from_db()
        self.assertEqual(item.quantity, Decimal("10"))
        self.assertEqual(item.transactions.count(), 1)

    def test_closed_job_rejected(self):
        job = make_job(status="closed")
        with self.assertRaises(ValidationError):
            services.use(make_part(), 1, job=job)


class MoveTests(TestCase):                           # Card 13
    def test_move_changes_location_not_quantity(self):
        job = make_job()
        tool = services.move(make_tool(), "Acme site", job=job)
        self.assertEqual(tool.location, "Acme site")
        self.assertEqual(tool.quantity, Decimal("1"))
        t = tool.transactions.first()
        self.assertEqual((t.from_location, t.to_location, t.job), ("Shop", "Acme site", job))

    def test_blank_or_same_location_rejected(self):
        tool = make_tool()
        for bad in ("", "   ", "Shop"):
            with self.assertRaises(ValidationError):
                services.move(tool, bad)
        self.assertEqual(tool.transactions.count(), 1)


class AdjustTests(TestCase):                         # Card 14
    def test_adjust_down_records_difference(self):
        item = services.adjust(make_part(quantity="10"), 8, "Cycle count")
        self.assertEqual(item.quantity, Decimal("8"))
        self.assertEqual(item.transactions.first().quantity, Decimal("-2"))

    def test_adjust_up_and_to_zero(self):
        item = services.adjust(make_part(quantity="10"), 12, "Found box")
        self.assertEqual(item.transactions.first().quantity, Decimal("2"))
        item = services.adjust(item, 0, "All gone")
        self.assertEqual(item.quantity, Decimal("0"))

    def test_reason_required_and_no_change_rejected(self):
        item = make_part(quantity="10")
        with self.assertRaises(ValidationError):
            services.adjust(item, 8, "")
        with self.assertRaises(ValidationError):
            services.adjust(item, 10, "Same")


class ReportingTests(TestCase):                      # Card 15
    def test_low_stock_and_summary(self):
        low = make_part("P-1", quantity="3", reorder_point="5")
        make_part("P-2", quantity="50", reorder_point="5")
        make_job()
        self.assertEqual(list(services.low_stock_items()), [low])
        summary = services.inventory_summary()
        self.assertEqual(summary["item_count"], 2)
        self.assertEqual(summary["low_stock_count"], 1)
        self.assertEqual(summary["open_job_count"], 1)

    def test_close_job(self):
        job = services.close_job(make_job())
        self.assertTrue(job.is_closed)
        with self.assertRaises(ValidationError):
            services.close_job(job)
