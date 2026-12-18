# Architecture

This document describes how a schema change travels through the system: from a
scheduled snapshot, through the diff, to an alert a user can read.

## Components

| Component | Where | Role |
| --------- | ----- | ---- |
| FastAPI app | `app/main.py`, `app/routes/` | REST API under `/api/v1`; on-demand capture and check |
| Celery worker and beat | `app/services/scheduler.py` | Periodic and background schema checks |
| Connectors | `app/services/db_connectors.py` | `SchemaConnectorFactory.fetch_schema` for PostgreSQL, Snowflake and SQLite |
| Encryption | `app/services/encryption_service.py` | Decrypts stored connection strings |
| Comparator | `app/services/schema_comparator.py` | Diffs two schemas and scores impact |
| Alert service | `app/services/alert_service.py` | Persists and queries user alerts |
| Database | `app/db/models.py` | `data_sources`, `tables`, `schema_snapshots`, `schema_changes`, `alerts` |

## Snapshot, diff and alert flow

```mermaid
flowchart TD
    Beat["Celery beat<br/>every SCHEDULER_INTERVAL s"] --> All["check_all_schemas"]
    All -->|"one task per active,<br/>non-deleted table"| One["check_table_schema(table_id)"]
    API["POST /tables/{id}/check-now"] --> Run
    One --> Run["run_table_schema_check"]

    Run --> CB{"Circuit open for<br/>this data source?"}
    CB -->|"yes: 5+ failures"| Skip["Skip, return 0"]
    CB -->|no| Fetch["Decrypt connection string<br/>and fetch live schema"]

    Fetch -->|error| Fail["Record failure<br/>Create connection_error alert<br/>Re-raise, Celery retries"]
    Fetch -->|ok| Reset["Reset failure counter"]

    Reset --> Prev["Load latest snapshot<br/>for the table"]
    Prev --> Diff["SchemaComparator.compare_schemas<br/>previous vs current"]
    Diff --> Snap[("Insert new<br/>schema_snapshots row")]
    Diff -->|"each change"| Change[("Insert<br/>schema_changes row<br/>with impact level")]
    Change --> Alert[("Create alert<br/>type schema_change")]
    Snap --> Done["Update table.last_checked_at<br/>and commit"]
    Alert --> Done

    Alert -.-> Read["GET /alerts<br/>GET /alerts/unread-count<br/>PUT /alerts/{id}"]
```

### Step by step

1. **Trigger.** Celery beat fires `check_all_schemas` every `SCHEDULER_INTERVAL`
   seconds when `SCHEDULER_ENABLED` is set. It dispatches one `check_table_schema`
   task per table that is active and not soft-deleted. A user can also trigger a
   single table through the API.
2. **Circuit breaker.** Failure counts are kept per data source in process memory.
   Once a source reaches 5 consecutive failures, its tables are skipped. A
   successful fetch resets the counter. Because the state is in memory, it is
   per worker process and is cleared on restart.
3. **Fetch.** The stored connection string is decrypted and
   `SchemaConnectorFactory.fetch_schema` returns the table's current columns.
   On failure the counter is incremented, a `connection_error` alert is created
   and the exception is re-raised so Celery retries with backoff (up to 3 times).
4. **Diff.** The latest stored snapshot is compared with the fresh schema.
   The first check for a table has no previous snapshot and produces no changes.
   Types are normalised first, so `varchar(255)` and `VARCHAR` do not count as a change.
5. **Persist.** A new `schema_snapshots` row is always written, with the schema
   JSON, column count and an MD5 checksum of the schema. Each detected change
   becomes a `schema_changes` row carrying its change type and impact level.
6. **Alert.** Each change creates an `alerts` row linked to its `schema_change`,
   scoped to the data source owner. The checksum is a change-detection aid, not a
   security control.
7. **Consume.** Users read alerts through `/alerts`, which supports an unread
   filter and counter, and mark them read one at a time or all at once.

## Data model

```mermaid
erDiagram
    users ||--o{ data_sources : owns
    users ||--o{ alerts : receives
    data_sources ||--o{ tables : contains
    tables ||--o{ schema_snapshots : has
    tables ||--o{ schema_changes : has
    schema_changes ||--o{ alerts : raises
```

## Impact scoring

See "How impact is scored" in the [README](../README.md#how-impact-is-scored) for
the rules applied by `SchemaComparator`.
