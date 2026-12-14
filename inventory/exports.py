# ======================================================================
# File:     exports.py
# Author:   N Blizard with AI assistance
# Purpose:  Builds the CSV and JSON downloads for items, jobs and history.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/exports.py
# ======================================================================

"""
inventory/exports.py - Build a CSV or JSON download of the database.

build_export() returns (file_bytes, content_type, file_name). The view in
views.py only has to wrap that in an HTTP response.
"""

import csv
import io
import json
import zipfile

# timezone.localtime converts stored times to the local time zone for display.
from django.utils import timezone

from .models import ClientJob, InventoryItem, InventoryTransaction


# Each table function below returns (columns, rows): the column names in
# order, and a list of dictionaries, one per record.

# Items: every column is read straight from the model by name.
def _items():
    columns = ["item_id", "name", "category", "quantity", "unit", "location",
               "serial_number", "status", "reorder_point", "notes"]
    rows = [{c: getattr(item, c) for c in columns} for item in InventoryItem.objects.all()]
    return columns, rows


# Jobs: same approach as items.
def _jobs():
    columns = ["job_id", "client_name", "contact_name", "contact_info",
               "description", "site_location", "status", "notes"]
    rows = [{c: getattr(job, c) for c in columns} for job in ClientJob.objects.all()]
    return columns, rows


# History: items and jobs are written as their readable IDs, not database
# numbers, so the file can be restored into a different database.
def _history():
    columns = ["timestamp", "item_id", "job_id", "action", "quantity",
               "from_location", "to_location", "notes", "legacy_id"]
    rows = []
    # select_related fetches each row's item and job in the same query,
    # which avoids one extra database lookup per row.
    qs = InventoryTransaction.objects.select_related("item", "job")
    for t in qs:
        rows.append({
            # Local time as text, such as 2026-12-14T13:24:00, down to the second.
            "timestamp": timezone.localtime(t.timestamp).isoformat(timespec="seconds"),
            "item_id": t.item.item_id,
            # A transaction may have no job, so the cell is left empty then.
            "job_id": t.job.job_id if t.job else "",
            "action": t.action,
            "quantity": t.quantity,
            "from_location": t.from_location,
            "to_location": t.to_location,
            "notes": t.notes,
            # ID from the older system, kept so imported records can be traced.
            "legacy_id": t.legacy_id,
        })
    return columns, rows


# name used in the web address -> function that returns (columns, rows)
TABLES = {"items": _items, "jobs": _jobs, "history": _history}
# (value, label) pairs for the drop-downs on the Export page.
DATA_CHOICES = [("all", "Everything"), ("items", "Inventory items"),
                ("jobs", "Client jobs"), ("history", "History")]
FORMAT_CHOICES = [("csv", "CSV"), ("json", "JSON")]


# Turn one table into CSV text and return it as bytes.
def _csv_bytes(columns, rows):
    buffer = io.StringIO()                            # in-memory text file
    writer = csv.DictWriter(buffer, fieldnames=columns)
    writer.writeheader()                              # first line: column names
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")      # BOM so Excel reads it correctly


def build_export(data="all", fmt="csv"):
    """Return (content_bytes, content_type, file_name). Raises ValueError if bad."""
    # Check both choices first, so a hand-edited address can't request anything unexpected.
    if data != "all" and data not in TABLES:
        raise ValueError(f"Unknown data set: {data}")
    if fmt not in ("csv", "json"):
        raise ValueError(f"Unknown format: {fmt}")

    # Build only the tables that were asked for.
    names = list(TABLES) if data == "all" else [data]
    tables = {name: TABLES[name]() for name in names}   # name -> (columns, rows)
    # Time stamp for the file name, e.g. 2026-12-14_13-24-00.
    stamp = timezone.localtime().strftime("%Y-%m-%d_%H-%M-%S")
    base = f"inventory_{data}_{stamp}"

    # JSON: one file with a section per table.
    if fmt == "json":
        payload = {name: rows for name, (columns, rows) in tables.items()}
        text = json.dumps(payload, indent=2, default=str)   # Decimals become text
        return text.encode("utf-8"), "application/json", f"{base}.json"

    # CSV for a single table: one plain CSV file.
    if len(names) == 1:
        columns, rows = tables[names[0]]
        return _csv_bytes(columns, rows), "text/csv; charset=utf-8", f"{base}.csv"

    # "Everything" as CSV: one CSV per table, bundled in a ZIP.
    buffer = io.BytesIO()                               # in-memory binary file
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, (columns, rows) in tables.items():
            archive.writestr(f"{name}_{stamp}.csv", _csv_bytes(columns, rows))
    return buffer.getvalue(), "application/zip", f"{base}.zip"