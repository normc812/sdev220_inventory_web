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

from django.utils import timezone

from .models import ClientJob, InventoryItem, InventoryTransaction


def _items():
    columns = ["item_id", "name", "category", "quantity", "unit", "location",
               "serial_number", "status", "reorder_point", "notes"]
    rows = [{c: getattr(item, c) for c in columns} for item in InventoryItem.objects.all()]
    return columns, rows


def _jobs():
    columns = ["job_id", "client_name", "contact_name", "contact_info",
               "description", "site_location", "status", "notes"]
    rows = [{c: getattr(job, c) for c in columns} for job in ClientJob.objects.all()]
    return columns, rows


def _history():
    columns = ["timestamp", "item_id", "job_id", "action", "quantity",
               "from_location", "to_location", "notes", "legacy_id"]
    rows = []
    qs = InventoryTransaction.objects.select_related("item", "job")
    for t in qs:
        rows.append({
            "timestamp": timezone.localtime(t.timestamp).isoformat(timespec="seconds"),
            "item_id": t.item.item_id,
            "job_id": t.job.job_id if t.job else "",
            "action": t.action,
            "quantity": t.quantity,
            "from_location": t.from_location,
            "to_location": t.to_location,
            "notes": t.notes,
            "legacy_id": t.legacy_id,
        })
    return columns, rows


# name used in the web address -> function that returns (columns, rows)
TABLES = {"items": _items, "jobs": _jobs, "history": _history}
DATA_CHOICES = [("all", "Everything"), ("items", "Inventory items"),
                ("jobs", "Client jobs"), ("history", "History")]
FORMAT_CHOICES = [("csv", "CSV"), ("json", "JSON")]


def _csv_bytes(columns, rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")      # BOM so Excel reads it correctly


def build_export(data="all", fmt="csv"):
    """Return (content_bytes, content_type, file_name). Raises ValueError if bad."""
    if data != "all" and data not in TABLES:
        raise ValueError(f"Unknown data set: {data}")
    if fmt not in ("csv", "json"):
        raise ValueError(f"Unknown format: {fmt}")

    names = list(TABLES) if data == "all" else [data]
    tables = {name: TABLES[name]() for name in names}   # name -> (columns, rows)
    stamp = timezone.localtime().strftime("%Y-%m-%d_%H-%M-%S")
    base = f"inventory_{data}_{stamp}"

    if fmt == "json":
        payload = {name: rows for name, (columns, rows) in tables.items()}
        text = json.dumps(payload, indent=2, default=str)   # Decimals become text
        return text.encode("utf-8"), "application/json", f"{base}.json"

    if len(names) == 1:
        columns, rows = tables[names[0]]
        return _csv_bytes(columns, rows), "text/csv; charset=utf-8", f"{base}.csv"

    # "Everything" as CSV: one CSV per table, bundled in a ZIP.
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, (columns, rows) in tables.items():
            archive.writestr(f"{name}_{stamp}.csv", _csv_bytes(columns, rows))
    return buffer.getvalue(), "application/zip", f"{base}.zip"
