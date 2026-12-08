# Backend architecture

GoalStats is a single Flask application with explicit domain services and PostgreSQL
persistence. It implements 17 football operations, including evaluation/backtesting,
and versioned ranking/rating enrichment. The pure football engine has no Flask or
provider dependency. Four authentication operations, PostgreSQL sessions and saved-record
ownership are implemented; see [TODO](TODO.md).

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

- infra/resources/: App-owned database engine/session factory; bounded failure/cleanup behavior

- settings/: Typed concern-specific configuration; explicit local/application loading, no process-wide dotenv mutation

- exceptions/: Safe HTTP/domain error translation without exposing database details or credentials

- engine/: Calculations, source import/provenance, experimental models and evidence validation

Team, Competition, Match, Scenario and Prediction services have singular modules;
`services/evaluation/base.py` defines EvaluationService and dispatches the approved
evaluation workflows with supporting pilot/full/recovery/research modules in the
same package. `engine/` groups core calculations in `base.py` and `prediction.py`,
with `data/`, `bootstrap/`, `evaluation/`, `models/` and `ratings/` subpackages. Package
initializers are inert; callers import implementation modules directly, and
evaluation dispatch retains its deferred imports. Factories inject concrete
dependencies. Flat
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

## Database and readiness

PostgreSQL remains authoritative. No normalized entity cache is currently required:
mutable scenario reads must be current, and predictions already store their outputs.
Redis infrastructure has been removed. Add caching only for demonstrated demand
with explicit invalidation; no cache or session store is introduced by this removal.

`/health` is provider-independent liveness. `/ready` verifies database identity and
exact migration head, then reads selected models (including ranking releases/rating
runs); it is not exhaustive constraint/index validation. Readiness returns
`200 Healthy` or `503 Unhealthy` for database/schema failure. Real migration/schema tests
supply the stronger integrity checks. Engines are constructed lazily, not connected
or migrated merely by importing application modules.

## Configuration and service authorization

Production uses injected settings, Gunicorn and verified PostgreSQL TLS. Local
entrypoints load the private local configuration explicitly. Default application
construction does not migrate or seed; local lifecycle commands prepare schema,
and explicit production migration/bootstrap modes have their own guards.
See [environment](development.md), [development](development.md) and [Render](deployment.md).

Production Flask checks SERVICE_API_TOKEN on non-GET/HEAD/OPTIONS requests.
The gateway supplies this credential server-side; it never grants an end-user identity.
Flask independently verifies opaque PostgreSQL sessions and passes the actor explicitly
through saved-record services into owner-filtered repository queries. Filters precede
pagination; predictions inherit authorization from their scenario. Null owners are
preserved and inaccessible, with no automatic claiming or reassignment.

Authentication uses salted scrypt hashes, SHA-256 digests of random session tokens,
24-hour expiration, login rotation and server-side logout revocation. PostgreSQL atomic
upserts enforce credential limits across workers before password verification. CSRF
requires a custom header plus browser origin/Fetch Metadata checks, without CORS grants.
Auth and saved-record responses are private (`Cache-Control: no-store`, `Vary: Cookie`).
See [API policies](api.md#authentication-and-saved-record-access) for limits and gateway duties.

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
├── infra/resources/         # Database resources
├── models/                  # SQLAlchemy schema
├── settings/, exceptions/   # Configuration and safe failures
└── engine/                  # Calculations, experimental models and approved evidence
alembic/versions/            # Preserving forward migrations
tests/                      # Unit/integration tests and owned fixtures
scripts/                    # Development, testing, import and export tools
```

See [database](database.md) for the complete schema, relationship map and preservation policy. Flat `src/` imports and explicit service construction keep dependencies visible and allow isolated domain tests without framework globals.

## Experimental calculations and evidence ownership

`engine/models/three_input.py` contains the offline A/B/C experimental predictors;
`engine/ratings/special.py` contains evidence-gated Star Power and Clutch aggregation.
`engine/evaluation/validation.py`, `feasibility.py` and `duration_audit.py` conduct
offline experiments and inventories. They import shared pinned evidence loaders
from `engine/evaluation/evidence.py`, not application services. Canonical hashes,
cutoff checks and fail-closed validation remain part of those loaders. Service
adapters retain their existing package and HTTP orchestration interfaces.

The five experimental modules are not dependencies of runtime application modules,
even through deferred or transitive imports. `services/evaluation/research.py`
remains the runtime adapter for pinned `data/research/` predictions and diagnostics;
HTTP requests do not execute experimental builders, calibration or bootstrap runs.
The separate `engine/evaluation/duration.py` interface still reports evidence
blockers and never produces validated 80-minute predictions. Moving code does not
promote models: retrospective classifications, missing-input exclusions and
production-ineligibility remain unchanged. Database persistence models remain in
`src/models/`; `engine/models/` means computational prediction models.
