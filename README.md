# Consulting Inventory (Django + SQLite)

Web version of the SDEV 220 Tkinter inventory app. Items, client jobs, and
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

Full instructions: IMPLEMENTATION_GUIDE.md.  Task cards: TRELLO_CARDS.txt.
