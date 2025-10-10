# SweetCrumb Bakery (Flask)

## Features
- User registration/login (Flask-Login, Flask-WTF)
- Product catalog with search and categories
- Cart (session-based), checkout, orders with status
- Admin panel (Flask-Admin) to manage products, categories, users, orders
- REST API endpoints for products, cart, orders

## Tech
- Flask 3, SQLAlchemy, SQLite (default), Bootstrap 5

## Setup
1. Create virtual environment
```
# PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# CMD
python -m venv .venv
.\.venv\Scripts\activate.bat
```
2. Install dependencies
```
pip install -r requirements.txt
```
3. Run app
```
set FLASK_APP=run.py
flask run
```
4. Create an admin user (optional)
```
flask create-admin
```

## Environment
- To use PostgreSQL set `DATABASE_URL` env var.
- Set `SECRET_KEY` for production.

## Admin Panel
- Visit `/admin` after logging in as a user with `is_admin=True`.
