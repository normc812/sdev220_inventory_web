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

from .models import ClientJob, InventoryItem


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


# ---------------------------------------------------------------------------
# Card 19 - Item forms
# ---------------------------------------------------------------------------

class ItemForm(forms.ModelForm):
    """Add a NEW item. Quantity here is the starting (opening) quantity."""

    class Meta:
        model = InventoryItem
        fields = ["item_id", "name", "category", "quantity", "unit", "location",
                  "serial_number", "status", "reorder_point", "notes"]
        labels = {"quantity": "Opening quantity"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}

    def clean_item_id(self):
        # Trim spaces so "P-001 " and "P-001" are treated as the same ID.
        return self.cleaned_data["item_id"].strip()


class ItemEditForm(forms.ModelForm):
    """
    Edit descriptive details of an EXISTING item.

    Quantity and location are deliberately left out: they may only change
    through Receive / Use / Move / Adjust so that history stays complete.
    Item ID is left out so history links never break.
    """

    class Meta:
        model = InventoryItem
        fields = ["name", "category", "unit", "serial_number", "status",
                  "reorder_point", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}


# ---------------------------------------------------------------------------
# Card 21 - Stock action forms
# ---------------------------------------------------------------------------

class ReceiveForm(forms.Form):
    quantity = forms.DecimalField(min_value=Decimal("0.01"), max_digits=10, decimal_places=2)
    notes = _notes_field()


class UseForm(forms.Form):
    quantity = forms.DecimalField(min_value=Decimal("0.01"), max_digits=10, decimal_places=2)
    job = _job_field()
    notes = _notes_field()


class MoveForm(forms.Form):
    new_location = forms.CharField(max_length=100)
    job = _job_field()
    notes = _notes_field()


class AdjustForm(forms.Form):
    counted_quantity = forms.DecimalField(min_value=Decimal("0"), max_digits=10,
                                          decimal_places=2, label="Counted quantity")
    reason = _notes_field(label="Reason", required=True)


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
