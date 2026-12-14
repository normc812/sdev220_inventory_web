# ======================================================================
# File:     importer.py
# Author:   N Blizard with AI assistance
# Purpose:  Reads backup files (.json or .zip of CSVs) and restores the
#           data.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/importer.py
# ======================================================================

"""
inventory/importer.py - Restore the database from an exported backup.

read_backup()       turns an uploaded .json or .zip into plain Python lists
save_safety_copy()  writes the CURRENT data to the backups folder first
restore()           replaces all items, jobs and history, all-or-nothing
"""

import csv
import io
import json
import zipfile
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.exceptions import ValidationError
# transaction.atomic makes a block all-or-nothing in the database.
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

# exports is used to build the safety copy in the same format as a normal export.
from . import exports
from .models import ClientJob, InventoryItem, InventoryTransaction

# The three tables every full backup must contain.
TABLE_NAMES = ("items", "jobs", "history")
MAX_MEMBER_BYTES = 20 * 1024 * 1024       # guard against oversized ZIP contents
# Hint added to error messages so the user knows which backup to choose.
NEED_FULL = ("Use a full backup: the .json from Export > Everything, or the "
             ".zip from Export > Everything with CSV.")


class RestoreError(Exception):
    """A problem with the backup file; the message is shown to the user."""


# ---------------------------------------------------------------------------
# Reading the uploaded file
# ---------------------------------------------------------------------------

# Turn the uploaded bytes into text. "utf-8-sig" also removes the byte-order
# mark that exports add for Excel.
def _decode(raw):
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise RestoreError("The file is not UTF-8 text.") from None


# Each table must be a list of records (dictionaries); anything else is rejected.
def _check_rows(name, rows):
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise RestoreError(f"'{name}' in the backup is not a list of records.")
    return rows


def read_backup(filename, raw):
    """Return {"items": [...], "jobs": [...], "history": [...]} of dicts."""
    lower = filename.lower()

    # JSON backup: one file holding all three tables.
    if lower.endswith(".json"):
        try:
            data = json.loads(_decode(raw))
        except ValueError:
            raise RestoreError("That file is not valid JSON.") from None
        if not isinstance(data, dict) or any(n not in data for n in TABLE_NAMES):
            raise RestoreError("The JSON must contain items, jobs and history. " + NEED_FULL)
        return {n: _check_rows(n, data[n]) for n in TABLE_NAMES}

    # ZIP backup: one CSV file per table, named like items_<time stamp>.csv.
    if lower.endswith(".zip"):
        try:
            archive = zipfile.ZipFile(io.BytesIO(raw))
        except zipfile.BadZipFile:
            raise RestoreError("That file is not a valid ZIP.") from None
        tables = {}
        for name in TABLE_NAMES:
            # Find the first CSV in the ZIP whose file name starts with "<table>_".
            member = next((i for i in archive.infolist()
                           if PurePosixPath(i.filename).name.startswith(f"{name}_")
                           and i.filename.lower().endswith(".csv")), None)
            if member is None:
                raise RestoreError(f"The ZIP has no {name}_*.csv file. " + NEED_FULL)
            if member.file_size > MAX_MEMBER_BYTES:
                raise RestoreError(f"{member.filename} is too large.")
            text = _decode(archive.read(member))
            # DictReader turns each CSV row into a dictionary keyed by column name.
            tables[name] = list(csv.DictReader(io.StringIO(text)))
        return tables

    raise RestoreError("Choose a .json or .zip file made by the Export button. " + NEED_FULL)


# ---------------------------------------------------------------------------
# Safety copy
# ---------------------------------------------------------------------------

def save_safety_copy():
    """Write the current data as JSON into BACKUP_DIR and return the path."""
    content, _, name = exports.build_export("all", "json")
    folder = Path(settings.BACKUP_DIR)
    folder.mkdir(parents=True, exist_ok=True)           # create the folder if needed
    path = folder / f"before_restore_{name}"
    path.write_bytes(content)
    return path


# ---------------------------------------------------------------------------
# Restoring
# ---------------------------------------------------------------------------

# The helpers below read one cell of a backup row. They work for both JSON
# values and CSV text.

# Text cell: a missing or null value becomes an empty string.
def _text(row, key):
    value = row.get(key)
    return "" if value is None else str(value)


# Number cell: blank becomes 0; anything that isn't a number is reported with its column.
def _number(row, key):
    raw = row.get(key)
    if raw is None or str(raw).strip() == "":
        return Decimal("0")
    try:
        return Decimal(str(raw).strip())
    except InvalidOperation:
        raise RestoreError(f"'{raw}' is not a number in column {key}") from None


# Date/time cell: parse the text, and treat a time with no time zone as local time.
def _timestamp(row):
    raw = _text(row, "timestamp").strip()
    try:
        value = parse_datetime(raw)
    except ValueError:
        value = None
    if value is None:
        raise RestoreError(f"'{raw}' is not a valid date/time")
    return timezone.make_aware(value) if timezone.is_naive(value) else value


@contextmanager
def _row(table, number):
    """Add 'items row 3:' to any error so you can find the bad line."""
    try:
        yield
    except RestoreError as error:
        raise RestoreError(f"{table} row {number}: {error}") from None
    except ValidationError as error:
        # Model errors can be per-field (a dictionary) or a plain list of messages.
        if hasattr(error, "error_dict"):
            detail = "; ".join(f"{k}: {' '.join(v)}" for k, v in error.message_dict.items())
        else:
            detail = "; ".join(error.messages)
        raise RestoreError(f"{table} row {number}: {detail}") from None
    except IntegrityError:
        raise RestoreError(f"{table} row {number}: duplicate or invalid data") from None


def restore(tables):
    """
    Delete all items, jobs and history, then load the backup.
    Runs in ONE transaction: if anything is wrong, nothing changes.
    Returns {"items": n, "jobs": n, "history": n}.
    """
    with transaction.atomic():
        # Delete everything first; the order matters because history protects
        # the items and jobs it refers to.
        InventoryTransaction.objects.all().delete()    # history first (it protects items/jobs)
        ClientJob.objects.all().delete()
        InventoryItem.objects.all().delete()

        # Look-up tables: item ID -> item, job ID -> job, used to link history rows.
        items, jobs = {}, {}

        # Items: build each one, check it with the model's rules, then save it.
        # Blank category, unit or status fall back to the usual defaults.
        for n, row in enumerate(tables["items"], start=1):
            with _row("items", n):
                item = InventoryItem(
                    item_id=_text(row, "item_id").strip(),
                    name=_text(row, "name"),
                    category=_text(row, "category") or "part",
                    quantity=_number(row, "quantity"),
                    unit=_text(row, "unit") or "each",
                    location=_text(row, "location"),
                    serial_number=_text(row, "serial_number"),
                    status=_text(row, "status") or "available",
                    reorder_point=_number(row, "reorder_point"),
                    notes=_text(row, "notes"),
                )
                item.full_clean()
                item.save()
                items[item.item_id] = item

        # Jobs: same approach as items.
        for n, row in enumerate(tables["jobs"], start=1):
            with _row("jobs", n):
                job = ClientJob(
                    job_id=_text(row, "job_id").strip(),
                    client_name=_text(row, "client_name"),
                    contact_name=_text(row, "contact_name"),
                    contact_info=_text(row, "contact_info"),
                    description=_text(row, "description"),
                    site_location=_text(row, "site_location"),
                    status=_text(row, "status") or "open",
                    notes=_text(row, "notes"),
                )
                job.full_clean()
                job.save()
                jobs[job.job_id] = job

        # History: loaded last, because each row must point to an item (and
        # sometimes a job) that has just been restored above.
        for n, row in enumerate(tables["history"], start=1):
            with _row("history", n):
                item = items.get(_text(row, "item_id").strip())
                if item is None:
                    raise RestoreError(f"unknown item_id '{_text(row, 'item_id')}'")
                job_id = _text(row, "job_id").strip()
                job = jobs.get(job_id) if job_id else None     # no job is allowed
                if job_id and job is None:
                    raise RestoreError(f"unknown job_id '{job_id}'")
                txn = InventoryTransaction(
                    item=item, job=job, timestamp=_timestamp(row),
                    action=_text(row, "action"), quantity=_number(row, "quantity"),
                    from_location=_text(row, "from_location"),
                    to_location=_text(row, "to_location"),
                    notes=_text(row, "notes"), legacy_id=_text(row, "legacy_id"),
                )
                txn.full_clean()
                txn.save()

    # Row counts, shown to the user as the result of the restore.
    return {"items": len(tables["items"]), "jobs": len(tables["jobs"]),
            "history": len(tables["history"])}