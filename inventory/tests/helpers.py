# ======================================================================
# File:     helpers.py
# Author:   N Blizard with AI assistance
# Purpose:  Shared helper code that creates sample data for the tests.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/tests/helpers.py
# ======================================================================

"""Shared sample data for the tests."""

from decimal import Decimal

from inventory import services
from inventory.models import ClientJob, InventoryItem


def make_part(item_id="P-001", quantity="10", reorder_point="5", location="Shop"):
    """Create a bulk part through services.add_item (records opening balance)."""
    return services.add_item(InventoryItem(
        item_id=item_id, name="RJ45 connector", category="part",
        quantity=Decimal(quantity), unit="each", location=location,
        reorder_point=Decimal(reorder_point),
    ))


def make_tool(item_id="T-001", location="Shop"):
    return services.add_item(InventoryItem(
        item_id=item_id, name="Digital multimeter", category="tool",
        quantity=Decimal("1"), location=location, serial_number="SN-778",
    ))


def make_job(job_id="JOB-101", status="open"):
    return ClientJob.objects.create(job_id=job_id, client_name="Acme Co.",
                                    description="Network install", status=status)
