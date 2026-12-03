# Backend architecture

GoalStats is a single Flask application with explicit domain services and PostgreSQL
persistence. It implements 17 football operations, including evaluation/backtesting,
and versioned ranking/rating enrichment. The pure football engine has no Flask or
provider dependency. Authentication remains planned; see [TODO](TODO.md).

## Request flow and responsibilities

```text
Browser → Next.js gateway → Flask blueprint → Pydantic request schema
        → domain service → repository → SQLAlchemy session → PostgreSQL
                         → pure computation / approved evidence files
        ← validated response schema ← safe JSON / Problem Details
```

- main.py: Application factory constructs resources/repositories/services and injects blueprint dependencies; no hidden global service locator

- routers/: HTTP paths, status/headers and blueprint factories; separates transport from business behavior

- schemas/: Typed path/query/body/response contracts; shared constraints reject extra fields and non-finite numbers

- services/: Business validation, response serialization and transaction boundaries; isolates calculations and workflow rules for testing

- infra/repositories/: Concrete SQLAlchemy queries/add/flush; no independent commits, preserving service-owned atomicity

- models/: One declarative Base, relational keys/checks/indexes; database enforcement complements request validation

- infra/resources/: App-owned engine/session factory and optional Redis resource; bounded failure/cleanup behavior

- settings/: Typed concern-specific configuration; explicit local/application loading, no process-wide dotenv mutation

- exceptions/: Safe HTTP/domain error translation without exposing database details or credentials

- football/, research/: Calculations, source import/provenance and explicitly scoped research/evidence logic

Team, Competition, Match, Scenario and Prediction services have singular modules;
EvaluationService dispatches the approved evaluation workflows with supporting
pilot/full/recovery/research services. Factories inject concrete dependencies. Flat
`src/` is the Python import root, not a `src` package; schemas export their public
contracts through domain package initializers. There is no generic repository,
custom UnitOfWork, asynchronous ORM, queue or separate auth microservice.

## Validation, errors and API ownership

Pydantic request contracts bind validated paths, queries and objects. Shared Contract
configuration rejects unknown fields/non-finite numbers; resource validators retain
specific ranges, nullability and cross-field rules. Services validate outputs and
serialize with `model_dump(mode="json")`; routers return JSON and appropriate headers.
Request validation produces safe 400 Problem Details. Invalid server-generated output
is a server failure, not a client validation error. Unexpected failures omit raw
exceptions; SQLAlchemy hides bound parameters.

The authoritative human contract is [API reference](api.md); executable
schemas generate `/swagger/v1/swagger.json`. Local Swagger assets are served only
when enabled. Do not maintain another API specification in the frontend.

## Transactions and reproducible results

Services use a fresh transaction/session per operation. Successful context exit
commits; failure rolls back and closes. Repositories query, add and flush, never
commit. Scenario PATCH validates the combined mutable state under a row lock.
Creation checks participant and optional historical-match relationships together.

Prediction generation captures scenario state in a short read transaction, closes
it before calculation, then appends validated output and immutable input_snapshot
in a separate transaction. Reads return stored results, never recalculate using
new catalog ratings. Separate create/generate requests are not a single transaction;
clients must reconcile uncertain writes rather than automatically repeat them.
Simulation/evaluation likewise avoid holding database connections through computation.
These boundaries protect integrity and reproducibility without long-running locks.

## Redis and readiness

PostgreSQL remains authoritative. No normalized entity cache is currently required:
mutable scenario reads must be current, and predictions already store their outputs.
RedisCache is optional, bounded best-effort infrastructure; failures produce fallback
and deletion failure can leave an entry until TTL. It is not a reliable session or
revocation store. Add caching only for demonstrated demand with explicit invalidation.

`/health` is provider-independent liveness. `/ready` verifies database identity and
exact migration head, then reads selected models (including ranking releases/rating
runs); it is not exhaustive constraint/index validation. Redis failure permits
`200 Degraded`; database/schema failure returns 503. Real migration/schema tests
supply the stronger integrity checks. Engines are constructed lazily, not connected
or migrated merely by importing application modules.

## Configuration and service authorization

Production uses injected settings, Gunicorn and verified PostgreSQL TLS. Local
entrypoints load the private local configuration explicitly. Default application
construction does not migrate or seed; local lifecycle commands prepare schema,
and explicit production migration/bootstrap modes have their own guards.
See [environment](development.md), [development](development.md) and [Render](deployment.md).

Production Flask currently checks SERVICE_API_TOKEN on non-GET/HEAD/OPTIONS requests.
Next supplies this credential server-side. It identifies the service, not an end
user: saved reads/writes are currently shared. No user session, credential hashing,
owner-scoped authorization or private-cache lifecycle is implemented. The
[Gold Team guide](development.md#gold-team-implementation-guide) describes remaining
requirements without treating proposed contracts as approved.

## Testing rationale

Unit tests isolate calculations/validation; real disposable PostgreSQL tests check
transactions, constraints, migrations and persistence; router integration checks
HTTP/schema compatibility. Source certification checks reproducibility and provenance,
not predictive accuracy or hosted availability. See [testing](testing.md)
and [remaining work](TODO.md). 

## Directory structure

```text
src/
├── main.py                  # Factory and dependency construction
├── routers/, schemas/       # HTTP and validation
├── services/                # Business rules and transactions
├── infra/repositories/      # Queries and persistence
├── infra/resources/         # Database and optional Redis resources
├── models/                  # SQLAlchemy schema
├── settings/, exceptions/   # Configuration and safe failures
└── football/, research/     # Calculations and approved evidence
alembic/versions/            # Preserving forward migrations
tests/                      # Unit/integration tests and owned fixtures
scripts/                    # Development, testing, import and export tools
```

See [database](database.md) for the complete schema, relationship map and preservation policy. Flat `src/` imports and explicit service construction keep dependencies visible and allow isolated domain tests without framework globals.
