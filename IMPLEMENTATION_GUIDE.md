# Consulting Inventory: Django + SQLite Implementation Guide

This guide rebuilds the Tkinter inventory app as a Django web app that stores its data in SQLite. It has 31 steps, one per Trello card (see `TRELLO_CARDS.txt`). The card number appears in the header comment of every code file, so each file tells you which card it belongs to.

How to use it: do one card at a time. Create or copy the files listed for the card, run the verification command, and move the card to Done only when the "Done when" line is true. Every finished file is in the zip, so you can either type each file from the zip copy or copy it in directly and read through the comments.

Local commands are for Windows PowerShell. Server commands are for a PythonAnywhere Bash console. Replace `USERNAME` with your PythonAnywhere username.

## Finished Project Layout

```
inventory_web/
    manage.py                      Django's command runner
    requirements.txt               Card 01
    .gitignore                     Card 04
    README.md
    IMPLEMENTATION_GUIDE.md        this file
    TRELLO_CARDS.txt               task cards
    data/README.txt                put inventory.json here (not uploaded to Git)
    config/                        project settings package
        settings.py                Cards 03 and 27
        urls.py                    Card 17
        wsgi.py                    Card 29
    inventory/                     the app
        models.py                  Cards 05-07
        admin.py                   Card 08
        migrations/                created at Card 08
        services.py                Cards 09-15 (business rules)
        forms.py                   Cards 19, 21, 22
        views.py                   Cards 18-23
        urls.py                    Card 17
        templates/inventory/*.html Cards 16-23
        templates/registration/login.html   Card 16
        static/inventory/style.css Card 16
        management/commands/import_json.py  Card 24
        management/commands/backup_db.py    Card 31
        tests/                     Card 25 (one test class per card)
```

## How the Tkinter Pieces Map to Django

| Tkinter app | Django app |
|---|---|
| `InventoryItem`, `ClientJob`, `InventoryTransaction` classes | Django models in `inventory/models.py` (one SQLite table each) |
| `Inventory` class methods (receive, use, move, adjust) | Functions in `inventory/services.py` |
| `validation.py` | `to_quantity`, `required_text`, `check_job_open` in `services.py`, plus Django form validation |
| `storage.py` and `data/inventory.json` | Django ORM and `db.sqlite3` |
| Inventory, Client Jobs, and History tabs | Pages at `/`, `/jobs/`, and `/history/` |
| Dialog boxes | HTML forms in `forms.py` and `form.html` |
| `messagebox` | Django messages, shown at the top of each page |

## Phase 1: Project Setup

### Card 01: Create the project folder and virtualenv

```powershell
cd "C:\Users\nbliz\OneDrive\SDEV 220 python adv\SDEV220_project_files"
mkdir inventory_web
cd inventory_web
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Create `requirements.txt` (copy it from the zip), then install from it:

```powershell
python -m pip install -r requirements.txt
python -m django --version
```

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

Done when: the prompt starts with `(.venv)` and the Django version prints as 5.2 or newer.

### Card 02: Create the Django project and app

The dot at the end matters. It puts `manage.py` in the current folder instead of making an extra nested folder.

```powershell
django-admin startproject config .
python manage.py startapp inventory
```

Delete the generated `inventory/tests.py`, because the tests will live in a `tests/` folder instead.

Done when: `manage.py`, `config/`, and `inventory/` sit side by side in `inventory_web`.

### Card 03: Configure settings

Replace `config/settings.py` with the copy from the zip. The main changes are that `inventory` is added to `INSTALLED_APPS`, the database is SQLite at `db.sqlite3`, the time zone is `America/Indiana/Indianapolis`, `STATIC_ROOT` points to `staticfiles/`, and the login and logout pages are wired up. The secret key, debug flag, and allowed hosts are read from environment variables, which Card 27 uses on the server.

```powershell
python manage.py check
```

Done when: the output reads "System check identified no issues (0 silenced)."

### Card 04: Git repo and .gitignore

Copy `.gitignore` from the zip. It keeps the virtualenv, the database, your real data, and backups out of Git.

```powershell
git init
git add .
git commit -m "Card 04: Django project skeleton"
git status
```

Done when: `git status` says "nothing to commit" and `.venv` and `db.sqlite3` were not committed.

## Phase 2: Data Model

### Card 05: InventoryItem model

Copy `inventory/models.py` from the zip, then read the `InventoryItem` class. Fields: item_id (unique), name, category (part, tool, equipment), quantity (Decimal, never below 0), unit, location, serial_number, status, reorder_point, and notes. The `is_low_stock` property replaces the Tkinter low-stock check.

### Card 06: ClientJob model

In the same file, read `ClientJob`: job_id (unique), client_name, contact_name, contact_info, description, site_location, status (open, in progress, closed), and notes, plus the `is_closed` property.

### Card 07: InventoryTransaction model

Read `InventoryTransaction`. It links to an item and, optionally, a job. `on_delete=PROTECT` stops you from deleting an item or job that has history. It records the timestamp, action (opening balance, receive, use, move, adjust), quantity, from and to locations, notes, and `legacy_id` (the transaction ID from the JSON file). The newest records sort first.

### Card 08: Migrations and admin

Copy `inventory/admin.py`. Then create the tables and an admin login:

```powershell
python manage.py makemigrations inventory
python manage.py migrate
python manage.py createsuperuser
python manage.py test inventory.tests.test_models -v 2
```

To run these tests now, copy the whole `inventory/tests/` folder and `inventory/services.py` from the zip. The test helpers use `services.add_item` to create sample items, so `services.py` has to be there first. You study it in Phase 3.

Done when: `inventory/migrations/0001_initial.py` exists, the model tests pass, and you can log in at `http://127.0.0.1:8000/admin/` after `python manage.py runserver`.

## Phase 3: Business Rules (services.py)

All stock changes go through `inventory/services.py`, never directly through a form or the admin. Each operation runs inside `transaction.atomic()` and locks the item row, so the quantity change and its history record are saved together or not at all. Copy `services.py` from the zip and work through it one card at a time.

| Card | Function(s) | What it does | Verify with |
|---|---|---|---|
| 09 | `to_quantity`, `required_text`, `check_job_open` | Turns input into a Decimal, rejects blanks and negatives, and blocks closed jobs | `python manage.py test inventory.tests.test_services.ValidationHelperTests -v 2` |
| 10 | `add_item` | Saves a new item and writes an "opening balance" record | `...test_services.AddItemTests -v 2` |
| 11 | `receive` | Adds stock | `...test_services.ReceiveTests -v 2` |
| 12 | `use` | Removes stock for a job and refuses to go below zero | `...test_services.UseTests -v 2` |
| 13 | `move` | Changes the location of the whole record and rejects a blank or unchanged location | `...test_services.MoveTests -v 2` |
| 14 | `adjust` | Sets a counted quantity, requires a reason, and stores the difference | `...test_services.AdjustTests -v 2` |
| 15 | `close_job`, `low_stock_items`, `inventory_summary` | Closes a job once and builds the reports | `...test_services.ReportingTests -v 2` |

Done when (each card): that card's test class shows OK.

## Phase 4: Web Interface

Start the server whenever you want to look at a page:

```powershell
python manage.py runserver
```

### Card 16: Base template, CSS, and login

Copy `templates/inventory/base.html`, `templates/inventory/form.html`, `templates/registration/login.html`, and `static/inventory/style.css`. The base page has the navigation bar that replaces the Tkinter tabs. Logout is a POST form, which Django 5 and later require.

Verify: `python manage.py test inventory.tests.test_views.LoginTests -v 2`

### Card 17: URL routes

Copy `config/urls.py` and `inventory/urls.py`. The project URLs send `admin/` to the admin site, `accounts/` to Django's login and logout views, and everything else to the inventory app.

Verify: `python manage.py check`

### Card 18: Item list with search and filter

Copy `inventory/views.py` and `templates/inventory/item_list.html`. Read `item_list`. It filters by text search (`q`), category, status, and low stock, and it shows the summary counts.

### Card 19: Add and edit item forms

Copy `inventory/forms.py`. `ItemForm` creates an item and calls `services.add_item`. `ItemEditForm` leaves out quantity, location, and item ID on purpose, so those can only change through the actions, which keep history.

### Card 20: Item detail and history

Copy `templates/inventory/item_detail.html`. It shows one item, its action buttons, and its transaction history.

Verify Cards 18 to 20: `python manage.py test inventory.tests.test_views.ItemPageTests -v 2`

### Card 21: Action forms (receive, use, move, adjust)

Read `ReceiveForm`, `UseForm`, `MoveForm`, `AdjustForm`, and the `ACTION_FORMS` dictionary in `forms.py`, then the `item_action` view. One URL pattern (`items/<pk>/<action>/`) handles all four actions. Service errors such as overdrawing stock come back as form errors.

Verify: `python manage.py test inventory.tests.test_views.ActionPageTests -v 2`

### Card 22: Jobs pages

Copy `job_list.html` and `job_detail.html`. Read `JobForm` and the job views. Closing a job is a POST with a confirmation prompt.

Verify: `python manage.py test inventory.tests.test_views.JobPageTests -v 2`

### Card 23: History page

Copy `history.html` and read the `history` view. It shows the newest 300 transactions and can be filtered by text or by action.

Verify: `python manage.py test inventory.tests.test_views.HistoryPageTests -v 2`

Done when (Phase 4): you can log in, add an item, receive, use, move, and adjust it, add and close a job, and see every change on the History page.

## Phase 5: Data and Testing

### Card 24: Import the JSON data

Copy `inventory/management/` (both `__init__.py` files and `commands/import_json.py`). Copy your desktop app's `data/inventory.json` into this project's `data/` folder. The import only works on an empty database, so test it on a fresh one:

```powershell
Remove-Item db.sqlite3
python manage.py migrate
python manage.py import_json data\inventory.json --dry-run
python manage.py import_json data\inventory.json
python manage.py createsuperuser
python manage.py test inventory.tests.test_commands.ImportJsonTests -v 2
```

The command expects the desktop format: a top-level object with `items`, `jobs`, and `transactions` lists, using keys such as `item_id`, `name`, `quantity`, `location`, `job_id`, `client_name`, `action`, and `timestamp`. The action strings in your file must match the five actions listed in Card 07. If your file uses different spellings, the dry run reports the problem record, and you can either fix the spelling in a copy of the file or add the mapping to `import_json.py`.

Done when: the dry run and real import report the same counts, and the item quantities on the web page match the desktop app.

### Card 25: Full test suite

```powershell
python manage.py test inventory -v 2
```

Done when: you see `Ran 44 tests` and `OK`. That is the current count; it goes up if you add tests.

### Card 26: Manual test checklist

With `runserver` running, check each of these by hand: logging in and out, searching, the category, status, and low-stock filters, adding and editing an item, each of the four actions including an overdraw attempt (it should be refused), adding, editing, and closing a job, trying to use stock on a closed job (it should be refused), the History filters, and the read-only transaction list in the admin.

Done when: every check behaves as described.

## Phase 6: Deploy to PythonAnywhere

### Card 27: Production settings via environment variables

No code change is needed. `settings.py` already reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS`, and turns on secure cookies when debug is off. Generate a secret key for the server and save it somewhere private:

```powershell
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Done when: you have a new key saved, and it is not in any file that goes to Git.

### Card 28: Push to GitHub

Create an empty repository named `inventory_web` on GitHub, then:

```powershell
git add .
git commit -m "Django inventory app complete"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_NAME/inventory_web.git
git push -u origin main
```

Done when: GitHub shows `manage.py`, `config/`, `inventory/`, and `inventory/migrations/0001_initial.py`, and does not show `db.sqlite3`, `data/`, or `.venv/`.

### Card 29: PythonAnywhere deploy

In a PythonAnywhere Bash console:

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_NAME/inventory_web.git
cd inventory_web
python3.13 -m venv ~/.virtualenvs/inventory-venv
source ~/.virtualenvs/inventory-venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

Use any Python version from 3.10 to 3.13 that PythonAnywhere offers, and pick the same version on the Web tab.

On the Web tab, choose Add a new web app, then Manual configuration, then the same Python version. Set Source code to `/home/USERNAME/inventory_web` and Virtualenv to `/home/USERNAME/.virtualenvs/inventory-venv`. Open the WSGI configuration file link, delete everything in it, and paste:

```python
import os
import sys

PROJECT_DIR = "/home/USERNAME/inventory_web"   # folder that contains manage.py
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_SECRET_KEY"] = "PASTE-THE-KEY-FROM-CARD-27"
os.environ["DJANGO_DEBUG"] = "0"
os.environ["DJANGO_ALLOWED_HOSTS"] = "USERNAME.pythonanywhere.com"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Under Static files, add URL `/static/` with directory `/home/USERNAME/inventory_web/staticfiles`. Click Reload.

Done when: `https://USERNAME.pythonanywhere.com/` shows the styled login page.

If it shows "Something went wrong", open the error log link on the Web tab and read the last traceback:

| Error in log | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'config'` | `PROJECT_DIR` is wrong. It must be the folder that contains `manage.py`. |
| `No module named 'django'` | The virtualenv path on the Web tab is wrong, or Django is not installed in it. |
| `DisallowedHost` | `DJANGO_ALLOWED_HOSTS` does not exactly match `USERNAME.pythonanywhere.com`. |
| `no such table` | Run `python manage.py migrate` in the project folder with the venv active. |
| Page loads but has no styling | Static mapping is wrong or `collectstatic` was not run. |

### Card 30: Import data on the server and go live

Upload `inventory.json` on the Files tab to `/home/USERNAME/inventory_web/data/`. The import refuses a database that already has items, and only the superuser exists at this point, so it will run:

```bash
cd ~/inventory_web
source ~/.virtualenvs/inventory-venv/bin/activate
python manage.py import_json data/inventory.json --dry-run
python manage.py import_json data/inventory.json
```

Done when: the live site's item list and History page match the desktop app.

### Card 31: Backups

```bash
python manage.py backup_db
ls backups
```

This writes a safe copy, such as `backups/inventory_2026-11-29_1333.sqlite3`, using SQLite's backup feature, so it is safe even while the site is running. Download a copy from the Files tab now and then. For automatic backups, add a daily Scheduled Task on PythonAnywhere:

```bash
cd /home/USERNAME/inventory_web && /home/USERNAME/.virtualenvs/inventory-venv/bin/python manage.py backup_db
```

To restore, stop the web app, copy a backup over `db.sqlite3`, and click Reload.

Verify: `python manage.py test inventory.tests.test_commands.BackupTests -v 2`

Done when: a backup file exists and the scheduled task is listed.

## Updating the Live Site Later

```bash
cd ~/inventory_web && git pull
source ~/.virtualenvs/inventory-venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Then click Reload on the Web tab.
