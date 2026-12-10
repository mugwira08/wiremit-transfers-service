# wiremit-transfers-service

A small transfers service built for the Wiremit Graduate Trainee practical.
Customers send USD to saved recipients. The fee is 3% of the amount, with a
minimum of USD 2.00. The customer pays amount + fee. Amounts must be between
USD 10 and USD 1,000.

Built with Python, FastAPI, SQLAlchemy and PostgreSQL, run with Docker.

## Where I focused

I focused on Backend (a validated API with tests) and Data (a
constrained schema and SQL queries). I am newer to programming, so I chose to
keep the service small, get every task working, and make sure I understand every
line.

## How to start the service

You need Docker Desktop running.

```
git clone <this repo's URL>
cd wiremit-transfers-service
cp .env.example .env        # on Windows PowerShell: Copy-Item .env.example .env
```

Open `.env` and set your own `POSTGRES_PASSWORD` (letters and numbers only).
Then:

```
docker compose up --build
```

The API runs at http://127.0.0.1:8000, and interactive docs are at
http://127.0.0.1:8000/docs. The database starts with `schema.sql`, which creates
the tables and sample data (4 customers, 5 recipients, 10 transfers).

To stop: press Ctrl + C, then `docker compose down`. If you change `schema.sql`,
run `docker compose down -v` first so the database is recreated.

## How to run the tests

```
python -m venv .venv
.venv\Scripts\Activate.ps1      # on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

Tests use an in-memory SQLite database, so they need no Docker. They run
automatically on every push through GitHub Actions.

## Endpoints

| Endpoint | What it does |
|---|---|
| `GET /health` | `{"status": "ok"}`, or 503 if the database can't be reached |
| `POST /transfers` | Creates a PENDING transfer (201), or 400 for invalid input |
| `GET /transfers/{id}` | Returns a transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer, or 409 if it isn't PENDING |
| `GET /customers/{id}/transfers` | Lists a customer's transfers, newest first, with optional `?status=` |

## SQL files

- `schema.sql`: tables, constraints, indexes and sample data (PostgreSQL).
- `queries.sql`: (a) PENDING transfers older than 1 hour, (b) totals and fees
  per customer this month, (c) customers who never sent a transfer.

## The fee bug fix

The original function had four problems: it used 0.3 instead of 0.03, it used
`==` (comparison) instead of `=` for the minimum fee, `round()` removed the
cents, and it used floats for money. The fixed version in `app/fee.py` uses
`Decimal`, applies the USD 2.00 minimum, and rounds to 2 decimal places.

## Assumptions

- An unknown customer, or a recipient that belongs to a different customer,
  returns 400 on `POST /transfers`, because the brief says invalid input is 400.
- Amounts with more than 2 decimal places are rejected.
- The `?status=` filter is case-insensitive. An unknown status returns 400.
- The database cannot check that a recipient belongs to the transfer's customer
  using simple foreign keys, so the API checks it.
- Query (b) counts transfers of every status for the current calendar month.
  Its results change over the month because the sample data uses dates relative
  to now.
- Local development without Docker uses SQLite. Docker uses PostgreSQL. The
  database is chosen with the `DATABASE_URL` environment variable.

## What is not finished / what I would do next

- Add database migrations (for example Alembic) instead of creating tables from
  code and `schema.sql`.
- Add authentication, so customers can only see their own transfers.
- Add an idempotency key on `POST /transfers`, so a retried request can't create
  a duplicate transfer.
- Add a way to move transfers from PENDING to PAID or FAILED (a payment
  provider integration).
- Run the API tests against PostgreSQL in CI, not only SQLite.
- Add pagination to the transfers list.
- Add a simple web page that uses the API.

## Notes

- No real passwords or customer data are committed. `.env` is git-ignored.