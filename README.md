# ITOps Governance — IT Risk & Governance Management

A modern, modular IT Risk & Governance (GRC) web application built with **Django 5, HTMX, Bootstrap 5 and Chart.js**.
It lets an IT department identify, assess, treat and report technology risks — with a professional
enterprise interface built around a 5×5 risk heatmap.

## Features

- **Dashboard** — KPI cards, 5×5 residual-risk heatmap (clickable, filters the register), category
  distribution, inherent-vs-residual comparison, open actions, recent updates and reviews due.
- **Risk Register** — full CRUD with search, filters (category, rating, status, owner), column sorting,
  pagination, CSV and Excel export. Automatic scoring (`likelihood × impact`, 1–25) with
  **configurable Low/Medium/High/Critical thresholds**.
- **Risk Categories** — 12 prepopulated categories with configurable subcategories; administrators can
  add, edit and deactivate them.
- **Controls & Mitigations** — control register with many-to-many links to risks.
- **Remediation Actions** — action tracker with owners, priorities, progress and overdue highlighting.
- **IT Assets & Services** — asset/service register with criticality and lifecycle status, linked to risks.
- **Reports** — executive summary (screen + PDF), heatmap report, risks by category, critical & high
  risks, overdue actions, inherent-vs-residual analysis; CSV/Excel/PDF exports.
- **Administration** — organisation settings, scoring thresholds, users & roles, full audit log.
- **Security** — authentication, role-based access (Administrator / Standard user), audit history with
  field-level change diffs, created/modified tracking, CSRF protection, env-based configuration.

## Architecture

```
config/                  Django project (settings, URLs, WSGI)
apps/
  core/                  Organisation settings, categories, audit log, templatetags
  accounts/              Custom user model (roles), login/logout, RBAC decorators
  risks/                 Risk register (models, forms, views, CSV/XLSX exports)
  controls/              Controls & mitigations
  actions/               Remediation actions
  assets/                IT assets & services
  dashboard/             Dashboard aggregation views
  reports/               Report views + PDF builder (reportlab)
templates/               Base layout + page templates (Bootstrap 5 + HTMX)
static/                  Custom CSS/JS (vendor libs load from CDN or local)
docker/                  Container entrypoint
```

- **Scoring** is never hardcoded: thresholds live in `OrganisationSettings` and can be changed by an
  administrator at runtime; existing risks are re-rated on save.
- **Portability**: no organisation-specific values in code — org name, risk ID prefix, thresholds,
  categories and statuses are data, configured in-app or via environment variables.
- **Database**: SQLite by default (`DB_ENGINE=sqlite`); set `DB_ENGINE=postgres` plus the `DB_*`
  variables to run on PostgreSQL without code changes (`pip install psycopg2-binary` required).

## Quick start (Docker)

```bash
cp .env.example .env          # edit DJANGO_SECRET_KEY and passwords
docker compose up -d --build
```

Open **http://localhost:8002**. On first start the entrypoint runs migrations, collects static files
and seeds realistic demonstration data (30 risks, 12 categories, 16 controls, 16 actions, 6 users).

### Default demonstration accounts

| Username | Password       | Role          |
|----------|----------------|---------------|
| `admin`  | `ChangeMe!2024`| Administrator |
| `demo`   | `Demo!2024`    | Standard user |

Change these via `DEMO_ADMIN_PASSWORD` / `DEMO_PASSWORD` in `.env` **before** first launch, or reset
the data afterwards.

## Local development (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_SECRET_KEY=dev-secret
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Configuration

All configuration is environment-based (see `.env.example`):

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Required in production. Generate: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames |
| `DJANGO_DEBUG` | `false` in production |
| `DB_ENGINE`, `DB_*` | `sqlite` (default) or `postgres` with connection details |
| `SEED_DEMO` | Seed demonstration data on container start (`true`/`false`) |
| `VENDOR_LOCAL` | `true` to serve Bootstrap/Chart.js/HTMX from `static/vendor` instead of the CDN (air-gapped hosts: download the files into `static/vendor/{bootstrap,chartjs,htmx}`) |
| `GUNICORN_WORKERS` | Worker count (default 3) |
| `APP_PORT` | Port exposed on the Docker host (default 8002) |

## Database backup & restore

```bash
# Backup (SQLite)
docker exec itops-governance python manage.py backup_db

# or, raw file copy
docker cp itops-governance:/app/data/db.sqlite3 ./backup-$(date +%F).sqlite3

# Restore: stop the container, replace the file, start again
docker compose down
docker cp ./backup-2025-01-01.sqlite3 itops-governance:/app/data/db.sqlite3
docker compose up -d
```

For PostgreSQL use `pg_dump` / `pg_restore` against the database container.

## Resetting demonstration data

```bash
# Remove all demo records and reseed
docker exec itops-governance python manage.py seed_demo --reset

# Or wipe the database completely and start over
docker compose down && docker volume rm itops-governance_sqlite_data && docker compose up -d
```

## Running the tests

```bash
python manage.py test tests
```

## Roadmap (future phases)

- **SharePoint / Microsoft Graph integration** — the `Asset.external_id` field and the audit model
  already carry external references; the plan is a Graph-sync app that imports the corporate risk
  register, maps IT risks to corporate records (deduplicated by external ID) and publishes selected
  IT risks back to SharePoint Lists.
- **Microsoft Entra ID authentication** — the custom `User.role` field is designed to be mapped from
  Entra ID group claims at login.
- Additional control frameworks (ISO 27001, NIST CSF) as configurable control groupings.
