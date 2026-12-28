# Country-Wise Product Catalogue

A product catalogue for three countries (Ghana, Kenya, Uganda) with a **maker–checker** workflow:

- **Super Admin** manages one master product catalogue.
- **Country Admins** request changes for their own country: make a product available or unavailable, or change its pack sizes.
- **Nothing goes live until the Super Admin approves.**

A public page shows each country's range.

![Public catalogue](docs/screenshots/01-public-ghana.png)

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router |
| Backend | FastAPI, SQLAlchemy 2, Pydantic 2, Alembic |
| Database | PostgreSQL 16 |
| Auth | JWT bearer tokens, bcrypt password hashes, role checks on every endpoint |
| Tests | pytest (53 API tests on a real Postgres), Playwright (browser end-to-end) |
| Tooling | Docker Compose, GitHub Actions CI |

---

## Contents
1. [Quick start (Docker)](#1-quick-start-docker)
2. [Local development setup](#2-local-development-setup)
3. [Seed data](#3-seed-data)
4. [Environment variables](#4-environment-variables)
5. [Logins](#5-logins)
6. [How it works](#6-how-it-works)
7. [Database schema](#7-database-schema)
8. [API](#8-api)
9. [Tests](#9-tests)
10. [Screenshots](#10-screenshots)
11. [Assumptions](#11-assumptions)
12. [Not done / known limitations](#12-not-done--known-limitations)
13. [Project structure](#13-project-structure)

---

## 1. Quick start (Docker)

Requirements: Docker with Compose.

```bash
docker compose up -d --build
```

| What | URL |
|---|---|
| Web app | http://localhost:5174 |
| API | http://localhost:8010 |
| API docs (Swagger) | http://localhost:8010/docs |
| PostgreSQL | `localhost:5544` (user / password / db: `catalogue`) |

When the API container starts, it runs the migrations (`alembic upgrade head`), then the seed, then the server. To go back to clean demo data at any time:

```bash
docker exec catalogue_api python -m scripts.seed --reset
```

## 2. Local development setup

Requirements: Python 3.12, Node 20+, and PostgreSQL 16. Postgres can come from Docker: `docker compose up -d db`.

**Backend** (http://localhost:8010)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then set JWT_SECRET (see section 4)
alembic upgrade head              # create the tables
python -m scripts.seed            # load the seed data
uvicorn app.main:app --reload --port 8010
```

**Frontend** (http://localhost:5174)

```bash
cd frontend
npm install
cp .env.example .env              # VITE_API_URL=http://localhost:8010
npm run dev
```

## 3. Seed data

`python -m scripts.seed` loads exactly the data in the brief:

- **Countries:** Ghana, Kenya and Uganda.
- **Pack sizes:** 200 g, 450 g, 1 kg, 25 kg and 50 kg.
- **Users:** the 4 users below.
- **Products:** the 4 products, with their categories, subcategories and master pack sizes.

It is **idempotent**: it looks rows up by their natural key (email, SKU, code) and adds only what is missing. Running it twice changes nothing. `--reset` wipes every table first; it is meant for the demo database only.

The brief doesn't specify a starting availability for each country, so the seed sets up a varied one. This gives every screen something to show:

| | Basmati Rice | IR 64 Rice | Turmeric Powder | Red Chilli Powder |
|---|---|---|---|---|
| **Ghana** | 1 kg, 25 kg | 25 kg, 50 kg | 200 g, 450 g | 200 g, 450 g |
| **Kenya** | 1 kg | – | 200 g, 450 g | – |
| **Uganda** | – | 50 kg | – | 200 g |

## 4. Environment variables

Backend: `backend/.env`, see [`backend/.env.example`](backend/.env.example).

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `DATABASE_URL` | yes | – | SQLAlchemy URL, e.g. `postgresql+psycopg://catalogue:catalogue@localhost:5544/catalogue` |
| `JWT_SECRET` | yes | – | Token signing key. **At least 32 characters**; the app refuses to start otherwise. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `JWT_EXPIRE_MINUTES` | no | `480` | Token lifetime |
| `CORS_ORIGINS` | no | `http://localhost:5174` | Comma-separated frontend origins |
| `SEED_PASSWORD` | no | `Password@123` | Password given to the seeded users |
| `BCRYPT_ROUNDS` | no | `12` | bcrypt cost (the tests use 4 for speed) |
| `TEST_DATABASE_URL` | tests only | `…/catalogue_test` | Separate database that the tests **wipe** |

Frontend: `frontend/.env`, see [`frontend/.env.example`](frontend/.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8010` | Where the API is |

## 5. Logins

Every user's password is **`Password@123`**. The sign-in page also has one-click buttons that fill in each demo account.

| Role | Email | Sees |
|---|---|---|
| Super Admin | `superadmin@example.com` | All countries |
| Country Admin | `ghana.admin@example.com` | Ghana only |
| Country Admin | `kenya.admin@example.com` | Kenya only |
| Country Admin | `uganda.admin@example.com` | Uganda only |

### Try the whole flow in 2 minutes
1. **Public page** (http://localhost:5174): switch between Ghana, Kenya and Uganda. Kenya shows 2 products.
2. **Sign in as `kenya.admin@example.com`.** In *Kenya catalogue*, find **IR 64 Rice** and click **Request to sell**. Keep only **25 kg**, add a note, and send it. The row now shows *pending review*. The public Kenya page is **unchanged**.
3. On **Turmeric Powder**, click **Make unavailable** and send it.
4. **Sign out, then sign in as `superadmin@example.com`.** *Review requests* shows 2 pending. Open IR 64 Rice: it shows Kenya's catalogue **now** and **if approved**. **Approve** it.
5. Open the Turmeric request, write a remark, and **Reject** it.
6. The public Kenya page now lists IR 64 Rice (25 kg). Turmeric is still there.
7. **Sign in as Kenya again.** *My requests* shows one Approved and one Rejected, with the Super Admin's remark.

## 6. How it works

### Roles and access control
Every endpoint checks the role **on the server**. The UI hides pages too, but that is only for convenience.

- **Role checks** (`app/api/deps.py`): the `SuperAdmin` and `CountryAdmin` dependencies reject the wrong role with **403**.
- **Country scope:**
  - A Country Admin is held to their own country by `scoped_country_id()`. Asking for another country with `?country_id=…` returns **403**; it is not silently widened.
  - A Country Admin who opens another country's request gets **404**, which doesn't even confirm that the request exists.
  - When a Country Admin submits a request, the **country comes from their account, never from the request body**.
- **Super Admin and requests:** the Super Admin cannot submit requests. So a maker can never approve their own change.

### One product record, many countries
Countries never get a copy of a product.

- `products` holds the master data: name, SKU, category, description, master pack sizes and status.
- A thin country layer sits on top of it:
  - `product_countries` holds Available or Unavailable, per product and country.
  - `country_pack_sizes` holds the sizes that country sells.
- A product with no row for a country is simply *Unavailable* there.

### Maker–checker (`app/services/requests.py`)
- **Only `approve()` writes to the country layer.** Submitting and rejecting never touch it, so a pending or rejected request cannot change what's live.
- **At most one pending request per product per country.** The partial unique index `uq_change_requests_one_pending` enforces this, so two contradictory requests (activate and deactivate) can't both be waiting.
- **A request is decided exactly once.**
  - `approve` and `reject` lock the row with `SELECT … FOR UPDATE` and refuse anything that is no longer pending (**409**).
  - A test fires 4 simultaneous approvals: exactly 1 succeeds and 3 get 409.
- **Approval re-checks the data as it is now.**
  - If the product was deleted after the request was sent, approval is refused.
  - If the product's master pack sizes changed so the request no longer fits, approval is refused too.
- **Audit trail:**
  - `request_events` records who submitted, approved or rejected each request, when, and their remark.
  - `applied_changes` stores a before/after snapshot of what each approval changed.
- **Request rules:**

  | Request | Rule |
  |---|---|
  | Activate when already available | **409** |
  | Deactivate when already unavailable | **409** |
  | Change pack sizes to the current set | **409** |
  | Pack sizes the product isn't made in | **422** |

### Public page
A product is shown for a country only if it **is not deleted**, its master status is **Active**, and it is **Available in that country**. It is shown with **that country's** pack sizes.

### Product management (Super Admin)
- **SKU:**
  - Saved in capitals and unique among products that aren't deleted (a partial unique index), so a deleted product's SKU can be reused.
  - A duplicate returns **409**, and the form shows the error on the SKU field.
- **Subcategory:** optional. A composite foreign key makes sure it belongs to the product's category.
- **Removing a master pack size** removes it from every country (foreign key `ON DELETE CASCADE`). It is refused (**409**) if a country that sells the product would be left with no size at all.
- **Delete is soft** (`deleted_at`):
  - The product leaves every list and the public page, but its request history stays.
  - Any pending requests for it are closed as Rejected, with a remark the Country Admin can read.

### Validation
- **Frontend:** mirrors the API rules for immediate feedback.
- **Backend:** Pydantic validates every request. Errors come back as `{"detail": "...", "errors": {"field": "message"}}`, so the UI can show them on the right field.
- **Database:** constraints are the last line of defence. If one fires, the API answers **409** instead of a 500.

## 7. Database schema

- **Migration:** [`backend/alembic/versions/0001_initial_schema.py`](backend/alembic/versions/0001_initial_schema.py)
- **Same schema as plain SQL:** [`docs/schema.sql`](docs/schema.sql), generated with `alembic upgrade head --sql`
- **Diagram as an image:** [`docs/er-diagram.png`](docs/er-diagram.png)

```mermaid
erDiagram
    countries ||--o{ users : "country admin of"
    countries ||--o{ product_countries : has
    categories ||--o{ subcategories : has
    categories ||--o{ products : has
    subcategories |o--o{ products : "optional"
    products ||--o{ product_pack_sizes : "master sizes"
    pack_sizes ||--o{ product_pack_sizes : has
    products ||--o{ product_countries : "per country"
    product_countries ||--o{ country_pack_sizes : "sizes sold"
    product_pack_sizes ||--o{ country_pack_sizes : "must be a master size"
    products ||--o{ change_requests : has
    countries ||--o{ change_requests : has
    users ||--o{ change_requests : "requested / reviewed by"
    change_requests ||--o{ change_request_pack_sizes : "requested sizes"
    change_requests ||--o{ request_events : "audit trail"

    users {
        int id PK
        string email UK
        string role
        int country_id FK "NULL for super admin"
        bool is_active
    }
    countries {
        int id PK
        string code UK
        string name UK
    }
    pack_sizes {
        int id PK
        string label UK
        int grams UK
    }
    categories {
        int id PK
        string name UK
    }
    subcategories {
        int id PK
        int category_id FK
        string name
    }
    products {
        int id PK
        string name
        string sku "unique while not deleted"
        int category_id FK
        int subcategory_id FK
        string status
        timestamptz deleted_at
    }
    product_pack_sizes {
        int product_id PK
        int pack_size_id PK
    }
    product_countries {
        int product_id PK
        int country_id PK
        bool is_available
    }
    country_pack_sizes {
        int product_id PK
        int country_id PK
        int pack_size_id PK
    }
    change_requests {
        int id PK
        int product_id FK
        int country_id FK
        string type
        string status
        text note
        text review_remark
        int requested_by_id FK
        int reviewed_by_id FK
        jsonb applied_changes
    }
    change_request_pack_sizes {
        int request_id PK
        int pack_size_id PK
    }
    request_events {
        int id PK
        int request_id FK
        string action
        int actor_id FK
        text remark
    }
```

**Constraints worth pointing out**

| Constraint | What it guarantees |
|---|---|
| `fk_country_pack_sizes_master_pack_size`: `(product_id, pack_size_id)` → `product_pack_sizes` | A country can only sell sizes the product is made in. The database enforces it, not just the code. |
| `fk_products_subcategory_in_category`: `(subcategory_id, category_id)` → `subcategories(id, category_id)` | A product's subcategory belongs to its category |
| `uq_products_sku_live` (partial unique, `WHERE deleted_at IS NULL`) | SKU is unique among live products and reusable after a delete |
| `uq_change_requests_one_pending` (partial unique, `WHERE status = 'pending'`) | One pending request per product per country |
| `ck_users_role_country` | A Country Admin always has a country; a Super Admin never does |
| `ck_change_requests_review_fields` | A decided request always records who decided it and when |

Enum-like columns (role, status, type) are `VARCHAR` with a `CHECK` constraint rather than a Postgres `ENUM` type, so adding a value later is a simple migration.

## 8. API

Interactive docs: http://localhost:8010/docs.

| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | anyone | Email and password → `{access_token, user}` |
| GET | `/api/auth/me` | signed in | Current user |
| GET | `/api/lookups` | anyone | Countries, pack sizes, categories with subcategories |
| GET | `/api/public/products?country=GH&search=&category_id=&subcategory_id=&page=` | anyone | Public catalogue for one country |
| GET / POST | `/api/products` | Super Admin | List (`search`, `category_id`, `status`, paging) / create |
| GET / PUT / DELETE | `/api/products/{id}` | Super Admin | Read / update / soft delete |
| GET | `/api/availability?country_id=&available=&search=&category_id=` | both | Products with their per-country state. A Country Admin gets only their own country. |
| POST | `/api/requests` | Country Admin | Submit `{product_id, type, pack_size_ids?, note?}` |
| GET | `/api/requests?status=&type=&country_id=&search=` | both | List. A Country Admin gets only their own country's. |
| GET | `/api/requests/{id}` | both | Detail, with current state and history |
| POST | `/api/requests/{id}/approve` | Super Admin | Approve `{remark?}` and apply the change |
| POST | `/api/requests/{id}/reject` | Super Admin | Reject `{remark?}`; nothing changes |

Lists return `{items, total, page, page_size}`.

| Status | Meaning |
|---|---|
| 201 | Created |
| 204 | Deleted |
| 401 | Not signed in |
| 403 | Wrong role or country |
| 404 | Not found |
| 409 | Conflicts with current state |
| 422 | Invalid input |

## 9. Tests

**API tests:** 53 tests on a real PostgreSQL database.

```bash
cd backend
python -m pytest -q
```

- They use a separate database (`TEST_DATABASE_URL`, default `catalogue_test` on port 5544). It is created with the **real Alembic migration**, then wiped and re-seeded before every test.
- Coverage:
  - Login, and role and country scoping (including another country's data).
  - Product create, update and soft delete, including SKU, subcategory and pack-size rules.
  - Every request rule.
  - Approve and reject effects on the public page.
  - Concurrent approvals.
  - Approval after the master sizes changed.

**Browser end-to-end test:** Playwright. It walks all three roles through the flow (22 checks, including phone width) and regenerates the screenshots below.

```bash
docker compose up -d --build
docker exec catalogue_api python -m scripts.seed --reset
pip install -r e2e/requirements.txt && python -m playwright install chromium
python e2e/test_e2e.py
```

CI (`.github/workflows/ci.yml`) runs the API tests against Postgres and builds the frontend on every push.

## 10. Screenshots

| | |
|---|---|
| **Public catalogue: subcategory filter** ![](docs/screenshots/03-public-subcategory-filter.png) | **Sign in** ![](docs/screenshots/04-login.png) |
| **Country Admin: own catalogue** ![](docs/screenshots/05-country-catalogue.png) | **Country Admin: request one product** ![](docs/screenshots/06-country-request-modal.png) |
| **Super Admin: review queue** ![](docs/screenshots/08-admin-review-queue.png) | **Super Admin: "now → if approved" comparison** ![](docs/screenshots/09-admin-request-detail.png) |
| **Super Admin: availability across countries** ![](docs/screenshots/11-admin-availability.png) | **Super Admin: product form with validation** ![](docs/screenshots/13-admin-product-form-errors.png) |
| **Country Admin: decisions with rejection remark** ![](docs/screenshots/15-country-requests-decided.png) | **Country Admin: rejected request detail** ![](docs/screenshots/16-country-rejected-detail.png) |

All 18 screenshots, including empty states, the delete confirmation and phone layouts, are in [`docs/screenshots/`](docs/screenshots).

## 11. Assumptions

**Country availability**
1. **Country availability changes only through approved requests.**
   - The Super Admin can see every country's availability but does not edit it directly.
   - This keeps every country change on the maker–checker trail. The Super Admin's direct power is over the master product.
2. **"Active" and "Available" are two separate switches.**
   - *Active / Inactive* is on the master product (Super Admin).
   - *Available / Unavailable* is per country (requests).
   - The public page needs both. A product set to Inactive disappears from every country's public page, but each country's setting is kept, so setting it Active again restores them.
3. A product with no country row is **Unavailable** in that country. New products start unavailable everywhere until a country asks for them.

**Requests**

4. **Activate:**
   - The UI always sends pack sizes, pre-filled with the country's previous sizes or the master sizes.
   - If an API call omits them, approval uses the country's previous sizes, or else every master size.
5. **Deactivate keeps the country's pack sizes**, so a later re-activation can restore them.
6. **One pending request per product per country**, matching "one product per request" in the brief. Different countries can each have a pending request for the same product.
7. Approval and rejection remarks are **optional** for both decisions. The Country Admin sees them.

**Products and data**

8. **Deleting a product is a soft delete.**
   - Its SKU becomes free again.
   - Its pending requests are closed as Rejected with the remark "the product was deleted".
   - Its history stays readable.
9. **Removing a master pack size** removes it from every country, unless that would leave a selling country with no size (refused, with the country named).
10. Categories, subcategories, countries and pack sizes are reference data from the seed. The brief doesn't ask for screens to manage them.
11. The seed's per-country availability (section 3) is invented, because the brief only gives the master data.

## 12. Not done / known limitations

- **Not deployed** to a public URL (bonus item). Everything runs locally with one `docker compose` command.
- **Token storage:**
  - The JWT is kept in `localStorage`, which is simple, but any successful XSS could read it. React escapes output, and the app renders no raw HTML.
  - In production I would use an httpOnly, SameSite cookie plus CSRF protection, and add refresh tokens. Today the token simply expires after 8 hours.
- **No admin screens** for users, countries, categories or pack sizes; they come from the seed.
- **No rate limiting** on login. In production I would add it at the proxy or with a limiter.
- **Audit trail scope:** it covers change requests (submitted, approved, rejected, with before/after snapshots). Master product edits record `created_at` and `updated_at` only, not a full edit history.
- **No frontend unit tests.** The UI is covered by the Playwright end-to-end test instead.

## 13. Project structure

```
backend/
  app/
    api/deps.py            auth + role/country checks (dependencies)
    api/routes/            auth, public, products, availability, requests
    services/              business rules: products, availability, requests (maker–checker), public
    models/                SQLAlchemy models + constraints
    schemas/               Pydantic request/response models + validation
    core/                  settings, password hashing, JWT
    seed.py                seed data (idempotent)
  alembic/versions/        migration
  scripts/seed.py          python -m scripts.seed [--reset]
  tests/                   pytest API tests
frontend/
  src/lib/                 API client, auth context, types, hooks
  src/components/          UI kit, layout, request list + drawer
  src/pages/               public catalogue, login, admin/*, country/*
e2e/test_e2e.py            Playwright browser test (also makes the screenshots)
docs/                      schema.sql, screenshots
docker-compose.yml         db + api + web
```
