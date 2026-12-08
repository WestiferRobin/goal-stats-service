# GoalStats backend

## Submission archive and production status

The [public Project archive](https://goal-stats-app.vercel.app/project) hosts all six
Phase 1 and six Phase 2 PDF deliverables directly in the frontend. Phase 1 preserves
historical submitted content; Phase 2 reflects the approved final documentation.
The backend references this archive and does not duplicate its PDFs.

Focused production checks on December 7, 2026 passed registration, login, session
persistence, protected workspaces, saved-record persistence through a separate login,
and logout. Frontend authentication fix `b5f9987` retains exact-origin, CSRF and
secure-cookie protections. These results do not resolve the two earlier browser
test timeouts or establish the exact Render revision, production migration identity,
or backup/restore evidence. See [release notes](docs/release.md).

## Overview

GoalStats is Team Squared's CS 514 women's football analytics application. This
repository owns the Flask API, football calculations, PostgreSQL data, migrations
and explicit import tools. The sibling [goal-stats-app](https://github.com/WestiferRobin/goal-stats-app/blob/master/README.md)
provides the ten-view Next.js website, including Login and Register.

## Features

The **17 football API operations** support historical catalogs and comparisons,
scenario creation/editing, unsaved prediction previews, immutable saved predictions,
tournament simulation and evidence-scoped historical evaluation. Ranking and rating
enrichment is versioned separately from historical match facts. Research outputs
are labeled and do not establish prospective forecasting accuracy.

## Technology Stack

Python **3.12**, Flask, Pydantic, SQLAlchemy, Alembic, PostgreSQL and Gunicorn.
Versions are pinned in `requirements.txt`. Redis is no longer a runtime dependency.

## Architecture

```text
Next.js gateway → Flask routes → schemas → services → repositories → SQLAlchemy → PostgreSQL
```

The `src/engine/` package groups calculations, historical data, bootstrap,
evaluation, computational models and ratings. Experimental implementations retain
their research-only eligibility and run offline; the application replays pinned
research artifacts through its evaluation services. `src/models/` remains the
database model package, separate from `src/engine/models/`. Evaluation workflows live in
`src/services/evaluation/`; the other domain services retain their singular modules.

The application factory constructs resources and injects services into blueprints.
Schemas validate inputs; services own business decisions, serialization and
transactions; repositories own SQL. Calculation code operates on captured inputs
outside long database transactions. This supports rollback integrity, reproducible
saved results and focused tests. Production service authorization identifies the
calling application, not the visitor. See [architecture](docs/architecture.md)
and the authoritative [API reference](docs/api.md).

### Database

Core tables are `teams`, `competitions`, `matches`, `scenarios`, `predictions` and
`users`. Five enrichment tables retain ranking releases/observations, team mappings
and versioned rating runs/snapshots. Restrictive foreign keys, unique identities,
validation checks and query indexes protect historical and saved data. Predictions
store immutable inputs and outputs so later scenario edits do not reinterpret them.

See the [current database map](docs/database.md#current-schema),
[SQL export guide](docs/database.md), [source provenance](data/README.md) and
[enrichment procedure](docs/database.md). The complete approved catalog
has 44 teams, nine editions and 348 matches; this is dataset coverage, not a claim
about current development or production contents. Original migrations and retirement
guards remain authoritative; do not bypass populated-table refusals.

## Getting Started

Install Git, GNU Make, Docker with Compose V2 and Python 3.12 with `venv`/pip.
Host backend development supports macOS, Linux and WSL; native Windows Python is
not supported. The frontend requires its documented Node/npm versions. Clone side by side:

```sh
git clone https://github.com/WestiferRobin/goal-stats-service.git
git clone https://github.com/WestiferRobin/goal-stats-app.git
```

In the backend directory with Docker running:

```sh
make setup
make run
```

Setup creates `.env.local` only if missing, prepares `.venv`/pinned dependencies and
images, and starts nothing. Run starts local PostgreSQL, applies migrations and
launches foreground host Flask. Keep existing configuration and database passwords.
For a nondefault Python executable, use `make setup PYTHON=/path/to/python3.12` and
the same override on subsequent lifecycle commands. Ctrl+C stops Flask; providers remain.
Start the frontend in another terminal using its README.

Inspect `http://127.0.0.1:5100/health`, `/ready` and `/swagger`.
An empty catalog is valid before an explicit historical import. Existing persistent
data and migration refusals must be investigated rather than reset. For historical
records, follow the [guarded seed workflow](docs/database.md#historical-imports),
reviewing its dry-run before an authorized write.

## Development

| Command | Purpose |
| --- | --- |
| `make setup` | Prepare local configuration, Python environment and images |
| `make infra` | Local providers only; no migrations/imports |
| `make run` | Host Flask with Docker providers; applies migrations |
| `make deploy` | Local Docker Flask/providers; applies migrations; not Render deployment |
| `make seed DATASET=… DRY=true` | Read-only preview of an explicit historical import |
| `make test` | Quality checks and isolated unit/integration tests |
| `make certify` | Full source-inclusive suite and 95% combined statement/branch coverage gate |
| `make stop` | Stop owned Docker resources; preserve PostgreSQL data |
| `make help` | Command guidance |

Stop host Flask before changing runtime modes or stopping providers. Lifecycle commands
run sequentially. Detailed contracts are in [development and environment](docs/development.md).

## Testing

`make test` uses the prepared Python environment and owned disposable PostgreSQL,
never `.env.local` or development data. It runs Ruff, formatting, mypy and unit/integration
tests, excluding only the pinned-source cases. `make certify` includes those cases,
requires its supported read-only source mounting environment and enforces coverage
and cleanup. See [testing and certification](docs/testing.md).

## Deployment

Production uses Docker/Gunicorn on Render with injected secrets and verified database
TLS. Default startup and explicit migration/bootstrap modes have separate behavior.
Follow [Render deployment](docs/deployment.md); local checks and dated reports do
not certify current hosted deployment. No credentials belong in documentation.

## Documentation

- [Documentation index](docs/README.md)
- [Architecture](docs/architecture.md)
- [Database](docs/database.md)
- [Football API reference](docs/api.md)
- [Development and Gold Team guide](docs/development.md#gold-team-implementation-guide)
- [Testing](docs/testing.md)
- [Remaining work](docs/TODO.md)

## Project Status

The source schema has **13 application tables** at Alembic head **b62d8e409a71**.
Registration, login, current-user verification and logout use PostgreSQL-backed
24-hour sessions. Saved scenarios and predictions require the owning user's session;
legacy ownerless records remain stored but inaccessible through those APIs.
See [authentication contracts](docs/api.md#authentication-and-saved-record-access).

Backend integration includes CSRF and shared credential-abuse protections. The integrated
frontend adopts the session and CSRF contracts. See [testing](docs/testing.md) and
[TODO](docs/TODO.md) for current certification evidence and remaining hosted-release gates.
