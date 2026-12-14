# ======================================================================
# File:     forms.py
# Author:   N Blizard with AI assistance
# Purpose:  Web forms for items, stock actions, jobs and restore, with their
#           validation.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/forms.py
# ======================================================================

"""
inventory/forms.py - Web forms.   Implemented Trello Cards 19, 21, 22

Forms replaced the Tkinter entry boxes and dialogs. Learned that a Django form:
  1. draws the HTML input boxes,
  2. converts what the user typed into Python values,
  3. shows an error next to any box that is wrong.

ModelForm builds the inputs automatically from a model's fields.
Plain Form is used for the stock actions, which are not a single model.
The business rules themselves stay in services.py.
"""

from decimal import Decimal

from django import forms
from django.conf import settings

from .models import ClientJob, InventoryItem


# ---------------------------------------------------------------------------
# Locations drop-down (read from locations.txt)
# ---------------------------------------------------------------------------

def load_locations():
    """
    Read locations.txt and return a list of location names.
    One name per line; blank lines and lines starting with # are skipped;
    duplicates are removed. The file is re-read every time a form is shown,
    so edits in Notepad appear after a page refresh.
    """
    path = settings.LOCATIONS_FILE
    try:
        try:
            text = path.read_text(encoding="utf-8-sig")   # handles Notepad's BOM
        except UnicodeDecodeError:
            text = path.read_text(encoding="cp1252")      # older "ANSI" files
    except FileNotFoundError:
        return []

    names, seen = [], set()
    for line in text.splitlines():
        name = line.strip()
        if not name or name.startswith("#"):
            continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        names.append(name)
    return names


def location_choices():
    """Choices for the drop-down: a blank first entry, then each location."""
    return [("", "-- choose a location --")] + [(n, n) for n in load_locations()]


class LocationField(forms.ChoiceField):
    """A drop-down whose choices come from locations.txt (looked up each time)."""

    def __init__(self, **kwargs):
        kwargs.setdefault("help_text", "Choices come from locations.txt")
        super().__init__(choices=location_choices, **kwargs)


def _notes_field(label="Notes", required=False):
    """A small two-line text box used on several forms."""
    return forms.CharField(label=label, required=required,
                           widget=forms.Textarea(attrs={"rows": 2}))


def _job_field():
    """Drop-down of jobs that are not closed. Choosing one is optional."""
    return forms.ModelChoiceField(
        queryset=ClientJob.objects.exclude(status="closed"),
        required=False,
        label="Client job (optional)",
        empty_label="-- no job --",
    )
def _reorder_field():
    """Reorder point as a whole number, 0 or more (0 = no warning)."""
    return forms.IntegerField(
        label="Reorder point", min_value=0, initial=0,
        help_text="Whole number, 0 or more. Warn when quantity falls to this level. 0 = no warning.",
    )
    
def _clean_unique_item_id(raw_value, instance=None):  # added helper function to avoid code duplication
    """Trim the Item ID and reject blanks and case-insensitive duplicates."""
    item_id = (raw_value or "").strip()
    if not item_id:
        raise forms.ValidationError("Item ID cannot be blank.")
    clash = InventoryItem.objects.filter(item_id__iexact=item_id)
    if instance is not None and instance.pk:
        clash = clash.exclude(pk=instance.pk)   # allow an item to keep its own ID
    if clash.exists():
        raise forms.ValidationError(f"Item ID {item_id} already exists.")
    return item_id

# ---------------------------------------------------------------------------
# Card 19 - Item forms
# ---------------------------------------------------------------------------

class ItemForm(forms.ModelForm):
    """Add a NEW item. Quantity here is the starting (opening) quantity."""

    location = LocationField(label="Location")

    quantity = forms.IntegerField(
        label="Opening quantity", min_value=1,
        help_text="Whole number, 1 or more",
    )
    reorder_point = _reorder_field()

    class Meta:
        model = InventoryItem
        fields = ["item_id", "name", "category", "quantity", "unit", "location",
                  "serial_number", "status", "reorder_point", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}

    def clean_item_id(self):
        return _clean_unique_item_id(self.cleaned_data["item_id"], self.instance)
        
class ItemEditForm(forms.ModelForm):
    """
    Edit descriptive details of an EXISTING item, including its Item ID.

    Quantity and location are deliberately left out: they may only change
    through Receive / Use / Move / Adjust so that history stays complete.
    History links use the hidden database id, so changing Item ID is safe.
    """

    reorder_point = _reorder_field()

    class Meta:
        model = InventoryItem
        fields = ["item_id", "name", "category", "unit", "serial_number",
                  "status", "reorder_point", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The database stores 5.00; show 5 so the whole-number box accepts it.
        value = self.initial.get("reorder_point")
        if value is not None and value == int(value):
            self.initial["reorder_point"] = int(value)

    def clean_item_id(self):
        return _clean_unique_item_id(self.cleaned_data["item_id"], self.instance)
    
# ---------------------------------------------------------------------------
# Card 21 - Stock action forms
# ---------------------------------------------------------------------------

class ReceiveForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, help_text="Whole number, 1 or more")
    notes = _notes_field()


class UseForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, help_text="Whole number, 1 or more")
    job = _job_field()
    notes = _notes_field()


class AdjustForm(forms.Form):
    counted_quantity = forms.IntegerField(
        min_value=0, label="Counted quantity",
        help_text="Whole number, 0 or more",
    )
    reason = _notes_field(label="Reason", required=True)


class MoveForm(forms.Form):
    new_location = LocationField(label="New location")
    job = _job_field()
    notes = _notes_field()




# Maps the action word in the web address to its form.
# /items/5/receive/ -> ReceiveForm, /items/5/use/ -> UseForm, etc.
ACTION_FORMS = {
    "receive": ReceiveForm,
    "use": UseForm,
    "move": MoveForm,
    "adjust": AdjustForm,
}


# ---------------------------------------------------------------------------
# Card 22 - Job form
# ---------------------------------------------------------------------------

class JobForm(forms.ModelForm):
    class Meta:
        model = ClientJob
        fields = ["job_id", "client_name", "contact_name", "contact_info",
                  "description", "site_location", "status", "notes"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_job_id(self):
        return self.cleaned_data["job_id"].strip()
# ---------------------------------------------------------------------------
# Restore from backup  (new functionality in Card 22)
# ---------------------------------------------------------------------------

MAX_UPLOAD_BYTES = 5 * 1024 * 1024      # refuse backup files over 5 MB


class RestoreForm(forms.Form):
    file = forms.FileField(label="Backup file (.json, or .zip of CSVs)")
    confirm = forms.BooleanField(
        label="I understand this will permanently replace ALL current items, "
              "jobs and history with the contents of this file.")

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if upload.size > MAX_UPLOAD_BYTES:
            raise forms.ValidationError("That file is larger than 5 MB.")
        return upload    
