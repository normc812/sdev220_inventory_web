# ======================================================================
# File:     models.py
# Author:   N Blizard with AI assistance
# Purpose:  Defines the database tables for items, client jobs and history.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/models.py
# ======================================================================

"""
inventory/models.py - The data model (database tables).   Cards 05, 06, 07

Each class below becomes one SQLite table. Each attribute (field) becomes a
column. Django creates and updates the tables for you with:

    python manage.py makemigrations inventory
    python manage.py migrate

These are the same three data classes as the Tkinter desktop app:

    InventoryItem         a part, tool, or piece of equipment
    ClientJob             a consulting assignment for a client
    InventoryTransaction  one recorded event in an item's history

The desktop app's fourth class, Inventory, held these in dicts and lists.
In Django the database holds them, and the Inventory *methods* (receive, use,
move, adjust ...) live in inventory/services.py.

Design rules carried over from the desktop app:
  * Each individually tracked tool/equipment unit gets its own record (qty 1).
  * Bulk parts use one record per part type per location.
  * Categories, statuses, and actions are ordinary strings (no enums).
  * Quantity and location change ONLY through services.py, so every change
    is recorded as a transaction.
"""

from decimal import Decimal

# MinValueValidator rejects numbers below a limit when a model is validated.
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

# Reusable validator: numbers that may not be negative.
NOT_NEGATIVE = [MinValueValidator(Decimal("0"))]


# ---------------------------------------------------------------------------
# Card 05 - InventoryItem
# ---------------------------------------------------------------------------

class InventoryItem(models.Model):
    """A part, tool, or piece of equipment."""

    # Allowed category strings: (value stored in database, label shown to user)
    CATEGORY_CHOICES = [
        ("part", "Part"),
        ("tool", "Tool"),
        ("equipment", "Equipment"),
    ]

    # Suggested statuses. Stored as plain text so you can add your own later.
    STATUS_CHOICES = [
        ("available", "Available"),
        ("in use", "In use"),
        ("repair", "Being repaired"),
        ("calibration", "Out for calibration"),
        ("lost", "Lost"),
        ("retired", "Retired"),
    ]

    # Your own ID such as "P-001" or "T-014". unique=True blocks duplicates.
    # (Django also adds a hidden numeric "id" column used in web addresses.)
    item_id = models.CharField("Item ID", max_length=30, unique=True)
    name = models.CharField(max_length=200)
    # choices makes forms show a drop-down; default is used when none is given.
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="part")

    # DecimalField instead of float avoids rounding errors such as 0.1+0.2.
    # The forms and services only allow whole numbers; the database column
    # still stores two decimal places (so 5 is saved as 5.00).
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                   validators=NOT_NEGATIVE)
    unit = models.CharField(max_length=20, default="each",
                            help_text="each, ft, box, roll, lb ...")
    # blank=True means the box may be left empty on a form.
    location = models.CharField(max_length=100, blank=True,
                                help_text="Shop, Truck, client site ...")
    serial_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="available")
    reorder_point = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                        validators=NOT_NEGATIVE,
                                        help_text="Warn when quantity falls to this level. 0 = no warning.")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["item_id"]          # default sort order for lists

    def __str__(self):
        # How an item appears in drop-downs, the admin, and messages.
        return f"{self.item_id} - {self.name}"

    # A property is used like a field (item.is_low_stock), not called like a
    # method. It is calculated each time, so it is never stored in the database.
    @property
    def is_low_stock(self):
        """True when a reorder point is set and quantity has reached it."""
        return self.reorder_point > 0 and self.quantity <= self.reorder_point


# ---------------------------------------------------------------------------
# Card 06 - ClientJob
# ---------------------------------------------------------------------------

class ClientJob(models.Model):
    """One consulting assignment. Several jobs may share a client name."""

    STATUS_CHOICES = [
        ("open", "Open"),
        ("in progress", "In progress"),
        ("closed", "Closed"),
    ]

    job_id = models.CharField("Job ID", max_length=30, unique=True)
    client_name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=200, blank=True)
    contact_info = models.CharField(max_length=200, blank=True,
                                    help_text="Phone or email")
    # No blank=True here: every job must have a description.
    description = models.TextField()
    site_location = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["job_id"]           # default sort order for lists

    def __str__(self):
        return f"{self.job_id} - {self.client_name}"

    @property
    def is_closed(self):
        """True when the job is finished (closed jobs are hidden from job drop-downs)."""
        return self.status == "closed"


# ---------------------------------------------------------------------------
# Card 07 - InventoryTransaction
# ---------------------------------------------------------------------------

class InventoryTransaction(models.Model):
    """One event in an item's history: opening balance, receive, use, move, adjust."""

    ACTION_CHOICES = [
        ("opening balance", "Opening balance"),
        ("receive", "Receive"),
        ("use", "Use"),
        ("move", "Move"),
        ("adjust", "Adjust"),
    ]

    # ForeignKey = a link to a row in another table.
    # on_delete=PROTECT refuses to delete an item or job that has history,
    # so your records can never lose their audit trail by accident.
    # related_name lets you go the other way: item.transactions.all()
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT,
                             related_name="transactions")
    # The job link is optional (null=True); general stock receipts have no job.
    # null=True lets the database store "no job"; blank=True lets forms leave it empty.
    job = models.ForeignKey(ClientJob, on_delete=models.PROTECT, null=True, blank=True,
                            related_name="transactions")

    # default=timezone.now fills in the current date and time when the event is saved.
    timestamp = models.DateTimeField(default=timezone.now)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)

    # For "adjust" this is the change (+ or -); for everything else it is positive.
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    from_location = models.CharField(max_length=100, blank=True)
    to_location = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    # Original transaction_id from the desktop JSON file, kept for reference.
    legacy_id = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["-timestamp", "-id"]    # newest first (the "-" means descending)

