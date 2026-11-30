"""
Automated tests.   Card 25

Run everything:          python manage.py test inventory -v 2
Run one file:            python manage.py test inventory.tests.test_services -v 2
Run one card's tests:    python manage.py test inventory.tests.test_services.ReceiveTests -v 2

Django creates a temporary test database for each run and deletes it
afterward, so your real db.sqlite3 is never touched.
"""
