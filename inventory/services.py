# ======================================================================
# File:     services.py
# Author:   N Blizard with AI assistance
# Purpose:  Business rules for stock changes: receive, use, move and adjust,
#           with history records.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/services.py
# ======================================================================

"""
inventory/services.py - Business rules.   Cards 09-15

This file replaces the methods of the desktop app's Inventory class.
It is the ONLY place that changes stock quantities or locations, so every
change is checked and recorded in the same way no matter which web page
(or test, or admin command) asks for it.

Rules enforced here (same as the desktop app):
  * Quantities must be numbers greater than zero (counts may be zero).
  * You cannot use more stock than is available.
  * Closed jobs cannot receive new activity.
  * Each successful change creates exactly ONE InventoryTransaction.
  * If any check fails, NOTHING is changed.

@transaction.atomic wraps each function in a database transaction:
either every step succeeds and is saved, or an error undoes all of it.
This is what the desktop app's manual rollback code used to do.

Errors are raised as django.core.exceptions.ValidationError. The web views
catch them and show the message on the form.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
# F("field") refers to a column inside a database query, so two columns of the
# same row can be compared without loading the rows into Python.
from django.db.models import F

from .models import ClientJob, InventoryItem, InventoryTransaction


# ---------------------------------------------------------------------------
# Card 09 - Validation helpers
# ---------------------------------------------------------------------------

def to_quantity(value, allow_zero=False, label="Quantity"):
    """
    Convert user input to a Decimal and check it.

    to_quantity("2.5")               -> Decimal("2.5")
    to_quantity("0")                 -> ValidationError
    to_quantity("0", allow_zero=True)-> Decimal("0")
    to_quantity("abc")               -> ValidationError
    """
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValidationError(f"{label} must be a number.")
    # Decimal accepts text such as "NaN" and "Infinity"; reject those.
    if not number.is_finite():
        raise ValidationError(f"{label} must be a normal number.")
    if number < 0:
        raise ValidationError(f"{label} cannot be negative.")
    if number == 0 and not allow_zero:
        raise ValidationError(f"{label} must be greater than zero.")
    return number


def required_text(value, label):
    """Return trimmed text, or raise an error if it is blank."""
    text = (value or "").strip()          # "or ''" also handles None
    if not text:
        raise ValidationError(f"{label} is required.")
    return text


def check_job_open(job):
    """A job is optional, but if one is given it must not be closed."""
    if job is not None and job.is_closed:
        raise ValidationError(f"Job {job.job_id} is closed.")


def _lock(item):
    """
    Re-read the item from the database inside the current transaction.

    This guarantees we work with the latest saved quantity, even if the
    page the user submitted was opened a while ago.
    """
    # select_for_update() locks the row until the transaction ends, so two
    # people changing the same item at once cannot overwrite each other.
    # (SQLite ignores the lock request, but databases such as PostgreSQL honor it.)
    return InventoryItem.objects.select_for_update().get(pk=item.pk)


def _record(item, action, quantity, job=None, from_location="", to_location="", notes=""):
    """Create one history row. Used by every operation below."""
    return InventoryTransaction.objects.create(
        item=item, job=job, action=action, quantity=quantity,
        from_location=from_location, to_location=to_location, notes=notes or "",
    )


# ---------------------------------------------------------------------------
# Card 10 - Add an item (with opening balance)
# ---------------------------------------------------------------------------

@transaction.atomic
def add_item(item):
    """
    Save a NEW item. If it starts with stock, record an opening balance.

    `item` is an unsaved InventoryItem (for example from form.save(commit=False)).
    full_clean() runs every model check: required fields, valid category,
    no negative numbers, and no duplicate Item ID.
    """
    item.item_id = required_text(item.item_id, "Item ID")
    item.name = required_text(item.name, "Name")
    item.full_clean()
    item.save()
    # Only items that start with stock get an opening-balance history row.
    if item.quantity > 0:
        _record(item, "opening balance", item.quantity, to_location=item.location,
                notes="Starting quantity")
    return item


# ---------------------------------------------------------------------------
# Card 11 - Receive stock
# ---------------------------------------------------------------------------

@transaction.atomic
def receive(item, quantity, notes=""):
    """Add stock to an existing item record."""
    qty = to_quantity(quantity)             # must be greater than zero
    item = _lock(item)                      # work from the latest saved quantity
    item.quantity += qty
    item.save(update_fields=["quantity"])   # save only the column that changed
    _record(item, "receive", qty, to_location=item.location, notes=notes)
    return item


# ---------------------------------------------------------------------------
# Card 12 - Use (consume) stock
# ---------------------------------------------------------------------------

@transaction.atomic
def use(item, quantity, job=None, notes=""):
    """Remove stock that is used up, optionally charging it to a job."""
    qty = to_quantity(quantity)
    check_job_open(job)
    item = _lock(item)
    # Check against the freshly locked quantity, not the one on the page.
    if qty > item.quantity:
        # normalize() drops extra zeros, so 5.00 is shown as 5.
        raise ValidationError(
            f"Only {item.quantity.normalize():f} {item.unit} of {item.item_id} available."
        )
    item.quantity -= qty
    item.save(update_fields=["quantity"])
    _record(item, "use", qty, job=job, from_location=item.location, notes=notes)
    return item


# ---------------------------------------------------------------------------
# Card 13 - Move an item to another location
# ---------------------------------------------------------------------------

@transaction.atomic
def move(item, new_location, job=None, notes=""):
    """
    Move the WHOLE record to a new location (e.g. take a tool to a job site).
    Quantity does not change. Partial transfers are not part of this version.
    """
    new_location = required_text(new_location, "New location")
    check_job_open(job)
    item = _lock(item)
    if new_location == item.location:
        raise ValidationError(f"{item.item_id} is already at {new_location}.")
    old_location = item.location            # remember it for the history row
    item.location = new_location
    item.save(update_fields=["location"])
    _record(item, "move", item.quantity, job=job,
            from_location=old_location, to_location=new_location, notes=notes)
    return item


# ---------------------------------------------------------------------------
# Card 14 - Adjust to a physical count
# ---------------------------------------------------------------------------

@transaction.atomic
def adjust(item, counted_quantity, reason=""):
    """
    Set the quantity to what you actually counted on the shelf.
    The transaction stores the DIFFERENCE (e.g. -2 if two were missing).
    """
    # A count of 0 is allowed (an empty shelf); a reason is always required.
    counted = to_quantity(counted_quantity, allow_zero=True, label="Counted quantity")
    reason = required_text(reason, "Reason")
    item = _lock(item)
    difference = counted - item.quantity    # negative means stock was missing
    if difference == 0:
        raise ValidationError("The count matches the current quantity; nothing to adjust.")
    item.quantity = counted
    item.save(update_fields=["quantity"])
    _record(item, "adjust", difference, from_location=item.location, notes=reason)
    return item


# ---------------------------------------------------------------------------
# Card 15 - Jobs and reporting
# ---------------------------------------------------------------------------

@transaction.atomic
def close_job(job):
    """Mark a job closed. Its history stays; no new activity is allowed."""
    if job.is_closed:
        raise ValidationError(f"Job {job.job_id} is already closed.")
    job.status = "closed"
    job.save(update_fields=["status"])
    return job


def low_stock_items():
    """Items with a reorder point whose quantity is at or below it."""
    # reorder_point__gt=0 skips items with no warning set;
    # quantity__lte=F("reorder_point") compares the two columns of each row.
    return InventoryItem.objects.filter(reorder_point__gt=0, quantity__lte=F("reorder_point"))


def inventory_summary():
    """Counts shown at the top of the Inventory page."""
    return {
        "item_count": InventoryItem.objects.count(),
        "low_stock_count": low_stock_items().count(),
        "open_job_count": ClientJob.objects.exclude(status="closed").count(),
        "transaction_count": InventoryTransaction.objects.count(),
    }
    