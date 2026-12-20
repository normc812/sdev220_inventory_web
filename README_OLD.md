# BTSllc Consulting Inventory (Django + SQLite)

Web version of the inventory app. Items, client jobs, and
transaction history are stored in SQLite (`db.sqlite3`) through Django models.

Quick start (Windows PowerShell, inside this folder):

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python manage.py makemigrations inventory
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py test inventory -v 2
    python manage.py runserver

Then open http://127.0.0.1:8000/ and log in.  
for test, use "admin_user" and "admin_password"
or clone the repo and create your own superuser as admin

More documentation and user guide are found in docs subdirectory

Step-by-step instructions for cloning this repository, installing dependencies, running the test suite, and starting the app on local host are in [docs/BTSllc-Inventory-Local-Setup-and-Testing-Guide.md](docs/BTSllc-Inventory-Local-Setup-and-Testing-Guide.md).

test database is in sample_data\inventory_test.json.  use the "restore" button in inventory_web app to 
restore it and replace an empty database or existing database on your local server

the "production" version is on https://normcb812.pythonanywhere.com/  
use "admin_user" and "admin_password" for access.