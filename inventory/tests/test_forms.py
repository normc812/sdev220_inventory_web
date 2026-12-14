# ======================================================================
# File:     test_forms.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for form validation: item IDs, whole-number quantities and
#           reorder points.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_forms.py
# ======================================================================

"""
Item form tests.   Card 19

These tests check ItemForm (Add item) and ItemEditForm (Edit item) directly,
without a web browser, plus two checks that the Add item page handles bad
input correctly.

Run just this card's tests:
    python manage.py test inventory.tests.test_forms -v 2
"""

from decimal import Decimal                      # exact numbers, like the model uses
import tempfile
from pathlib import Path
from unittest.mock import patch                  # swaps in a fake location list

from django.contrib.auth import get_user_model   # the User model, for logging in
from django.test import TestCase, override_settings   # TestCase gives each test a clean database
from django.urls import reverse                  # turns a route name into a URL

from inventory.forms import ItemEditForm, ItemForm, MoveForm, load_locations, AdjustForm, ReceiveForm, UseForm
from inventory.models import InventoryItem

from .helpers import make_part                   # creates a sample item with history

# The tests use this fixed list instead of your real locations.txt.
TEST_LOCATIONS = ["Shop shelf A", "Truck"]
# Decorator that replaces load_locations with the fixed list above for the
# classes it is applied to (@use_test_locations), so tests don't depend on locations.txt.
use_test_locations = patch("inventory.forms.load_locations", new=lambda: TEST_LOCATIONS)


def valid_item_data(**changes):
    """
    Return a complete, valid set of Add item form fields.

    Each test passes only the fields it wants to change, for example
    valid_item_data(quantity="-1"), so the tests stay short and readable.
    """
    data = {
        "item_id": "P-100",
        "name": "Wire nuts",
        "category": "part",
        "quantity": "5",
        "unit": "box",
        "location": "Shop shelf A",
        "serial_number": "",
        "status": "available",
        "reorder_point": "10",
        "notes": "",
    }
    data.update(changes)                         # apply this test's changes
    return data


@use_test_locations
class ItemFormTests(TestCase):                   # Card 19 - the Add item form
    # The baseline: a complete, correct form passes validation.
    def test_valid_data_is_accepted(self):
        form = ItemForm(data=valid_item_data())
        # is_valid() runs every field check; errors would be listed in form.errors
        self.assertTrue(form.is_valid(), form.errors)

    # Extra spaces around the ID are removed before it is saved.
    def test_item_id_spaces_are_trimmed(self):
        form = ItemForm(data=valid_item_data(item_id="  P-100  "))
        self.assertTrue(form.is_valid(), form.errors)
        # clean_item_id() strips the spaces, so " P-100 " and "P-100" match
        self.assertEqual(form.cleaned_data["item_id"], "P-100")

    def test_required_fields(self):
        # Each of these fields must be filled in, so a blank value is an error.
        for field in ("item_id", "name", "category", "status"):
            with self.subTest(field=field):           # report which field failed
                form = ItemForm(data=valid_item_data(**{field: ""}))
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)

    def test_negative_quantity_rejected(self):
        form = ItemForm(data=valid_item_data(quantity="-1"))
        self.assertFalse(form.is_valid())
        self.assertIn("quantity", form.errors)       # the model's MinValueValidator(0)

    # Letters in a number field produce a field error instead of a crash.
    def test_text_in_number_field_rejected(self):
        form = ItemForm(data=valid_item_data(quantity="five"))
        self.assertFalse(form.is_valid())
        self.assertIn("quantity", form.errors)

    def test_unknown_category_rejected(self):
        # Only part, tool, and equipment are allowed choices.
        form = ItemForm(data=valid_item_data(category="gadget"))
        self.assertFalse(form.is_valid())
        self.assertIn("category", form.errors)

    def test_duplicate_item_id_rejected(self):
        make_part("P-100")                            # an item with this ID already exists
        form = ItemForm(data=valid_item_data(item_id="P-100"))
        self.assertFalse(form.is_valid())
        self.assertIn("item_id", form.errors)         # unique=True on the model

    # Duplicate IDs are caught even when the case or spacing differs.
    def test_duplicate_item_id_rejected_ignoring_case_and_spaces(self):
        make_part("P-100")
        for variant in ("p-100", "  P-100  ", " p-100 "):
            with self.subTest(item_id=variant):
                form = ItemForm(data=valid_item_data(item_id=variant))
                self.assertFalse(form.is_valid())
                self.assertIn("item_id", form.errors)

    # Guards against over-blocking: a genuinely different ID must still pass.
    def test_different_item_id_still_accepted(self):
        make_part("P-100")
        form = ItemForm(data=valid_item_data(item_id="P-101"))
        self.assertTrue(form.is_valid(), form.errors)

    # Quantity on the Add form must be 1 or more, with no decimals.
    def test_quantity_must_be_a_positive_whole_number(self):
        for bad in ("0", "-3", "2.5", "five"):
            with self.subTest(quantity=bad):
                form = ItemForm(data=valid_item_data(quantity=bad))
                self.assertFalse(form.is_valid())
                self.assertIn("quantity", form.errors)

    def test_whole_number_quantity_accepted(self):
        form = ItemForm(data=valid_item_data(quantity="12"))
        self.assertTrue(form.is_valid(), form.errors)


class ItemEditFormTests(TestCase):               # Card 19 - the Edit item form
    def test_protected_fields_are_not_on_the_form(self):
        # Quantity and location change only through Receive/Use/Move/Adjust.
        for field in ("quantity", "location"):
            with self.subTest(field=field):
                self.assertNotIn(field, ItemEditForm().fields)

    def test_item_id_is_on_the_form(self):
        self.assertIn("item_id", ItemEditForm().fields)

    # Even if quantity and location are sent anyway, the form ignores them
    # and saves only the descriptive details.
    def test_edit_changes_details_only(self):
        item = make_part("P-100", quantity="5", location="Shop")
        form = ItemEditForm(instance=item, data={
            "name": "Wire nuts, large",
            "category": "part",
            "unit": "box",
            "serial_number": "",
            "status": "available",
            "reorder_point": "12",
            "notes": "Yellow",
            "quantity": "999",                        # sneaked in; ignore
            "location": "Somewhere else",             # sneaked in; ignore
            "item_id": "P-100",                       # must be included for editing
        })
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        item.refresh_from_db()                        # reload the saved values
        self.assertEqual(item.name, "Wire nuts, large")
        self.assertEqual(item.reorder_point, Decimal("12"))
        self.assertEqual(item.quantity, Decimal("5"))       # unchanged
        self.assertEqual(item.location, "Shop")             # unchanged

    # Helper (not a test): a complete valid set of Edit form fields, with
    # optional changes, like valid_item_data() above.
    def edit_data(self, **changes):
        data = {
            "item_id": "P-100", "name": "Wire nuts", "category": "part",
            "unit": "box", "serial_number": "", "status": "available",
            "reorder_point": "10", "notes": "",
        }
        data.update(changes)
        return data

    # Renaming an item must not lose its history.
    def test_item_id_can_be_renamed_and_history_stays_linked(self):
        item = make_part("P-100")
        history_before = item.transactions.count()
        form = ItemEditForm(instance=item, data=self.edit_data(item_id="P-200"))
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        item.refresh_from_db()
        self.assertEqual(item.item_id, "P-200")
        self.assertEqual(item.transactions.count(), history_before)

    # The duplicate check must not count the item being edited as a clash with itself.
    def test_keeping_own_item_id_is_allowed(self):
        item = make_part("P-100")
        form = ItemEditForm(instance=item, data=self.edit_data(item_id="P-100"))
        self.assertTrue(form.is_valid(), form.errors)

    def test_changing_only_the_case_of_own_item_id_is_allowed(self):
        item = make_part("P-100")
        form = ItemEditForm(instance=item, data=self.edit_data(item_id="p-100"))
        self.assertTrue(form.is_valid(), form.errors)

    # Renaming to another item's ID is rejected, ignoring case and spaces.
    def test_rename_to_another_items_id_rejected_ignoring_case(self):
        make_part("P-200")
        item = make_part("P-100")
        for clash in ("P-200", "p-200", "  P-200  "):
            with self.subTest(item_id=clash):
                form = ItemEditForm(instance=item, data=self.edit_data(item_id=clash))
                self.assertFalse(form.is_valid())
                self.assertIn("item_id", form.errors)

    # An ID that is only spaces counts as blank.
    def test_blank_item_id_rejected_on_edit(self):
        item = make_part("P-100")
        form = ItemEditForm(instance=item, data=self.edit_data(item_id="   "))
        self.assertFalse(form.is_valid())
        self.assertIn("item_id", form.errors)


@use_test_locations
class ItemAddPageErrorTests(TestCase):           # Card 19 - bad input on the web page
    def setUp(self):
        # Every test here starts logged in.
        user = get_user_model().objects.create_user("norm", password="test-pass-123")
        self.client.force_login(user)

    def test_bad_input_shows_form_again_and_saves_nothing(self):
        response = self.client.post(reverse("item_add"), valid_item_data(quantity="-1"))
        self.assertEqual(response.status_code, 200)   # page shown again, not redirected
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(InventoryItem.objects.exists())

    def test_duplicate_id_message_on_page(self):
        make_part("P-100")
        response = self.client.post(reverse("item_add"), valid_item_data(item_id="P-100"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")    # Django's unique message
        self.assertEqual(InventoryItem.objects.filter(item_id="P-100").count(), 1)


@use_test_locations
class LocationDropdownTests(TestCase):           # locations.txt drop-downs
    # Locations must come from the list: unknown or blank values are rejected.
    def test_unlisted_location_rejected_on_add(self):
        form = ItemForm(data=valid_item_data(location="Moon base"))
        self.assertFalse(form.is_valid())
        self.assertIn("location", form.errors)

    def test_blank_location_rejected_on_add(self):
        form = ItemForm(data=valid_item_data(location=""))
        self.assertFalse(form.is_valid())
        self.assertIn("location", form.errors)

    # The Move form uses the same list for its destination.
    def test_move_form_accepts_listed_location(self):
        form = MoveForm(data={"new_location": "Truck", "job": "", "notes": ""})
        self.assertTrue(form.is_valid(), form.errors)

    def test_move_form_rejects_unlisted_location(self):
        form = MoveForm(data={"new_location": "Moon base", "job": "", "notes": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("new_location", form.errors)


class LoadLocationsTests(TestCase):              # reading the text file itself
    # Helper (not a test): write text to a temporary file and load it,
    # pointing the LOCATIONS_FILE setting at that file for the duration.
    def read_file(self, text):
        """Write text to a temporary locations file and load it."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.txt"
            path.write_text(text, encoding="utf-8")
            with override_settings(LOCATIONS_FILE=path):
                return load_locations()

    # Comment lines (#), blank lines, extra spaces and repeats (even in a
    # different case, like "shop") are cleaned out; the first spelling wins.
    def test_skips_blank_lines_comments_and_duplicates(self):
        text = "# my list\nShop\n\n  Truck  \nshop\nOffice\n"
        self.assertEqual(self.read_file(text), ["Shop", "Truck", "Office"])

    # With no file at all, the result is an empty list instead of an error.
    def test_missing_file_gives_empty_list(self):
        missing = Path(tempfile.gettempdir()) / "no_such_locations_file.txt"
        with override_settings(LOCATIONS_FILE=missing):
            self.assertEqual(load_locations(), [])


class WholeNumberStockFormTests(TestCase):
    # Receive and Use take a quantity of 1 or more, in whole units.
    def test_receive_and_use_accept_whole_numbers(self):
        for form_class in (ReceiveForm, UseForm):
            with self.subTest(form=form_class.__name__):
                form = form_class(data={"quantity": "3", "notes": ""})
                self.assertTrue(form.is_valid(), form.errors)

    def test_receive_and_use_reject_fractions_zero_and_text(self):
        for form_class in (ReceiveForm, UseForm):
            for bad in ("0.01", "2.5", "0", "-1", "five"):
                with self.subTest(form=form_class.__name__, quantity=bad):
                    form = form_class(data={"quantity": bad, "notes": ""})
                    self.assertFalse(form.is_valid())
                    self.assertIn("quantity", form.errors)

    # Adjust sets a counted total, so 0 is allowed (an empty shelf);
    # fractions, negatives and text are not.
    def test_adjust_accepts_zero_but_not_fractions_or_negatives(self):
        good = AdjustForm(data={"counted_quantity": "0", "reason": "Empty shelf"})
        self.assertTrue(good.is_valid(), good.errors)
        for bad in ("1.5", "-1", "x"):
            with self.subTest(counted_quantity=bad):
                form = AdjustForm(data={"counted_quantity": bad, "reason": "Count"})
                self.assertFalse(form.is_valid())
                self.assertIn("counted_quantity", form.errors)


class ReorderPointWholeNumberTests(TestCase):
    # Before each test: one saved item with a reorder point of 5 to edit.
    def setUp(self):
        self.item = InventoryItem.objects.create(
            item_id="P-001", name="Bolt", quantity=10, reorder_point=5)

    # Helper (not a test): Edit form fields with the reorder point set to the given value.
    def _edit_data(self, reorder):
        return {"item_id": "P-001", "name": "Bolt", "category": "part",
                "unit": "each", "status": "available",
                "reorder_point": reorder, "notes": ""}

    def test_edit_rejects_decimal(self):
        form = ItemEditForm(self._edit_data("2.5"), instance=self.item)
        self.assertFalse(form.is_valid())
        self.assertIn("reorder_point", form.errors)

    def test_edit_rejects_negative(self):
        form = ItemEditForm(self._edit_data("-1"), instance=self.item)
        self.assertIn("reorder_point", form.errors)

    def test_edit_accepts_whole_number(self):
        form = ItemEditForm(self._edit_data("8"), instance=self.item)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().reorder_point, 8)

    # The database stores 5.00, but the Edit form should show 5.
    def test_edit_form_shows_whole_number_for_stored_decimal(self):
        self.item.refresh_from_db()           # now Decimal("5.00")
        form = ItemEditForm(instance=self.item)
        self.assertEqual(form.initial["reorder_point"], 5)

    # The Add form applies the same whole-number rule to the reorder point.
    def test_add_form_rejects_decimal(self):
        form = ItemForm({"item_id": "P-002", "name": "Nut", "category": "part",
                         "quantity": "3", "unit": "each", "status": "available",
                         "reorder_point": "1.5"})
        self.assertIn("reorder_point", form.errors)