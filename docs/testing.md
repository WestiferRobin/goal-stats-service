# Backend testing

## Testing strategy

Use isolated tests for calculations and validation, and real disposable providers for persistence and HTTP integration. Test failures and cleanup failures both prevent a successful result.

## Test categories

Unit tests isolate football calculations, pure evidence rules and request/response
validation. Service doubles verify orchestration but cannot prove SQL behavior.
Real disposable PostgreSQL tests exercise keys/checks, transactions, migrations,
immutable snapshots and rollback; Flask test-client tests exercise HTTP contracts.
Evaluation/research tests preserve package identity, eligibility and reproducibility,
not a claim that retrospective metrics predict future performance. Real browser
integration belongs to the frontend's owned normalized suite.

### Test ownership and shared fixtures

Domain schema tests follow the existing schema packages; evaluation/research contracts
and their fingerprints are also covered by the maintained suites.
Service unit tests remain under `tests/unit/services/`, with evaluation workflows
in `tests/unit/services/evaluation/`. Engine tests mirror `src/engine/` under
`tests/unit/engine/` and `tests/integration/engine/`; pure prediction calculations,
settings, and shared utilities retain their existing suites. Routers have integration
tests, with no router unit-test category. Redis resource tests and their fixture
plugin were removed together with the retired provider.

Root `tests/conftest.py` is the only conftest and registers the shared fixture
plugins. Function-scoped service doubles and transaction probes live in
`tests/fixtures/scenarios.py`. Database-backed catalog fixtures, scenario builders,
CLI helpers and saved-scenario fixtures live in `tests/fixtures/historical_database.py`.
They retain ownership-verified disposable schemas, fixture names and cleanup.
Importing fixture plugins or collecting tests does not connect to providers.

Router integration tests cover implemented resource and infrastructure endpoints. Catalog
checks are partitioned by Team, Competition and Match; shared OpenAPI assertions live
in `routers/test_openapi.py`. The saved Scenario → Prediction HTTP workflow lives in
`routers/test_prediction.py`, with its unchanged `router_contract.json` beside it.
Application error-handler integration lives in `integration/test_main.py`.

Repository tests cover concrete SQL/query boundaries, including evaluation selection. Prediction owns the combined
persistence rollback check; lock cases remain with the repository taking the lock.
Scenario and Prediction service integration files preserve cross-domain transaction
and orchestration behavior. Schema unit tests mirror request, response and base
modules where existing assertions warrant them; `schemas/test_common.py` preserves
the approved schema fingerprints and package export identities.

Historical CLI integration lives in `integration/engine/test_cli.py`. Importer,
multi-edition and read-only historical SQL checks live in
`integration/engine/data/test_importer.py`. Script-owned unit tests remain
explicit exceptions to the `src/` naming mirror. No empty modules are created for
uncovered source files. Standalone migration tests remain removed; embedded upgrade,
data-preservation and schema-readiness assertions remain with their owning tests.
There are no acceptance, workflow, router-unit or domain-cache test categories.

### Migration and API coverage

Alembic remains in use. Integration tests compare metadata, detect schema drift and
outdated revisions, generate revisions only in temporary directories against disposable
databases, and verify PostgreSQL read-only enforcement. Startup migration tests remain.

Flask test-client integration tests cover catalog, Scenario and Prediction APIs,
immutable prediction inputs, history, preview, historical comparisons, safe errors and
local Swagger assets and PostgreSQL-only readiness. Hypothetical tournament tests cover normalized identities, explicit ratings,
bracket bounds, response structure and percentage units. No prototype API is active.
These read-only operations are checked for unchanged application records and absence
of database-writing statements; tournament tests do not require a particular random champion.
These tests do not certify external networking or actual Docker application recreation.

For a manual local availability check after `make run` or `make deploy`, inspect
`/health`, `/ready` and `/swagger`. Use disposable databases for state-changing checks;
do not create persistent records merely to validate the development workflow.

## Execution commands

`make test` runs the standard automated verification workflow. It requires
Docker/Compose and the repository Python 3.12 `.venv`. It verifies pinned dependencies,
runs host Ruff lint/format and strict mypy, then executes `tests/unit` and
`tests/integration` together in one host pytest invocation. Run `make setup` if the
environment is missing or invalid; testing never installs packages or falls back to
system Python. Docker runs only disposable PostgreSQL.

Unit tests verify isolated behavior. Integration tests exercise Flask APIs, PostgreSQL
and component interactions. Shared fixtures own disposable resources.
The suite includes application contracts, prediction calculations, migration/schema
checks, startup/configuration safety, provider ownership and runner cleanup tests.
State-changing integration tests use disposable PostgreSQL.
`make certify` measures the complete Unit + Integration
suite with a 95% combined statement-and-branch coverage requirement. `make test`
continues to run without a coverage gate. See [certification](testing.md) for
report locations, failure semantics and the measurement boundary.

### Testing scripts

- `scripts/testing/pinned_source.py` owns read-only source provisioning, verification and cleanup.
- `scripts/testing/test.sh` implements `make test` and scopes disposable resource cleanup.
- `scripts/testing/test_resources.py` inspects Docker providers on the host and issues
  the ownership receipt before test execution.
- `scripts/testing/test_ownership.py` validates that receipt and runner configuration
  before commands or database fixtures proceed.

The runner accepts no arguments for `make test`, or exactly `certify` for
`make certify`. No other modes or forwarded arguments are supported.
`scripts/testing/coverage_report.py` renders the measured reports and evaluates
coverage counts; it does not provision resources or run tests.

## Infrastructure and isolation

Each run generates a unique `goal-stats-service-test-<24 hex digits>` project and fresh
PostgreSQL credentials. PostgreSQL uses tmpfs and a Docker-allocated port bound
only to `127.0.0.1`, with no persistent volumes, and a generated user and password.
Tests never load `.env.local` or fall back to development infrastructure.

Before migrations or fixtures connect, the host verifies provider container IDs,
Compose labels, health, credentials, database name, private network and disposable
storage. A private version-3 receipt binds the session, project, network, full container
IDs, actual port mappings and exact provider URLs. Live Docker metadata is rechecked
before commands and fixture activation; authenticated connections precede commands.
Missing or mismatched receipts fail closed. Inherited application, test-target and
Compose overrides are rejected without printing their values.

Normal completion, failures, SIGINT and SIGTERM stop the owned host process groups
and wait for children before cleaning only the owned project.
Cleanup never uses global prune or volume deletion. The runner checks for owned resource
leaks and preservation of preexisting containers, networks and volumes. Focused shell
tests exercise failure and signal cleanup with recording Docker executables; the normal
integration run exercises real provider ownership and completion cleanup.

### Pinned historical source certification

`make test` explicitly selects `-m 'not pinned_source'`: all Unit and Integration tests
except the five pinned-source tests. `make certify` selects both directories without a marker
exclusion, including all five tests in the same coverage/pytest invocation. `pytest.ini` has
no global marker filter; direct full pytest therefore also requires the source/provider
receipts. There is no separate acceptance command, second pytest stage or global seed.

A fresh clone includes the approved pinned source at
`data/raw/martj42-womens-results/1855e313ae8bcd0330426e62c8e4cf15ce45077c/results.csv`.
Certification verifies SHA-256
`de1dc4322c2d686981da32f577bfb5ddce4d3f71dea8023e05acfba7250743b0`
and all nine manifests. It never downloads, edits or substitutes the source.

On macOS the runner creates a private invocation-owned UDRO/HFS+ disk image using
`hdiutil`, mounts it with `-readonly -nobrowse`, and verifies image ownership, canonical
path, filesystem `ST_RDONLY`, and mounted bytes. Chmod and Docker bind flags are not
substitutes. `TEST_PINNED_SOURCE` is set internally for this invocation; inherited
values are rejected. Missing source or unsupported/failed mounting fails certification.

The existing `test_pinned_source_import_repeat_and_application_restart` imports all
nine editions only into its isolated disposable schema. It checks 44 teams, nine
competitions, 348 matches and 1,081 goals, provenance, every source result, catalog
APIs, the Spain–England 2023 final, preview, hypothetical simulation, saved predictions,
repeat import and application/pool recreation. Scenario ratings are explicitly synthetic
assumptions. Other tests retain their small synthetic fixtures. See
[data integration](testing.md) for the verification boundary.

Cleanup first reaps owned Python processes. It removes the invocation's raw coverage,
cleans and checks owned Docker resources, then validates the source receipt and exact
image identity before detaching only that device and deleting private source artifacts.
A failed detach or ownership check retains the session directory for recovery and
returns failure; the runner never recursively deletes a mounted source. PASS requires
successful cleanup. SIGINT/SIGTERM preserve their failure status.

## Coverage and limitations

Ruff/format/mypy checks establish static quality, not deployed behavior. `make test`
excludes the pinned-source case; `make certify` adds that case and the 95% combined
coverage/cleanup gate. The current read-only source mounting implementation requires
its supported macOS facilities; do not promise equivalent certification on another
host without implementing and verifying that support. Dated reports are historical.

### Source-mirrored unit coverage

The following suites isolate their modules' behavior while retaining existing integration coverage:

- `tests/unit/exceptions/test_handlers.py`
- `tests/unit/engine/test_cli.py`
- `tests/unit/engine/data/test_importer.py`
- `tests/unit/engine/test_prediction.py`
- `tests/unit/infra/test_base.py`
- `tests/unit/schemas/match/test_response.py`
- `tests/unit/schemas/scenario/test_response.py`

Shared fixtures remain registered only through root `tests/conftest.py`. `make certify`
requires at least 95% combined statement-and-branch coverage. It retains `coverage.json`
and `coverage.xml` in its unique ignored report directory and removes that invocation's
raw `.coverage` during exit cleanup, including failure paths. Missing reports, insufficient
coverage, test failures or cleanup failures prevent PASS; prior failure codes survive cleanup.

## Account and ownership acceptance

The implemented suites cover guest/User A/User B registration, uniqueness/hash checks,
login, expiry, verification, logout/revocation and private scenario/prediction isolation
through real PostgreSQL queries and direct API calls. They also verify legacy-row
preservation, guarded migrations, request/service/user boundaries and concurrent abuse
counters. Existing disposable-resource ownership checks remain independent of end-user
ownership. Saved fixtures authenticate normally; no global authentication bypass is used.
See [Gold Team guide](development.md#gold-team-implementation-guide) and [TODO](TODO.md).

## Certification contract

Canonical host certification includes the actual approved Women's World Cup source.
The current source has 13 application tables, head `b62d8e409a71`, 17
football operations and four authentication operations. Dated results below retain their original baseline counts. Certification uses disposable infrastructure; it does not
seed development data or establish production deployment acceptance.

Run `make certify` from the repository root with Docker Desktop/Compose and the
repository Python 3.12 `.venv`. Run `make setup` to prepare a missing environment.
Testing verifies all pinned dependencies and `pip check`; it never installs packages.
The shared `scripts/testing/test.sh` accepts zero arguments for test mode or exactly
`certify`. Extra arguments and inherited provider/pytest/coverage overrides fail closed.

### Execution and selection

All Python executes on the host: Ruff lint, Ruff formatting, strict mypy, Alembic,
pytest and coverage reporting. Docker starts only the pinned PostgreSQL image,
with tmpfs storage and dynamically allocated `127.0.0.1` ports. Each run generates a
unique project, session and PostgreSQL user/password.
There is no Python runner image build, runner container or Flask container.

The complete `tests/unit` and `tests/integration` selection runs together exactly once
under coverage. GNU Make-dependent cases run on hosts with GNU Make available.
The `pinned_source` case is mandatory in this invocation; no marker filter excludes it.
`make test` alone excludes it explicitly. The runner validates the committed pinned
CSV included in fresh clones, creates and verifies an invocation-owned macOS read-only image, and exposes it only to
this execution. Missing source, invalid manifests/checksum or mount failures fail closed.
See [testing](testing.md#pinned-historical-source-certification) for source location,
checksum, ownership checks and lifecycle.

### Measurement and reports

The unchanged `.coveragerc` measures all executable `src/` modules, including
unexecuted modules, with branches enabled. Only the existing type-only guard/import
exclusion remains. Tests and infrastructure scripts are outside production coverage.
The existing reporting helper evaluates exact integer counts before display rounding:

```text
100 * (covered statements + covered branches)
    >= 95 * (total statements + total branches)
```

The host runner uses a fresh absolute `COVERAGE_FILE` in a private unique
`.host-sessions/certify-<project>.<suffix>/` directory. It prints missing lines and
branches and retains `coverage.json`, `coverage.xml` and pytest `tests.xml`, including on threshold
failure. Reports never overwrite prior runs. No Docker report mount is used.
Only this invocation's raw `.coverage` is removed after writers have terminated.
Early failures may produce no reports; report generation or raw cleanup failure
prevents PASS. Coverage from separate runs or application processes is never merged.
Subprocess coverage is not implicitly enabled; in-process Flask CLI tests contribute.

### Ownership, failure and cleanup

A version-3 receipt in a private owned session directory binds full container IDs,
project/session labels, isolated network, tmpfs storage, actual loopback mappings,
credentials and exact targets. Live Docker metadata is rechecked before owned commands
and fixture activation. PostgreSQL identity and authentication are verified
before running Alembic or pytest. `.env.local` is never loaded for tests.

The supervisor owns each child process group, relays SIGINT/SIGTERM and waits before
provider cleanup. Cleanup removes only the invocation's Compose resources, never
persistent volumes or unrelated containers. Baseline resource identities and running
containers must remain present. The original execution failure takes precedence over
secondary cleanup failures, which are reported separately. Source cleanup verifies the
session token, directory owner/inode, exact image path/owner and device before detaching.
It confirms detachment before removing the private image and copied CSV. If ownership
or detach verification fails, the session remains for recovery and PASS is prohibited.

A failing full suite can still produce diagnostic reports. They do not certify tests.
Final PASS appears only after tests, reports, the 95% gate, cleanup and preservation
checks succeed. `make test` retains the same quality and safety checks without coverage.

## Verification evidence

Dated results establish the scope of earlier checks, not current hosted availability.
The separate `goalstats-handoff-evidence-2026-12-03/documentation-before-consolidation.zip`
contains the complete pre-consolidation documents and uncommitted additions. Existing
owned-run logs remain in their original local evidence locations; a fresh clone does not contain them.
See [verification receipts](../data/verification/README.md#verification-receipts) for
historical source, coverage, migration and enrichment evidence.

Current acceptance requires the supported commands above and successful cleanup.
Historical runtime counts, old revisions and retired test harnesses are not current instructions.

### Experimental model consolidation

Offline experimental tests now live in `tests/unit/engine/models/`,
`tests/unit/engine/ratings/test_special.py`, and the evaluation tests
`test_validation.py`, `test_feasibility.py` and `test_duration_audit.py`.
The feasibility suite enforces absence of the retired source namespace, the full
transitive experimental import boundary, engine-to-service dependency direction,
and eager/new deferred cycle restrictions. Historical `data/research/` package
names and archived source references remain unchanged.

Reproduction commands remain `PYTHONPATH=src .venv/bin/python -B` followed by
`scripts/evaluation/build_three_input.py`, `build_special_research.py` or
`build_duration_audit.py`. These are explicit offline builders that write their
versioned evidence outputs; use a disposable reproduction checkout and review
hashes before changing any approval pin. Normal HTTP requests only replay the
approved experimental artifacts. Test coverage certifies software behavior, not
prospective scientific validity.

## Authentication integration verification

Focused auth tests use real sessions in owned disposable PostgreSQL: guest/User A/User B
isolation, ownerless-record denial, registration boundaries, hashes, expiry, rotation,
logout, CSRF, production service-token checks and concurrent abuse counters. Existing
saved-record fixtures authenticate normally. Migration rehearsals explicitly prepare
legacy ownerless fixture rows and retain their row/snapshot assertions; separate tests
verify auth-bearing records refuse destructive downgrade and failed DDL rolls back.
The original football schema/spec fingerprints remain frozen; the authenticated
OpenAPI fingerprint additionally captures new routes and authorization responses.
Full certification and frontend E2E were completed in the final local run below; hosted deployment remains a separate release gate.

## Final full-stack certification — December 7, 2026

The integrated application passed local semester-submission certification. Backend:
2,034 tests in `make test`; 2,039 in full `make certify` (1,489 unit + 550 integration,
zero skipped), with 96.257095% combined statement/branch coverage against the unchanged
95% gate. Frontend: 535 unit/component tests, 52 lifecycle/configuration checks,
11 runner-safety checks, two Compose checks, lint, typecheck and production builds;
54 normalized browser cases, five real-account browser cases and 36 default browser
cases. Default and unit reruns are overlapping regressions, not additional unique cases.

The normalized Next process now declares its exact trusted loopback origin; isolated
Home/default browser fixtures declare a guest session. These fixture corrections do
not weaken origin, CSRF, authentication or coverage checks. The pinned-source backend
acceptance test retains real owner/session continuity across imports and restart.
Ten-view captures cover 320, 390, 768 and 1440px. All databases were owned disposable
PostgreSQL fixtures; no production database was connected.

The sibling `goalstats-full-certification-2026-12-07/` directory contains `report.html`,
raw logs, exact counts, execution/UTC timings, coverage JSON/XML/JUnit, 40 primary
screenshots and cleanup/source-preservation receipts. Failed diagnostic attempts remain
in the report, including the external Docker Desktop interruption and corrected test
setup failures. This evidence is local and is not a hosted deployment attestation.

## December 7, 2026 — Frontend registration origin regression

The manual `127.0.0.1:3001` failure was a frontend 403 before the request reached
Flask. Next development normalized its request URL to `localhost`; browser Host,
Origin and forwarding metadata used `127.0.0.1`. No backend application change or
CORS relaxation is required. The frontend now validates both local names only in
development, with matching Host/Origin/port and unchanged CSRF checks.

Frontend `scripts/test-auth.py` verifies the actual backend/database through both
browser names, and `scripts/test-auth-production.py` builds this runtime with
APP_ENV=production, a matching service token and an isolated migrated PostgreSQL
17 database behind a test HTTPS edge. Secure session cookies, registration, login,
refresh, logout and rejected unsafe requests are verified. This is not hosted
provider/database-TLS certification. Evidence is in the sibling
`goalstats-registration-fix-2026-12-07/` report; existing production data is untouched.

## Guest access regression coverage — December 7, 2026

The [approved policy](access-policy.md) replaces anonymous feature interactions with
public initial previews. Backend router tests use real PostgreSQL sessions for
protected contract cases; fresh clients verify 401 and unchanged database snapshots.
Query budgets include two read-only session/user queries while retaining the existing
domain query limits. Frontend unit fixtures explicitly authenticate interaction cases.
Real browser tests cover all ten public entry views, disabled guest controls, direct
Flask/gateway denial, authenticated controls, keyboard protection, session expiration,
and cross-tab logout. Existing ownership and uncertain-write assertions remain.
Run the existing owned authentication runner with Node 24: python3 scripts/test-auth.py
from goal-stats-app. It provisions only disposable owned data. The normalized runner
additionally exercises authenticated comparisons, prediction workflows, tournaments
and backtests against historical data. No test timeouts or assertions are relaxed.
