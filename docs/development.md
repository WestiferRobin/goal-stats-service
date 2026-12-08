# Backend development

`make run` runs host Flask with Docker PostgreSQL.
`make deploy` runs Flask and PostgreSQL in Docker, locally only.
Both use one `.env.local`, one database, the same migrations and football data.

Local Docker requires the approved, Git-tracked CSV at
`data/raw/martj42-womens-results/1855e313ae8bcd0330426e62c8e4cf15ce45077c/results.csv`.
Compose mounts this single file read-only at `/app/data/bootstrap/results.csv` for
historical evaluation. Missing host files fail instead of creating directories.
The source SHA-256 must be
`de1dc4322c2d686981da32f577bfb5ddce4d3f71dea8023e05acfba7250743b0`.
Do not broaden `.dockerignore` or mount the whole raw source directory. The
standalone production image separately includes its checksum-verified bootstrap CSV.

`make deploy` builds and migrates; it does not populate data. `make seed` imports
only the historical catalog. FIFA rankings and experimental ratings require the
separate [enrichment workflow](database.md). Do not run `make infra` after
deployment: it intentionally stops the Docker application.

## Preparation

Use Python 3.12, GNU Make, and running Docker/Compose v2 on macOS, Linux, or WSL.
Native Windows host Python is not supported; use WSL. Run `make setup` to create/reuse
`.venv`, install pinned requirements when needed, run `pip check`, and prepare images.
Setup never starts services or overwrites `.env.local`. A wrong-version venv is refused;
move it aside yourself before retrying. Setup does not install Python itself.

## Coding and debugging

Run `make run`. It validates host prerequisites before stopping Docker Flask, checks
`APP_PORT`, builds the preparation image, starts healthy providers, applies migrations,
and executes `.venv/bin/python src/main.py` in the foreground. Ctrl-C ends only Flask.
Restart manually after edits; host reload and the browser debugger are disabled.

VS Code's app launch configuration already selects `.venv/bin/python` and `src/main.py`.
For PyCharm or another debugger, use that interpreter/script and the repository root as
working directory. Breakpoints work in the single host process. Do not configure a second
env file. To prepare the database for initial IDE use or after migrations change, run
`make run`, stop Flask, then IDE Run. For a prepared database, use `make infra` then IDE Run.
IDE pytest discovery and debugging select provider-free unit tests. Use `make test` for
integration tests with host pytest using owned disposable Docker PostgreSQL infrastructure.

## Switching and stopping

- Docker to host: `make run` stops only this project's Docker app and reuses providers.
- Host to Docker: Ctrl-C/IDE Stop, then `make deploy`.
- Infrastructure only: stop host Flask, then `make infra`; Docker Flask is stopped automatically.
- Finished: stop host Flask, then `make stop`. PostgreSQL's named volume remains.

Occupied ports produce an error; no arbitrary process is killed. Commands must run
sequentially. `make stop` does not manage host processes; any remaining host Flask loses
its database connections. PostgreSQL data persists.

## Internal ownership

`scripts/development/local.sh` owns the public lifecycle and fixed project `goalstats-service-local`.
Its shared preparation function uses a one-off Docker app command for Alembic only.
The Flask factory itself never migrates or imports. Host configuration is explicit
in `load_local`; ordinary factory calls and tests never load `.env.local` automatically.

`scripts/testing/test.sh` owns the single disposable testing workflow invoked by `make test`.
There is no separate DEV stack or host test-provider session. Historical import remains
explicit; see [football data operations](database.md#historical-import-operations).
Startup does not import prototype or historical datasets.

## Troubleshooting

Prerequisite and configuration errors come from `local.sh` and `python_environment.py`.
Direct startup checks PostgreSQL connectivity and schema readiness in `main.py`;
integration tests verify schema readiness and SQLAlchemy metadata against disposable
PostgreSQL. Errors omit
credentials. If authentication fails, restore the original `.env.local` password: changing
the file does not rotate the password stored in the volume. Do not reset the volume.
Port checks refuse an occupied listener and never kill it. Stop your host Flask using
Ctrl-C or IDE Stop; inspect any other port owner before changing `APP_PORT`.

## Verification

Run `make test` for Ruff lint/format checks, strict mypy, unit and integration tests,
and maintained tooling/resource-ownership tests. Test PostgreSQL is disposable;
tests never fall back to development providers. Conflicting inherited target settings
are rejected. See [testing and ownership](testing.md).

## Database preparation

Local run/deploy prepares schema but does not seed. Default factory/Gunicorn startup
also does not import; explicit production bootstrap is described in [Render](deployment.md).
Fresh catalogs remain empty until the guarded historical importer runs. No prototype
compatibility endpoint or importer is active; frontend Demo is a disabled static reference.
Use [explicit historical seeding](database.md#historical-imports)
when approved data is needed. Preserve populated databases and migration guards.

## Script responsibilities

| Script | Responsibility |
| --- | --- |
| `scripts/development/local.sh` | Dispatch the supported setup, infra, run, deploy, stop and help lifecycle operations. |
| `scripts/development/python_environment.py` | Prepare/verify Python 3.12, load local configuration and check the application port. |
| `scripts/development/environment_config.py` | Load canonical settings for the dependency-light environment helper. |
| `scripts/database/export_football_sql.py` | Generate offline schema SQL; never execute it against a database. |
| `scripts/database/verify_historical_contracts.py` | Read and verify pinned historical source bytes and contracts; never import records. |

Actual database imports belong to the existing Flask CLI described in the
[football guide](database.md#historical-import-operations). Testing helpers are
described in the [testing guide](testing.md).

Python may create ignored `__pycache__` files when importing helpers. They are harmless
and are not runtime inputs maintained by this repository. For an optional local session
without bytecode writes, use `export PYTHONDONTWRITEBYTECODE=1`. No lifecycle command
cleans caches or requires this setting.

## Gold Team implementation guide

Tasks 13–14 require email/password registration, login, current-user verification,
session persistence/expiration, logout and server-enforced ownership of saved scenarios
and predictions. Final application validation follows implementation and testing.

### Backend integration status (2026-12-07)

The backend implements registration/login/me/logout, scrypt, PostgreSQL 24-hour sessions,
CSRF, shared credential limits and owner-scoped saved records. The user authorized
these policies for this integration; see [API contracts](api.md#authentication-and-saved-record-access).
The integrated frontend implements session transport, account-switch recovery and
private-state clearing. Full-stack verification is recorded in [testing](testing.md)
and [remaining work](TODO.md); hosted deployment requires separate validation.
The steps below remain the coordinated application contract and release checklist.

### Release decisions to coordinate

- Credential validation, duplicate-email handling and post-registration behavior.
- API/error contracts, session storage/lifetimes and cookie/origin/CSRF protections.
- Abuse controls, safe return paths and legacy ownerless-record handling.
- Account-switch recovery and coordinated release.

Flask-owned authorization, PostgreSQL opaque sessions and HttpOnly cookies are now
implemented. The same-origin Next gateway still needs the documented cookie/CSRF integration.
Password recovery/reset, email verification, social login, MFA, settings and extra roles
are outside the established scope.

### Implementation steps

1. **Set up both repositories**

    Follow the sibling [frontend README](https://github.com/WestiferRobin/goal-stats-app/blob/master/README.md) and [backend README](../README.md); run `make setup` then `make run` in separate repository terminals. Preserve private config and local migration guards.

    Expected outcome: Both applications start using their documented environments; historical import remains explicit. Tests use disposable resources, not this development database.

2. **Read the architecture**

    Read [backend architecture](architecture.md), [database](database.md), [frontend architecture](https://github.com/WestiferRobin/goal-stats-app/blob/master/docs/architecture.md) and [API reference](api.md). Inspect `main.py`, routers, services, infra/repositories and feature controllers.

    Expected outcome: Preserve explicit dependency construction, service-owned transactions, eight feature views and all 17 football operations.

3. **Extend the database**

    Extend `src/models/user.py` for approved credentials and implement approved session storage. Add a forward revision under `alembic/versions` after the actual current head; register metadata where existing models are registered.

    Expected outcome: Unique account identity, secure hash storage and session integrity; preserve existing users/scenarios/predictions and restrictive FKs. Test populated migration preservation and downgrade refusal in owned infrastructure.

4. **Register accounts**

    Follow existing `src/schemas`, routers, services and infra/repositories conventions. Validate email/password, enforce uniqueness and use a supported password-hashing implementation. Keep password confirmation in frontend validation unless an approved contract requires otherwise.

    Expected outcome: Safe validation/conflict behavior, no plaintext storage/logging or raw errors; tests cover valid/invalid/concurrent duplicate registration.

5. **Log in**

    Implement backend credential verification and fresh session creation. Add a finite same-origin frontend auth gateway alongside `src/app/api/football/[...path]/route.ts` using server-only transport.

    Expected outcome: Generic invalid-credential feedback, no secret JSON/browser storage, safe destination handling; test real login through both applications and distinguish service credential failures from user failures.

6. **Verify sessions and log out**

    Implement current-user resolution, expiration and server-side session invalidation within the approved policy; browser cookie handling belongs at the frontend origin boundary.

    Expected outcome: Refresh/navigation retain valid sessions; expiry denies private operations; logout revokes server state. Test expired/invalid/unavailable states and repeated logout, not just a callback.

7. **Build Login/Register**

    Use thin `src/app/login/page.tsx` and `register/page.tsx` with `features/auth/views` and only necessary components/hooks/API/domain modules. Reuse shared PageLayout, controls, feedback and styling.

    Expected outcome: Match `auth-views/login-view.png` and `register-view.png` in the approved ZIP; add validation/pending/error/success, password visibility, keyboard and responsive acceptance tests. No extra account features.

8. **Integrate the application**

    Compose verified controls through PageLayout → ApplicationHeader → accountControls. Preserve sticky full-width styling, ResizeObserver clearance, logo/favicon and existing public views. Keep session identity separate from football draft state.

    Expected outcome: Guest/authenticated/unavailable controls are clear; public drafts survive where safe. Logout/account switch clears private payloads, cancels reads and rejects stale responses. Never automatically replay an uncertain save after login.

9. **Enforce saved-record ownership**

    Derive owner from server identity; scope `src/infra/repositories/scenario.py` queries before paging and enforce in services/routers. Authorize prediction operations through their scenario relationship.

    Expected outcome: Guest/A/B tests prevent direct-ID and list leakage, including empty history and legacy ownerless rows. Preserve immutable input snapshots, transaction boundaries and authenticated unsaved calculations (see the superseding
    [guest access policy](access-policy.md)).

10. **Verify the completed work**

    Extend existing frontend and backend suites, fixtures and route inventories without weakening assertions, coverage or resource ownership.

    Expected outcome: Frontend `make test`, `npm run build`, `make _e2e` and `make _e2e-normalized`; backend `make test` and supported `make certify`. Record actual results after implementation; no production writes for testing.

The approved ten-image ZIP is a separately distributed visual reference placed at
`goal-stats-app/assets/goal-stats-wireframes.zip`; assets/ is ignored and excluded from
Docker contexts. Obtain the existing approved archive through the project handoff;
do not regenerate it or assume a fresh Git clone contains it. The original Phase 1
PDFs/ER image are historical and remain unchanged. No local generated test report is
required to follow this guide.

### Completion criteria

Users can register, log in/out, retain and expire sessions safely;
passwords are securely hashed; only owners can access private saved records; public
functionality remains operational; migration preservation and relevant guest/A/B,
security, frontend and backend regressions pass. Track work in [backend TODO](TODO.md)
and [frontend TODO](https://github.com/WestiferRobin/goal-stats-app/blob/master/docs/TODO.md). Exact approved contracts belong in [the API reference](api.md).

## Environment

`.env.example` is committed documentation. `.env.local` is the only persistent
developer configuration and is ignored by Git. `make setup` copies the example only
when `.env.local` does not exist; it never overwrites developer values.
After upgrading from the Redis-backed setup, remove obsolete `REDIS_PORT` and
`CACHE_TTL_SECONDS` entries from the existing file while preserving all other values,
especially `POSTGRES_PASSWORD`. Unsupported keys fail closed; setup does not silently
rewrite private configuration. Retired local Redis containers, if any, require a
separate ownership review before cleanup; this integration does not remove them.

| Key | Default | Meaning |
| --- | --- | --- |
| `APP_PORT` | `5100` | API host port |
| `POSTGRES_PORT` | `55432` | PostgreSQL host port |
| `POSTGRES_PASSWORD` | local-only value | Local database credential |
| `OPENAPI_ENABLED` | `true` | Enables Swagger/OpenAPI |
| `LOG_LEVEL` | `INFO` | Backend logging level |
| `API_FOOTBALL_KEY` | empty | Optional live-data provider key |

Tests generate ephemeral credentials and ownership state. They do not use
`.env.local`, never load `.env.test`, and cannot target development providers.
Internal container URLs are derived automatically.

Host Flask derives PostgreSQL at `127.0.0.1:POSTGRES_PORT`. Docker Flask uses
`postgres:5432`. Both use database `goal_stats_service_local`, user `goalstats`,
and the existing password. `APP_PORT` defaults to 5100 in both.
Direct startup supplies `API_FOOTBALL_KEY` to the provider without logging it.

The file must be a private regular file owned by the user (mode 600 on POSIX), not a
symlink. Use unique, unquoted `KEY=value` lines and whole-line comments. Values are
literal: no whitespace, shell substitutions, interpolation, quotes, or inline comments.
Passwords use letters, digits, underscores, and hyphens; existing credentials are never
rotated. Other values accept letters/digits and `_./:@+-`. Invalid values fail without
being printed. Setup validates existing configuration without rewriting it.

Conflicting inherited ports, credentials, API key, policy, `DATABASE_URL`,
`APP_ENV`, or `HOST_APP_PORT` are rejected. Remove such exports and use `.env.local`.
No public ENV selector or second persistent environment file exists. Direct Python
startup loads configuration explicitly; imports/factory/test settings remain independent.

## Supported commands

Run commands from the repository root, sequentially.

| Command | Contract |
| --- | --- |
| `make setup` | Check Docker/Compose/Make/Python 3.12, preserve/create `.env.local`, prepare `.venv` and images; start nothing |
| `make infra` | Stop owned Docker Flask; start/wait for PostgreSQL only |
| `make run` | Validate host setup; stop owned Docker Flask; prepare database; run foreground host Flask |
| `make deploy` | Deploy the complete backend locally in Docker. No cloud deployment. |
| `make seed DATASET=… DRY=true` | Preview approved historical imports; omit DRY or use false to write. |
| `make test` | Run host quality checks and Unit + Integration with disposable providers |
| `make certify` | Run host quality checks, Unit + Integration including the real historical source, and the 95% coverage gate |
| `make stop` | Remove local Docker containers/network; preserve PostgreSQL data |
| `make help` | Display these nine commands |

`run` and `deploy` differ in where Flask executes. Both use project
`goalstats-service-local`, database `goal_stats_service_local`, and `.env.local`.
Both build the preparation image and run the same migrations before Flask starts.
`infra` does not migrate/import and refuses an occupied application port.

Ctrl-C or IDE Stop ends host Flask; providers remain running. Stop host Flask before
`deploy` or `infra`. `stop` never kills a host process and never deletes the database volume.
If Flask remains running after `stop`, it loses access to its providers.
These are the supported Make commands. See [testing](testing.md) for owned infrastructure, source-inclusive certification, the 95% coverage gate and macOS requirements.
