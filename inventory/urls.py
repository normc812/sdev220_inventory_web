# ======================================================================
# File:     urls.py
# Author:   N Blizard with AI assistance
# Purpose:  Web address routes for the inventory pages and stock actions.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/urls.py
# ======================================================================

"""
inventory/urls.py - Web addresses for the inventory app.   Card 17

<int:pk> captures a number from the address and passes it to the view as
`pk` (the item's or job's hidden database id).
name="..." lets templates build links with {% url 'item_detail' item.pk %}
instead of typing addresses by hand.

Order matters: "items/<pk>/edit/" is listed BEFORE "items/<pk>/<action>/"
so the word "edit" is not mistaken for a stock action.
"""

from django.urls import path

from . import views

urlpatterns = [
    # Inventory tab
    path("", views.item_list, name="item_list"),
    path("items/add/", views.item_add, name="item_add"),
    path("items/<int:pk>/", views.item_detail, name="item_detail"),
    path("items/<int:pk>/edit/", views.item_edit, name="item_edit"),
    path("items/<int:pk>/<str:action>/", views.item_action, name="item_action"),

    # Client Jobs tab
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/add/", views.job_add, name="job_add"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
    path("jobs/<int:pk>/edit/", views.job_edit, name="job_edit"),
    path("jobs/<int:pk>/close/", views.job_close, name="job_close"),

    # History tab
    path("history/", views.history, name="history"),

    # Export and import data as CSV / JSON files in case sqlite database is lost or corrupted.
    path("export/", views.export_data, name="export_data"),
    path("import/", views.import_data, name="import_data"),
    
        # Help / quick reference
    path("help/", views.help_page, name="help"),
]    
