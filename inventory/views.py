# ======================================================================
# File:     views.py
# Author:   N Blizard with AI assistance
# Purpose:  Page logic: lists, details, forms, stock actions, history,
#           export and restore.
# Date:     12/14/26
# GitHub:   https://github.com/normc812/sdev220_inventory_web/blob/main/inventory/views.py
# ======================================================================

"""
inventory/views.py - Page handlers.   Implemented Trello Cards 18-23

This "view" is a function that receives a web request and returns a page.
Together these replaced the Tkinter InventoryApp class:

    Tkinter                         Web
    -------------------------------------------------------------
    Inventory tab                   item_list      /
    Add Item dialog                 item_add       /items/add/
    Selected row details            item_detail    /items/<pk>/
    Edit details                    item_edit      /items/<pk>/edit/
    Receive/Consume/Move/Adjust     item_action    /items/<pk>/<action>/
    Client Jobs tab                 job_list       /jobs/
    Add Job dialog                  job_add        /jobs/add/
    Job details                     job_detail     /jobs/<pk>/
    Close Job button                job_close      /jobs/<pk>/close/
    History tab                     history        /history/

Pattern used by every form page:
    GET  request -> show an empty form
    POST request -> check the form; if OK, do the work and redirect;
                    if not, show the form again with error messages.

@login_required decorator on every view means visitors must log in first.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import exports, importer, services
from .forms import ACTION_FORMS, ItemEditForm, ItemForm, JobForm, RestoreForm
from .models import ClientJob, InventoryItem, InventoryTransaction


def item_detail_url(item):
    """Web address of an item's page; used for Cancel links."""
    return reverse("item_detail", args=[item.pk])


# ---------------------------------------------------------------------------
# Card 18 - Inventory list with search and filters
# ---------------------------------------------------------------------------

@login_required
def item_list(request):
    # request.GET holds the values in the address bar after "?",
    # e.g. /?q=rj45&category=part&low=1
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    low_only = request.GET.get("low") == "1"

    items = InventoryItem.objects.all()
    if q:
        # Q objects combine conditions with | (OR).
        items = items.filter(
            Q(item_id__icontains=q) | Q(name__icontains=q) |
            Q(location__icontains=q) | Q(serial_number__icontains=q)
        )
    if category:
        items = items.filter(category=category)
    if status:
        items = items.filter(status=status)
    if low_only:
        items = items.filter(pk__in=services.low_stock_items())

    return render(request, "inventory/item_list.html", {
        "items": items,
        "q": q, "category": category, "status": status, "low_only": low_only,
        "categories": InventoryItem.CATEGORY_CHOICES,
        "statuses": InventoryItem.STATUS_CHOICES,
        "summary": services.inventory_summary(),
    })


# ---------------------------------------------------------------------------
# Card 19 - Add and edit items
# ---------------------------------------------------------------------------

@login_required
def item_add(request):
    # request.POST or None: filled form on submit, empty form on first visit.
    form = ItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            # commit=False builds the object without saving, so services.py
            # can save it AND record the opening balance together.
            item = services.add_item(form.save(commit=False))
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Added {item}.")
            return redirect("item_detail", pk=item.pk)
    return render(request, "inventory/form.html", {"form": form, "title": "Add item"})


@login_required
def item_edit(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)    # shows "Not found" if bad pk
    form = ItemEditForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Updated {item}.")
        return redirect("item_detail", pk=item.pk)
    return render(request, "inventory/form.html", {
        "form": form, "title": f"Edit {item}", "cancel_url": item_detail_url(item),
    })


# ---------------------------------------------------------------------------
# Card 20 - Item detail and history
# ---------------------------------------------------------------------------

@login_required
def item_detail(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)
    # select_related fetches each linked job in the same query (faster).
    history = item.transactions.select_related("job")
    return render(request, "inventory/item_detail.html", {"item": item, "history": history})


# ---------------------------------------------------------------------------
# Card 21 - Receive / Use / Move / Adjust
# ---------------------------------------------------------------------------

@login_required
def item_action(request, pk, action):
    item = get_object_or_404(InventoryItem, pk=pk)
    form_class = ACTION_FORMS.get(action)
    if form_class is None:
        raise Http404("Unknown action")

    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            if action == "receive":
                services.receive(item, data["quantity"], data["notes"])
            elif action == "use":
                services.use(item, data["quantity"], data["job"], data["notes"])
            elif action == "move":
                services.move(item, data["new_location"], data["job"], data["notes"])
            elif action == "adjust":
                services.adjust(item, data["counted_quantity"], data["reason"])
        except ValidationError as error:
            # Business-rule failure (e.g. not enough stock): show on the form.
            form.add_error(None, error)
        else:
            messages.success(request, f"{action.title()} recorded for {item.item_id}.")
            return redirect("item_detail", pk=item.pk)

    return render(request, "inventory/form.html", {
        "form": form,
        "title": f"{action.title()}: {item}",
        "item": item,
        "cancel_url": item_detail_url(item),
    })


# ---------------------------------------------------------------------------
# Card 22 - Client jobs
# ---------------------------------------------------------------------------

@login_required
def job_list(request):
    status = request.GET.get("status", "")
    jobs = ClientJob.objects.all()
    if status:
        jobs = jobs.filter(status=status)
    return render(request, "inventory/job_list.html", {
        "jobs": jobs, "status": status, "statuses": ClientJob.STATUS_CHOICES,
    })


@login_required
def job_add(request):
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = form.save()
        messages.success(request, f"Added job {job}.")
        return redirect("job_detail", pk=job.pk)
    return render(request, "inventory/form.html", {"form": form, "title": "Add client job"})


@login_required
def job_edit(request, pk):
    job = get_object_or_404(ClientJob, pk=pk)
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Updated job {job}.")
        return redirect("job_detail", pk=job.pk)
    return render(request, "inventory/form.html", {"form": form, "title": f"Edit {job}"})


@login_required
def job_detail(request, pk):
    job = get_object_or_404(ClientJob, pk=pk)
    history = job.transactions.select_related("item")
    return render(request, "inventory/job_detail.html", {"job": job, "history": history})


@login_required
@require_POST            # closing changes data, so only allow a form POST
def job_close(request, pk):
    job = get_object_or_404(ClientJob, pk=pk)
    try:
        services.close_job(job)
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, f"Closed job {job.job_id}.")
    return redirect("job_detail", pk=job.pk)


# ---------------------------------------------------------------------------
# Card 23 - History
# ---------------------------------------------------------------------------

HISTORY_LIMIT = 300      # only newest rows shown on the History page


@login_required
def history(request): # read two filters from the address bar and show the newest HISTORY_LIMIT rows that match
    action = request.GET.get("action", "")
    q = request.GET.get("q", "").strip()
    rows = InventoryTransaction.objects.select_related("item", "job")
    if action:
        rows = rows.filter(action=action)
    if q:   # match any of the four text fields (case-insensitive, partial match)
        rows = rows.filter(
            Q(item__item_id__icontains=q) | Q(item__name__icontains=q) |
            Q(job__job_id__icontains=q) | Q(notes__icontains=q)
        )
    return render(request, "inventory/history.html", {
        "rows": rows[:HISTORY_LIMIT],
        "action": action, "q": q,
        "actions": InventoryTransaction.ACTION_CHOICES,
        "limit": HISTORY_LIMIT,
    })
# ---------------------------------------------------------------------------
# Export - download the data as CSV or JSON
# ---------------------------------------------------------------------------

@login_required
def export_data(request):
    # /export/?data=items&format=csv  (data: all, items, jobs, history)
    data = request.GET.get("data", "all")
    fmt = request.GET.get("format", "csv")
    try:
        content, content_type, file_name = exports.build_export(data, fmt)
    except ValueError:
        return HttpResponseBadRequest("Unknown export choice.")
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{file_name}"'
    return response
# ---------------------------------------------------------------------------
# Restore - replace all data from an exported backup (admin only)
# ---------------------------------------------------------------------------

@login_required
def import_data(request):
    if not request.user.is_staff:
        raise PermissionDenied                      # shows a 403 page
    form = RestoreForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["file"]
        try:
            tables = importer.read_backup(upload.name, upload.read())
            safety_copy = importer.save_safety_copy()
            counts = importer.restore(tables)
        except importer.RestoreError as error:
            form.add_error(None, str(error))
        else:
            messages.success(
                request,
                f"Restored {counts['items']} items, {counts['jobs']} jobs and "
                f"{counts['history']} history rows. Your previous data was saved to "
                f"{safety_copy.name}.")
            return redirect("item_list")
    return render(request, "inventory/import.html", {"form": form})

# ---------------------------------------------------------------------------
# Help - quick reference for each part of the site
# ---------------------------------------------------------------------------

@login_required
def help_page(request):
    return render(request, "inventory/help.html")
