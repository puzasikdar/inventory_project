# Inventory & Sales Management System

A full stack web app for managing products and recording sales, built with Django, Bootstrap, and JavaScript.

## Features

- Login with two roles: **Admin** (full control) and **Staff** (view products, record sales)
- Product management with categories, search, and live search suggestions
- Sales with multiple items: stock reduces automatically and overselling is blocked (database transactions)
- Low-stock alerts and a dashboard with a 7-day revenue chart (Chart.js)

## Tech stack

Python, Django, SQLite, HTML, CSS, JavaScript, Bootstrap, Chart.js

## Run locally

```bash
git clone https://github.com/puzasikdar/inventory_project.git
cd inventory_project
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000

## What I learned

Designing related models, role-based access, atomic stock updates, and connecting a JavaScript frontend to Django JSON endpoints.
