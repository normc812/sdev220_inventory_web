# Rewritten using README Guide for the SDEV 220 Final Project 18dec

````markdown
# Project Title
BTSllc Consulting Inventory is a web application for a one-person consulting business. 

## Description

It keeps track of parts, tools, and equipment; the client jobs they are used on; and a permanent history of every stock change. It replaces the earlier Tkinter desktop program. The three desktop tabs (Inventory, Client Jobs, History) are three pages in a web browser, and the data is stored in an SQLite database instead of a JSON file.

## Requirements

Python 3.12 or newer for Django
python -m pip install -r requirements.txt
Django>=5.2,<7.0  *was created with django 6.1.3)
Git (to clone rep normc812/sdev220_inventory_web)

## Setup

Open a terminal in the folder that contains this README.

```powershell
git clone https://github.com/normc812/sdev220_inventory_web.git
cd sdev220_inventory_web
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser  (create your own name and password, email optional)
python manage.py test inventory   (runs 95 unittests to confirm clone ok)
python manage.py runserver

## How to run

```powershell
Open http://127.0.0.1:8000/ and log in with your superuser name and password 
if not already activated, activate the venv with .\.venv\Scripts\Activate.ps1 instead.
If PowerShell blocks that script, use Command Prompt.
For Reference see: docs/BTSllc Inventory Local Setup and Testing Guide.md

Expected output:

you should see a splash screen first for 6 seconds and then login screen
Once logged in you will see an empty database with the BTSllc logo and navigation bar
[BTSllc logo]
+--------------------------------------------------------------------------------------------------+
| Consulting Inventory_Web App | Inventory | Client Jobs | History | Help | Admin | Restore |        |
|                                         [Everything v] [CSV v] [Export]   [Log out username]     |
+--------------------------------------------------------------------------------------------------+

nonadmin user will not see the admin and restore buttons

## How to use

Step-by-step instructions for cloning this repository, installing dependencies, running the test suite, and starting the app on local host are in [docs/BTSllc-Inventory-Local-Setup-and-Testing-Guide.md](docs/BTSllc-Inventory-Local-Setup-and-Testing-Guide.md).

Test database is in sample_data\inventory_test.json.  use the "restore" button in inventory_web app to 
restore it and replace an empty database or existing database on your local server

sample_data\inventory_test.json

## How to use the web version

The "production" version is on https://normcb812.pythonanywhere.com/  
Use "admin_user" and "admin_password" for access.

## Project structure

```text
sdev220_inventory_web/
├── manage.py                  Django command-line entry point
├── requirements.txt           Python packages (Django)
├── locations.txt              Allowed locations for the drop-downs (one per line)
├── README.md                  This file
├── .gitignore
│
├── config/                    Project settings
│   ├── __init__.py
│   ├── settings.py            Settings for local use and PythonAnywhere
│   ├── urls.py                Top-level URL routes
│   ├── wsgi.py                Entry point for PythonAnywhere
│   └── asgi.py
│
├── inventory/                 The inventory app
│   ├── __init__.py
│   ├── admin.py               Admin site setup
│   ├── apps.py
│   ├── models.py              Items, client jobs, transaction history
│   ├── forms.py               Add/edit and stock-action forms
│   ├── views.py               Page logic
│   ├── services.py            Stock actions: Receive, Use, Move, Adjust
│   ├── exports.py             CSV and JSON export
│   ├── importer.py            Restore from a backup file
│   ├── urls.py                App URL routes
│   │
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   │
│   ├── management/commands/   Custom manage.py commands
│   │   ├── __init__.py
│   │   ├── backup_db.py       Copy the SQLite database to backups/
│   │   └── import_json.py     Load data from the old desktop app
│   │
│   ├── templates/
│   │   ├── inventory/
│   │   │   ├── base.html      Shared layout: logo, navigation bar, messages
│   │   │   ├── form.html      Shared add/edit form
│   │   │   ├── item_list.html
│   │   │   ├── item_detail.html
│   │   │   ├── job_list.html
│   │   │   ├── job_detail.html
│   │   │   ├── history.html
│   │   │   ├── import.html    Restore page
│   │   │   └── help.html
│   │   └── registration/
│   │       └── login.html     Login page with splash screen
│   │
│   ├── static/inventory/
│   │   ├── style.css          Site-wide styles
│   │   └── img/
│   │       └── btsllc_logo2.jpg
│   │
│   └── tests/                 Automated tests (python manage.py test inventory)
│       ├── __init__.py
│       ├── helpers.py
│       ├── test_commands.py
│       ├── test_export.py
│       ├── test_forms.py
│       ├── test_import.py
│       ├── test_models.py
│       ├── test_services.py
│       └── test_views.py
│
├── sample_data/
│   └── inventory_test.json    Sample database for the Restore page
│
└── docs/                      User manual, quick reference, setup guide, Trello exports
```

Created on your PC but not stored in GitHub (per gitignore):

```text
├── .venv/                     Python virtual environment
├── db.sqlite3                 The database
├── backups/                   Safety copies made before each restore
└── staticfiles/               Created by collectstatic on the server
```

## Required file paths

All paths are relative to the project root, the folder that contains `manage.py`. The app builds them from that folder, so the project can be cloned or moved anywhere.

| Path                                            | Used for                                       | Notes                                                   |
|-------------------------------------------------|------------------------------------------------|---------------------------------------------------------|
| manage.py                                       | Every command (runserver, migrate, test)       | Run commands from this folder                           |
| config/settings.py                              | Django settings                                | Reads secret key, debug, allowed hosts from environment |
| config/wsgi.py                                  | PythonAnywhere entry point                     | WSGI_APPLICATION = config.wsgi.application              |
| requirements.txt                                | pip install -r requirements.txt                | Django 5.2 up to, but not including, 7.0                |
| locations.txt                                   | Location drop-downs (Add item, Move)           | Must sit beside manage.py; if missing, forms can't save |
| db.sqlite3                                      | The database                                   | Created by python manage.py migrate                     |
| inventory/migrations/0001_initial.py            | migrate                                        | Builds the tables                                       |
| inventory/templates/inventory/base.html         | Every page                                     | Shared layout and navigation bar                        |
| inventory/templates/registration/login.html     | Login page                                     | Django's login view requires this exact path            |
| inventory/static/inventory/style.css            | Site styling, splash screen                    |                                                         |
| inventory/static/inventory/img/btsllc_logo2.jpg | Logo, splash screen, tab icon                  |                                                         |
| backups/                                        | Safety copies before restore; backup_db output | Created automatically; not in GitHub                    |
| staticfiles/                                    | Live site static files                         | Filled by collectstatic; map /static/ to it             |

## Student information

- Name: Norm C Blizard
- Course: SDEV 220
- Date: 18Dec26
````

