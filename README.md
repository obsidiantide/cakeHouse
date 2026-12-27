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

## API validation
- `POST /api/cart` expects `{"product_id": <int>, "quantity": <int>}`. Unknown products return `404`;
  a non-integer or non-positive quantity, or more than is in stock, returns `400`. A single cart line is capped at 99.
- `PUT /api/cart` replaces the cart with a `{product_id: quantity}` object. Unknown products and invalid
  quantities are dropped silently.
- `POST /api/orders` requires non-empty `address` (max 255 chars) and `phone` (max 50 chars).
  On a validation error the response is `400` with a `fields` object describing each problem.

## Running tests
```
pip install pytest
python -m pytest
```
Tests use an in-memory SQLite database, so `sweetcrumb.db` is never touched.
