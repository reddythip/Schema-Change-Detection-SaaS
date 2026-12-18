# Schema Change Detection SaaS

Detects database schema drift in near real time and alerts you before a silent
column change breaks a pipeline.

Point it at a data source, register the tables you care about, and it snapshots
their column definitions on a schedule. Every new snapshot is diffed against the
previous one. Changes are classified by impact and raised as alerts.

## What it does

- **Connects to** PostgreSQL, Snowflake and SQLite sources.
- **Snapshots** table schemas on a schedule (Celery + Redis) or on demand.
- **Diffs** snapshots and records each change as `added`, `removed` or `type_changed`.
- **Scores impact** as `critical`, `high`, `medium` or `low`
  (for example, dropping a column or narrowing `varchar` to `int` is critical).
- **Alerts** with a readable summary, an unread counter and mark-as-read endpoints.
- **Protects itself** with a per-source circuit breaker: after 5 consecutive
  failures a data source is skipped until it recovers.
- **Secures credentials** by encrypting data source connection details at rest
  and using JWT auth with refresh tokens.

## Stack

| Layer     | Tech                                           |
| --------- | ---------------------------------------------- |
| API       | FastAPI, async SQLAlchemy 2.0, Alembic         |
| Jobs      | Celery with Redis                              |
| Frontend  | Next.js, TypeScript, Tailwind CSS              |
| Packaging | Docker, docker-compose, Kubernetes manifests   |
| CI/CD     | GitHub Actions (lint, test, build, push image) |

## Quick start

```bash
cp .env.example .env
# Change SECRET_KEY and ENCRYPTION_KEY before deploying anywhere real.

docker-compose up --build
```

The API is served under `/api/v1`. Interactive docs are at `/docs` and `/redoc`.

To run the API without Docker:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## API overview

All routes are prefixed with `/api/v1`.

| Area          | Routes                                                                                   |
| ------------- | ---------------------------------------------------------------------------------------- |
| `/auth`       | `POST /register`, `/login`, `/refresh`, `/logout`; `GET /me`                             |
| `/datasources`| CRUD, plus `POST /{id}/test` to verify a connection                                      |
| `/tables`     | CRUD, plus `POST /{id}/check-now` to run a check immediately                             |
| `/schema`     | `POST /capture`, `/capture-bulk`; `GET /{table_id}`, `/latest`, `/compare`               |
| `/changes`    | `GET /`, `/recent`, `/table/{id}`, `/table/{id}/summary`                                 |
| `/alerts`     | `GET /`, `/unread-count`; `PUT /{id}`, `/mark-all-read`; `DELETE /{id}`                  |

## Configuration

Settings are read from environment variables (see `.env.example`):

- **Database:** `DATABASE_URL` and pool settings
- **Jobs:** `REDIS_URL`, `CELERY_BROKER_URL`, `SCHEDULER_ENABLED`, `SCHEDULER_INTERVAL`
  (seconds between scheduled checks, default 3600)
- **Security:** `SECRET_KEY`, `ENCRYPTION_KEY`, token lifetimes, `BCRYPT_ROUNDS`
- **App:** `ENVIRONMENT`, `API_PREFIX`, `CORS_ORIGINS`, `LOG_LEVEL`

## How impact is scored

| Change                                   | Impact     |
| ---------------------------------------- | ---------- |
| Column removed                           | `critical` |
| Text type narrowed to numeric or boolean | `critical` |
| Any other type change                    | `high`     |
| Nullability change                       | `medium`   |
| Column added                             | `low`      |

Type names are normalised before comparing, so `character varying(255)`,
`varchar` and `VARCHAR(50)` are treated as the same type and do not raise
false alarms.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the snapshot, diff and alert flow.

## Tests

```bash
pip install -r requirements.txt
pytest tests/ -v --asyncio-mode=auto
```

## Project layout

```
app/
  core/       settings, logging, middleware, exceptions
  db/         engine, session, ORM models
  routes/     FastAPI routers
  services/   connectors, schema comparator, scheduler, alerts, auth
alembic/      database migrations
frontend/     Next.js dashboard
kubernetes/   deployment manifests
scripts/      demo data and live SQLite demo
```

## Live SQLite demo

With the app's environment configured (`DATABASE_URL`, `ENCRYPTION_KEY`) and its
tables created (starting the API does this), run from the repository root:

```bash
PYTHONPATH=. python scripts/run_live_sqlite_demo.py
```

The script creates a source database at `live_demo_source.db` in the system temp
directory. Set `LIVE_DEMO_DB_PATH` to use another location; the file at that path
is **deleted and recreated** on every run.
