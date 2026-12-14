# ======================================================================
# File:     admin.py
# Author:   N Blizard with AI assistance
# Purpose:  Registers items, jobs and history in the Django admin site.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/admin.py
# ======================================================================

"""
inventory/admin.py - Django admin screens.   Card 08

The admin at /admin/ is a free back-office view of every table: useful
for looking things up and fixing typos.

Transactions are READ-ONLY here on purpose. History should only be created
by services.py, never typed in or edited by hand.
"""

from django.contrib import admin

from .models import ClientJob, InventoryItem, InventoryTransaction


# @admin.register adds the model to the admin site. Each model may be
# registered only once in the whole project; registering it twice stops the
# server with "AlreadyRegistered".
@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    # Columns shown in the list of items.
    list_display = ("item_id", "name", "category", "quantity", "unit", "location", "status")
    # Filter boxes down the right-hand side of the list.
    list_filter = ("category", "status", "location")
    # Fields the search box looks in.
    search_fields = ("item_id", "name", "serial_number")
    # Quantity and location change only through the app's stock actions.
    readonly_fields = ("quantity", "location")

    def get_readonly_fields(self, request, obj=None):
        # obj is None when a NEW item is being added, and is the item when editing.
        # When ADDING an item in admin allow a starting location; quantity
        # stays 0 (use the web app's Add Item page for opening stock).
        return ("quantity",) if obj is None else self.readonly_fields


@admin.register(ClientJob)
class ClientJobAdmin(admin.ModelAdmin):
    list_display = ("job_id", "client_name", "status", "site_location")
    list_filter = ("status",)               # the trailing comma makes it a one-item tuple
    search_fields = ("job_id", "client_name", "description")


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "action", "item", "quantity", "from_location", "to_location", "job")
    list_filter = ("action",)
    # "item__item_id" follows the link to the item and searches its Item ID.
    search_fields = ("item__item_id", "item__name", "job__job_id", "notes")

    # Make history read-only in the admin.
    # Returning False hides the "Add" button and blocks adding by web address.
    def has_add_permission(self, request):
        return False

    # Returning False shows each record as view-only.
    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        # Only superusers may delete history (e.g. to remove a test item).
        return request.user.is_superuser