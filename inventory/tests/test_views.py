# ======================================================================
# File:     test_views.py
# Author:   N Blizard with AI assistance
# Purpose:  Tests for the web pages, login and permissions.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/test_views.py
# ======================================================================

"""Web page tests.   Cards 16-23"""

from decimal import Decimal

from django.contrib.auth import get_user_model
# TestCase gives every test its own empty test database that is rolled back afterward.
from django.test import TestCase
from django.urls import reverse                  # turns a route name into a URL

from inventory.models import ClientJob, InventoryItem

# make_job and make_part create sample records (see helpers.py).
from .helpers import make_job, make_part


class LoginTests(TestCase):                          # Card 16
    # A logged-out visitor is redirected (302) to the login page from every main page.
    def test_pages_require_login(self):
        for name in ("item_list", "item_add", "job_list", "history"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn(reverse("login"), response.url)

    # The login page itself is open to everyone (200 means it loaded normally).
    def test_login_page_loads(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)

    def test_login_page_has_splash_screen(self):   # added for card 16, not in original test plan - login page should have splash screen with logo and text
        response = self.client.get(reverse("login"))
        self.assertContains(response, 'id="splash"')
        self.assertContains(response, "BTSllc Consulting Inventory")
        self.assertContains(response, "Prepared by Norman C. Blizard")
        self.assertContains(response, "btsllc_logo2.jpg")


class LoggedInTestCase(TestCase):
    """Base class: every test starts logged in."""
    # The classes below inherit from this one instead of TestCase, so each of
    # their tests begins with a logged-in user.
    def setUp(self):
        user = get_user_model().objects.create_user("norm", password="test-pass-123")
        self.client.force_login(user)            # log in without typing a password


class ItemPageTests(LoggedInTestCase):               # Cards 17-20
    # The "low" filter shows only low-stock items (P-1 is at 3, reorder at 5);
    # the search box finds an item by its ID.
    def test_list_search_and_low_filter(self):
        make_part("P-1", quantity="3", reorder_point="5")
        make_part("P-2", quantity="50")
        response = self.client.get(reverse("item_list"), {"low": "1"})
        self.assertContains(response, "P-1")
        self.assertNotContains(response, ">P-2<")
        response = self.client.get(reverse("item_list"), {"q": "P-2"})
        self.assertContains(response, "P-2")

    # Posting the Add item form saves the item, sends the user to its detail
    # page, and records the opening balance as one history entry.
    def test_add_item_page(self):
        response = self.client.post(reverse("item_add"), {
            "item_id": "E-1", "name": "Drill", "category": "equipment",
            "quantity": "1", "unit": "each", "location": "Shop", "serial_number": "",
            "status": "available", "reorder_point": "0", "notes": "",
        })
        item = InventoryItem.objects.get(item_id="E-1")
        self.assertRedirects(response, reverse("item_detail", args=[item.pk]))
        self.assertEqual(item.transactions.count(), 1)

    # A quantity of 999 sneaked into the Edit form is ignored; the name changes
    # but the quantity stays 10.
    def test_edit_cannot_change_quantity(self):
        item = make_part(quantity="10")
        self.client.post(reverse("item_edit", args=[item.pk]), {
            "item_id": item.item_id,
            "name": "Renamed", "category": "part", "unit": "each", "serial_number": "",
            "status": "available", "reorder_point": "5", "notes": "", "quantity": "999",
        })
        item.refresh_from_db()                   # reload the saved values
        self.assertEqual(item.name, "Renamed")
        self.assertEqual(item.quantity, Decimal("10"))

    # The detail page lists the item's history, including its opening balance.
    def test_detail_page(self):
        item = make_part()
        self.assertContains(self.client.get(reverse("item_detail", args=[item.pk])), "Opening balance")

    def test_edit_page_rejects_duplicate_item_id(self):  # browser level client validation prevents this, but test anyway
        make_part("P-200")
        item = make_part("P-100")
        response = self.client.post(reverse("item_edit", args=[item.pk]), {
            "item_id": "p-200", "name": "Wire nuts", "category": "part",
            "unit": "each", "serial_number": "", "status": "available",
            "reorder_point": "0", "notes": "",
        })
        self.assertEqual(response.status_code, 200)       # form shown again
        self.assertContains(response, "already exists")
        item.refresh_from_db()
        self.assertEqual(item.item_id, "P-100")           # unchanged


class ActionPageTests(LoggedInTestCase):             # Card 21
    # Runs all four actions in order: 10 + 5 received - 3 used = 12, moved to
    # Truck, then counted at 11. Five history entries result: the opening
    # balance plus the four actions.
    def test_receive_use_move_adjust(self):
        item = make_part(quantity="10")
        job = make_job()
        url = lambda action: reverse("item_action", args=[item.pk, action])
        self.client.post(url("receive"), {"quantity": "5", "notes": ""})
        self.client.post(url("use"), {"quantity": "3", "job": job.pk, "notes": ""})
        self.client.post(url("move"), {"new_location": "Truck", "job": "", "notes": ""})
        self.client.post(url("adjust"), {"counted_quantity": "11", "reason": "Count"})
        item.refresh_from_db()
        self.assertEqual((item.quantity, item.location), (Decimal("11"), "Truck"))
        self.assertEqual(item.transactions.count(), 5)

    # Using more than is on hand shows the form again (200) with an error message.
    def test_overdraw_shows_error_on_form(self):
        item = make_part(quantity="10")
        response = self.client.post(reverse("item_action", args=[item.pk, "use"]),
                                    {"quantity": "50", "notes": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "available")

    # An action name that doesn't exist gives 404 (page not found).
    def test_unknown_action_404(self):
        item = make_part()
        response = self.client.get(reverse("item_action", args=[item.pk, "steal"]))
        self.assertEqual(response.status_code, 404)


class JobPageTests(LoggedInTestCase):                # Card 22
    # Add a job through the form, then close it with a POST request.
    def test_add_and_close_job(self):
        self.client.post(reverse("job_add"), {
            "job_id": "JOB-7", "client_name": "Smith", "contact_name": "",
            "contact_info": "", "description": "Survey", "site_location": "",
            "status": "open", "notes": "",
        })
        job = ClientJob.objects.get(job_id="JOB-7")
        self.client.post(reverse("job_close", args=[job.pk]))
        job.refresh_from_db()
        self.assertTrue(job.is_closed)

    # Closing changes data, so a plain GET is refused with 405 (method not allowed).
    def test_close_requires_post(self):
        job = make_job()
        self.assertEqual(self.client.get(reverse("job_close", args=[job.pk])).status_code, 405)


# test history page
class HistoryPageTests(LoggedInTestCase):            # Card 23
    # Filtering by action: "opening balance" finds the new item's entry;
    # "use" matches nothing, so the empty-list message appears.
    def test_history_filter(self):
        make_part()
        response = self.client.get(reverse("history"), {"action": "opening balance"})
        self.assertContains(response, "P-001")
        response = self.client.get(reverse("history"), {"action": "use"})
        self.assertContains(response, "No transactions.")


# test help page
class HelpPageTests(TestCase):
    # Logged out: redirected (302) to the login page.
    def test_help_requires_login(self):
        response = self.client.get(reverse("help"))
        self.assertEqual(response.status_code, 302)

    # Logged in: the page loads and contains its "Quick reference" heading.
    def test_help_page_shows_for_logged_in_user(self):
        user = get_user_model().objects.create_user("norm", password="test-pass-123")
        self.client.force_login(user)
        response = self.client.get(reverse("help"))
        self.assertContains(response, "Quick reference")