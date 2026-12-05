# E-Commerce REST API (Django + DRF)

![CI](../../actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Django](https://img.shields.io/badge/django-5.x-green)

A backend for an online store built with **Django REST Framework**. It covers
JWT authentication, a product catalog with filtering and search, and an order
system that handles stock correctly when several people buy at once.

## Features

- **JWT auth**: register, log in, refresh tokens, `GET /me` (SimpleJWT)
- **Catalog**: categories and products with slugs, pagination, filtering by price, category and stock, full-text search and ordering
- **Role-based access**: anyone can browse, only staff can change the catalog, customers only see their own orders
- **Orders**:
  - stock is reserved inside a database transaction with `SELECT ... FOR UPDATE`, so two buyers can't both get the last item
  - the price is copied onto each order line when the order is placed, so later price changes don't rewrite old orders
  - status changes follow a fixed path (`pending → paid → shipped → delivered`, and cancelling puts the stock back)
- **Business logic in a service layer** (`apps/orders/services.py`), kept apart from the views
- **OpenAPI 3 docs** with Swagger UI (drf-spectacular)
- **Production setup**: Docker, PostgreSQL, Gunicorn, config from environment variables, rate limiting
- **CI**: GitHub Actions runs ruff, a missing-migrations check and the pytest suite against PostgreSQL

## Tech stack

Python 3.12 · Django 5 · Django REST Framework · SimpleJWT · django-filter · drf-spectacular · PostgreSQL · Docker · pytest

## Project structure

```
config/            settings, root URLs, WSGI/ASGI
apps/accounts/     registration, JWT endpoints, current user
apps/catalog/      Category & Product models, filters, permissions, seed command
apps/orders/       Order & OrderItem models, service layer, status workflow
tests/             pytest-django test suite
```

## Getting started

### With Docker

```bash
docker compose up --build
docker compose exec web python manage.py seed   # demo data + admin/admin12345
```

### Locally (SQLite)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open **http://localhost:8000/api/docs/** for the interactive API docs.

## API overview

| Method | Endpoint | Who | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | public | Create an account |
| POST | `/api/auth/token/` | public | Get access and refresh tokens |
| POST | `/api/auth/token/refresh/` | public | Refresh an access token |
| GET | `/api/auth/me/` | user | Current user |
| GET | `/api/products/?search=&category=&min_price=&max_price=&in_stock=&ordering=` | public | List products |
| POST/PUT/PATCH/DELETE | `/api/products/{slug}/` | staff | Manage products |
| GET | `/api/categories/` | public | Categories with product counts |
| POST | `/api/orders/` | user | Place an order |
| GET | `/api/orders/` | user | Your orders (staff see all) |
| POST | `/api/orders/{id}/cancel/` | owner | Cancel an order and restore stock |
| PATCH | `/api/orders/{id}/status/` | staff | Move an order to its next status |

### Example

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin12345"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -X POST localhost:8000/api/orders/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"shipping_address":"1 Main St","items":[{"product_id":1,"quantity":2}]}'
```

## Running tests

```bash
pytest
```

The tests cover auth, permissions, filtering, stock reservation, price snapshots, cancellation and the status workflow.
