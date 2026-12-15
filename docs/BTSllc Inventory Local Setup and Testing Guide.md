# BTSllc Inventory Web: Clone, Install, and Test on Your Own Computer - NOTE: AI GENERATED

This guide takes the `sdev220_inventory_web` project from GitHub and gets it running and tested on a Windows computer using PowerShell. Each command sits on its own line so you can paste it straight in.

Repository: [github.com/normc812/sdev220_inventory_web](https://github.com/normc812/sdev220_inventory_web)

## Before You Start

You need three tools already on the computer. Check each one in PowerShell. If a command prints a version number, that tool is ready.

| Tool | Check command | Needed version | Where to get it |
|---|---|---|---|
| Python | `py --version` | 3.10 or newer (tested on 3.14) | [python.org/downloads](https://www.python.org/downloads/) |
| Git | `git --version` | Any recent version | [git-scm.com](https://git-scm.com/download/win) |
| pip | `py -m pip --version` | Comes with Python | Installed with Python |

When you install Python, tick the box for "Add python.exe to PATH" on the first screen of the installer. Without it, PowerShell cannot find Python, the same way a tool you leave in the truck is no help at the bench.

---

## Step 1: Clone the Repository

Cloning copies the whole project, plus its full commit history, from GitHub to your computer. This is hauling the engine home. Pick a parent folder first, such as your Documents folder, then clone into it.

```
cd $HOME\Documents
```

```
git clone https://github.com/normc812/sdev220_inventory_web.git
```

```
cd sdev220_inventory_web
```

You are now inside the project folder. Every command after this point must run from here. If you close PowerShell and come back later, `cd` back into this folder first.

---

## Step 2: Create and Turn On a Virtual Environment

A virtual environment is a private Python setup that belongs only to this project. Packages you install here do not mix with other folders.

Create the environment (this makes a hidden `.venv` folder):

```
py -m venv .venv
```

Turn it on:

```
.\.venv\Scripts\Activate.ps1
```

When it is on, your PowerShell prompt starts with `(.venv)`. 

If PowerShell refuses with a message about scripts being disabled on this system, allow local scripts for your user account one time, then run the activate command again:

```
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## Step 3: Install the Dependencies

The project lists the packages it needs in `requirements.txt`. Right now that is just Django, any version from 5.2 up to but not including 7.0. First update pip itself, then install from the list.

```
python -m pip install --upgrade pip
```

```
python -m pip install -r requirements.txt
```

Confirm Django went in:

```
python -m django --version
```

You should see a version such as `6.1.4`.

---

## Step 4: Build the Database

Django stores items, jobs, and transaction history in a SQLite file named `db.sqlite3`. The migration files in `inventory/migrations` describe the tables, and the `migrate` command builds them. 
```
python manage.py migrate
```

You will see a list of lines ending in `OK`. A new `db.sqlite3` file now sits in the project folder.

Create an admin login for yourself so you can sign in to the app later. Django asks for a username, an optional email, and a password typed twice. The password does not show on screen as you type, which is normal.

```
python manage.py createsuperuser
```

---

## Step 5: Run the Tests

The tests live in the `inventory/tests` folder, and Django runs them against a temporary test database that it builds and then throws away. I built the tests using unittest in nonverbose mode.

Run all of them with detailed output:

```
python manage.py test inventory -v 2
```

Each test prints its name followed by `ok`. The last lines should read like this:

```
Ran 95 tests in 4.512s

OK
Destroying test database for alias 'default'...
```

The exact time will differ. What matters is the count (95 as of December 13, 2026) and the word `OK`. If any test fails, the output says `FAILED` and shows which test broke and on which line.


## Step 6: Start the App on Local Host

Run Django's built-in development server on your own computer only. 

```
python manage.py runserver
```

Open a web browser and go to:

```
http://127.0.0.1:8000/
```

Log in with the superuser account you made in Step 4. To stop the server, click in the PowerShell window and press Ctrl+C.

The project's settings default to safe local values, so you do not need to set any environment variables for local use. `DEBUG` is on, and only `127.0.0.1` and `localhost` are allowed. The `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` variables only matter on the PythonAnywhere server.

---

Note: a test database can be imported in from the cloned repository.  I named it "sample_data\inventory_test.json" above the "locations.txt" file for storage locations.

## Troubleshooting

| What you see | What it means | Fix |
|---|---|---|
| `py` or `python` is not recognized | Python is not on PATH | Rerun the Python installer, choose Modify, and tick "Add Python to environment variables" |
| `git` is not recognized | Git is not installed | Install Git for Windows, then close and reopen PowerShell |
| Scripts are disabled on this system | PowerShell blocks the activate script | Run the `Set-ExecutionPolicy` command in Step 2 |
| No module named django | The virtual environment is not on | Run `.\.venv\Scripts\Activate.ps1` and check for `(.venv)` |
| no such table | Migrations have not run | Run `python manage.py migrate` |
| That port is already in use | Another server is still running | Press Ctrl+C in the other window, or run `python manage.py runserver 8001` and use port 8001 |
| fatal: destination path already exists | The project was cloned before | Skip Step 1 and `cd` into the existing folder |

---

## One-Page Checklist

| Done | Step | Command |
|---|---|---|
| [ ] | Go to Documents | `cd $HOME\Documents` |
| [ ] | Clone | `git clone https://github.com/normc812/sdev220_inventory_web.git` |
| [ ] | Enter folder | `cd sdev220_inventory_web` |
| [ ] | Create environment | `py -m venv .venv` |
| [ ] | Turn it on | `.\.venv\Scripts\Activate.ps1` |
| [ ] | Update pip | `python -m pip install --upgrade pip` |
| [ ] | Install packages | `python -m pip install -r requirements.txt` |
| [ ] | Build database | `python manage.py migrate` |
| [ ] | Make admin login | `python manage.py createsuperuser` |
| [ ] | Run tests (expect 95, OK) | `python manage.py test inventory -v 2` |
| [ ] | Start server | `python manage.py runserver` |
| [ ] | Open browser | `http://127.0.0.1:8000/` |
