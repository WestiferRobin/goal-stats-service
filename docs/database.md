# GoalStats database

## Current schema

The source defines **13 application tables**, plus `alembic_version` bookkeeping.
Current source migration head: **b62d8e409a71**. This does not attest a live deployment.

### `users`

user_id INTEGER identity PK; created_at TIMESTAMPTZ default now().

Nullable normalized unique email and nullable password_hash extend existing identities.
A check requires both credentials together or neither; legacy identity-only rows stay valid.
No identity or ownership is fabricated during migration.

### `user_sessions`

session_id identity PK; user_id FK to users ON DELETE CASCADE; unique token_hash
(SHA-256, never the raw token); created_at and expires_at TIMESTAMPTZ. Sessions expire
24 hours after login and logout deletes the matching server-side session.

### `auth_attempts`

Composite PK (bucket, window_start); positive attempts count and window index.
Buckets hash the endpoint plus account/IP key. Atomic upserts share limits across
workers; counters older than one day are pruned on credential attempts.

### `teams`

team_id identity PK.

Unique normalized name/category; nullable rating/rank fields with range and source-attribution checks.

### `competitions`

competition_id identity PK.

Unique name_key/edition_label/category and nonblank identity checks.

### `matches`

match_id identity PK; competition_id, home_team_id, away_team_id restrictive FKs.

Distinct teams, nonnegative scores, unique source/record key, provenance checks; participant/competition/date indexes.

### `scenarios`

scenario_id identity PK; team1_id/team2_id restrictive FKs; optional match_id; nullable owner_user_id → users RESTRICT.

Distinct teams, bounded statistics/ratings, possession sum; reference indexes, created-time/ID and owner/time/ID indexes.

### `predictions`

prediction_id identity PK; required scenario_id → scenarios RESTRICT.

Probability/range and JSON-shape checks; immutable input_snapshot/details; scenario/generated-time/ID and generated-time/ID indexes.

### `ranking_releases`

release_id string PK.

Required dates/source/checksums/metadata; publication-date index.

### `ranking_observations`

composite PK (release_id, fifa_team_id); release FK RESTRICT.

Optional positive rank/finite nonnegative points; source status/raw evidence.

### `fifa_team_mappings`

team_id PK/FK → teams RESTRICT; unique fifa_team_id.

Stable identity mapping rather than name-only joins.

### `rating_runs`

run_id string PK.

Unique cutoff/model_version/source_sha256; cutoff index; report and provenance.

### `team_ratings`

composite PK (run_id, team_id), both restrictive FKs.

Nullable bounded O/D/F ratings and required evidence; versioned rather than overwriting facts.

### Current relationship map

```text
users ──< scenarios (nullable owner_user_id)
teams ──< matches (home_team_id and away_team_id)
competitions ──< matches
teams ──< scenarios (team1_id and team2_id)
matches ──< scenarios (nullable match_id)
scenarios ──< predictions
ranking_releases ──< ranking_observations (release_id, fifa_team_id)
teams ── fifa_team_mappings (one mapping per team; unique FIFA identity)
rating_runs ──< team_ratings >── teams
```

A mapping's FIFA ID associates with observation FIFA IDs in queries; it is not a
foreign key to one observation, because each release has its own observation.
Restrictive foreign keys prevent orphaned historical/saved records; unique keys
prevent duplicate source identities; checks enforce valid states at the database
boundary; composite indexes support ordered owner/history lookup. Constraints do
not implement user authorization. Models in `src/models/` and retained Alembic
revisions define exact columns and expressions; [SQL exports](database.md)
provide an offline schema reference.

Historical catalog import populates factual teams/competitions/matches from approved
checksummed source selections. Enrichment retains independent releases and rating
snapshots, projected into catalog responses without rewriting saved predictions.
Missing values remain unavailable, not zero. See [historical catalog](database.md),
[source provenance](../data/README.md) and [enrichment](database.md).

The frontend's original Phase 1 ER diagram and PDFs describe the earlier five-table
scope. They remain preserved academic artifacts, not this current schema map.

## Migration preservation

```text
a7c93e25d104 → c8d42f19e630 → d91e6a4b208f → e42b7c19a603 → f31a6e208b47 → 23d3168b47fa → b62d8e409a71
```

The initial revision is retained. Forward retirement revisions lock and refuse
populated legacy tables or unexpected dependencies; they do not delete rows to
force progress. Ownership preparation adds users and nullable owner_user_id with
`ON DELETE RESTRICT` and `(owner_user_id, created_at, scenario_id)` index. Revision `f31a6e208b47` adds the five enrichment tables; `23d3168b47fa` adds
nullable credentials and sessions, and `b62d8e409a71` adds shared abuse counters. No fabricated identities/ownership are
backfilled. Ownership downgrade refuses populated users/non-NULL owners; retirement
downgrade recreates empty tables, not deleted data. Do not use downgrade-to-base or
stamp to bypass preservation requirements.

Future migrations extend the current head and must be rehearsed on disposable
infrastructure. For authorized persistent changes, verify target identity, backups,
restore capability, locking and exact revision; drain writers and use one migration
actor before starting matching application code. Compare original columns/rows,
then establish any expanded-schema baseline. Readiness checks alone do not prove
preservation. Authentication downgrade refuses registered accounts or any sessions; counter downgrade
refuses retained counters. Existing ownerless rows stay private and unchanged. Frontend
session transport and backend migrations require a coordinated release.

## Schema changes

Alembic remains authoritative. The initial migration is
`alembic/versions/a7c93e25d104_init_models.py`, with no parent. It creates all ten
original application tables, constraints and indexes without seeding data. The forward
`c8d42f19e630` revision removes empty Item/Action tables under exclusive locks,
refuses any existing legacy records, and leaves eight application tables. Both normal
startup commands apply migrations through the shared preparation function.

The former five revisions were consolidated while retaining the previous head ID
`a7c93e25d104`. Revision `d91e6a4b208f` retires empty prototype tables;
`e42b7c19a603` adds users and nullable scenario ownership;
`f31a6e208b47` adds five enrichment tables. Authentication and abuse-counter revisions
extend it to the current 13 application tables. Zero users and unowned scenarios remain valid. No persistent
database state is inferred from this checkout. Ownership downgrade refuses any
user rows or non-NULL owner fields; it never clears records to permit rollback.
See the [ownership plan](database.md#migration-preservation) for deployment sequencing.
Use local startup against the intended developer environment. Before applying pending
migrations to existing persistent data, coordinate target/backup verification: startup
preparation applies pending migrations and must not bypass a retirement refusal.
Direct factory construction is lazy; readiness correctly rejects an old revision.
Older intermediate revisions are no longer supported by this checkout: complete
the original migration chain using the previous checkout before switching. Do not
stamp an incomplete schema as current. Future migrations must extend the current head; preserve the initial baseline. Downgrading to `base` drops all application tables and is tested only in
disposable databases.
`make infra` starts providers without applying migrations or importing data.

For a future schema change, first obtain explicit authorization for the intended target
and revision. Use an isolated database at the current head, configure Alembic explicitly,
and review an autogenerated revision before applying it. Do not generate placeholder
revisions against the persistent development database. No replacement migration command
or wrapper is provided by this workflow.

## Historical imports

```bash
make seed DATASET=womens-world-cup DRY=true
make seed DATASET=womens-world-cup DRY=false
make seed DATASET=womens-world-cup-2023 DRY=false
```

`womens-world-cup` expands to 1991, 1995, 1999, 2003, 2007, 2011, 2015, 2019 and
2023, in that order. Each individual `womens-world-cup-YYYY` ID is also accepted.
The nine contracts remain in `data/womens-world-cup/`; there is no group manifest.
`DATASET` is required. `DRY` accepts only lowercase `true` or `false`, defaults to
`false` only when omitted, and rejects an empty value. Legacy `DRY_RUN` is rejected.

Prepare the runtime image, providers and current Alembic schema separately using the
existing setup/startup workflow (`make setup`, then `make deploy` or `make run`).
A fresh clone includes the pinned `results.csv` under
`data/raw/martj42-womens-results/1855e313ae8bcd0330426e62c8e4cf15ce45077c/`.
No additional dataset download is required. Its source attribution, revision and
SHA-256 are documented in [data/README.md](../data/README.md).
Seed checks prepared-image compatibility and mounts only that input directory read-only.
It never builds/pulls images, starts dependencies, applies migrations or resets data.
The local app service uses `pull_policy: never`, supported by Compose 2.22.0 and
newer, instead of the newer `compose run --pull` option. Explicit setup/deploy
builds and PostgreSQL image pulls remain unchanged.
It uses canonical local configuration and verifies the connected PostgreSQL identity
and Alembic revision through the existing importer. Unsupported Compose overrides fail.

Each edition has its own transaction. On failure, earlier confirmed commits remain,
the current edition is reported as failed and later editions are not attempted.
A lost commit acknowledgment may be unconfirmed; review the error, preview again and
retry the same command. Identical reimports insert no duplicate records or overwrite facts.
The group is not globally atomic. Successful writes report confirmed inserted totals.

`DRY=true` uses PostgreSQL-enforced read-only transactions. Each edition reports its own
estimates and snapshot; shared-team estimates are not summed into a group total.
Complete approved coverage is 44 historical teams, nine competitions and 348 matches.
Current development contents are environment-specific; an import must be explicitly requested.

Default startup does not import datasets. Seed never selects prototype data, supplies
prototype ratings or invents fields.

## Historical import operations

Run `make seed DATASET=womens-world-cup DRY=true` to inspect proposed imports;
remove `DRY=true` only for an explicitly authorized target. The Make workflow requires prepared infrastructure and the
pinned source, verifies the runtime fingerprint, and imports each edition separately.

The underlying Flask `import-football` command requires an approved `--dataset`,
explicit `--directory`, `--target`, `--expect-host` and `--expect-database`.
Cloud targets additionally require `--confirm-production` and verified TLS.
Checksums, approved selections, conflicts, source provenance and idempotency remain
unchanged. Missing dataset selection fails; no prototype fallback or standalone
prototype importer exists. Imports never modify scenarios or predictions.

## Ranking and rating enrichment

Enrichment is separate from `make seed`. It never updates `teams`, `matches`,
`competitions`, scenarios, users or saved predictions. Five new tables retain
official ranking releases/observations, FIFA identity mappings, rating runs and
per-team snapshots. Catalog reads project enrichment without copying it into
prediction inputs. Star Power and Clutch remain unchanged everywhere in the
backend.

Production `--bootstrap --confirm-production` now runs this same importer after
historical catalog verification, inside the shared bootstrap transaction. It uses
the immutable `data/bootstrap/fifa-enrichment-v1` copy of the approved snapshot
and the packaged bootstrap CSV, with cutoff 2026-06-10. It requires no separate
production import command or raw-CSV mount. Default server startup and `make seed`
retain their existing behavior. See [Render bootstrap](deployment.md#automatic-production-bootstrap-free-or-paid).

### Reproduce locally

To restore the reviewed reference population, use the checked-in, checksum-pinned
`data/bootstrap/fifa-enrichment-v1` package; do not require a previous contributor’s
local session directory or reacquire a different snapshot. Back up the target database first and verify the backup with
`pg_restore --list`. From the repository root, run:

```sh
PYTHONPATH=src .venv/bin/python -B -m engine.ratings.enrichment import \
  --directory data/bootstrap/fifa-enrichment-v1 --cutoff 2026-06-10 \
  --target local --expect-host 127.0.0.1 \
  --expect-database goal_stats_service_local
```

The existing `load_package`/bootstrap verifier accepts this portable package; its
96 releases and 16,525 observations were verified offline on December 3, 2026. This
was not a database import or a new runtime certification. Review the read-only result before adding `--apply` to that exact command.
The reference population is 96 releases, 16,525 observations, 44 mappings,
one rating run and 44 rating records; unavailable O/D/F remains null.
Repeat without `--apply` afterward: no observations or ratings should be proposed.
Preserve catalog/scenario/prediction hashes and the same package/cutoff.
The importer uses the host CSV; the running Docker evaluator additionally needs
the single-file Compose mount documented in [development](development.md).

Use the existing Python 3.12 virtual environment. Apply the reviewed additive
Alembic migration with the repository's normal target verification first.
Acquisition requires network access; replay/import uses only the saved package
and the committed results CSV. Choose a fresh acquisition directory:

```sh
PYTHONPATH=src .venv/bin/python -B -m engine.ratings.enrichment acquire \
  --directory .host-sessions/fifa-rankings-YYYYMMDD
PYTHONPATH=src .venv/bin/python -B -m engine.ratings.enrichment import \
  --directory .host-sessions/fifa-rankings-YYYYMMDD \
  --target local --expect-host 127.0.0.1 \
  --expect-database goal_stats_service_local --report .host-sessions/dry-run.json
```

The default import is a PostgreSQL read-only transaction. Add `--apply` to the
same command after reviewing its report. All releases, mappings and the cohort
commit atomically. An advisory transaction lock serializes CLI writers. Identical
imports insert nothing; changed publication dates, response bytes, mappings or
stored observations fail rather than overwrite. No migrations run inside import.
Replay also finds an existing cohort by its unique model/cutoff/source identity.
Team ratings and evidence must match exactly. Only the six held-out NLL metrics
may differ by at most four floating-point steps from platform math-library rounding;
all other report fields remain exact. The stored report must still reproduce the
original run hash with the full calculated reference population. Its ID and report
are preserved byte-for-byte rather than creating a second cohort or rewriting results.
Cloud imports additionally require the existing verified TLS/production target
authorization. Import error exceptions cause transaction rollback.

Keep acquisition packages for replay. `manifest.json` records response URLs,
SHA-256 checksums, row counts and retrieval time. The index HTML binds opaque FIFA
schedule IDs to explicit publication dates. Do not parse dates from schedule IDs.
The current interface exposes all rows in one response; any continuation token
or hash causes rejection rather than partial import. HTTP acquisition is bounded
and uses four workers. A failed acquisition can be retried with a fresh directory.

The latest dated official release is selected for all catalog teams. Positive
rank/status-zero observations are ranked; other statuses and missing teams are
unranked, without carrying forward an older rank. Raw observations retain source
status, names, IDs and original values. PostgreSQL numeric retains published
points; display values are JSON numbers. The latest eligible rating run is chosen
once per response, and every team carries the same run/cutoff identity. Team
profile ratings remain explicitly experimental.

Source permissions: the FIFA website/API is not an unrestricted redistribution
license. Retain attribution and establish permission for the intended deployment
under https://inside.fifa.com/terms-of-service before public/commercial release.
Only the reviewed bootstrap snapshot is packaged; other downloaded packages remain
ignored local artifacts. Packaging does not grant redistribution rights.

### Rating specification: international-recorded-score-poisson-v1

Input: existing approved results.csv, revision
`1855e313ae8bcd0330426e62c8e4cf15ce45077c`, SHA-256
`de1dc4322c2d686981da32f577bfb5ddce4d3f71dea8023e05acfba7250743b0`.
All international matches in the file are eligible for this separate calculation;
the approved nine World Cup manifests/imports are unchanged. The cutoff defaults
to the source's latest date, 2026-06-10, and can be explicitly reduced.

For matches in (cutoff - 1461 days, cutoff], weight each by
`2 ** (-age_days / 730)`. Fit independent Poisson recorded goals with:

```text
log(home_mean) = intercept + attack[home] + concede[away] + home_advantage
log(away_mean) = intercept + attack[away] + concede[home]
```

Home advantage is omitted at neutral venues. Maximize weighted log likelihood
minus `4 * sum(coefficient ** 2)` for attack, concede and home coefficients;
the intercept is unpenalized. Block Newton updates use fixed damping 0.5 and a
maximum absolute step 0.25, stopping below 1e-7 or after 400 iterations. No random
initialization, future results, FIFA rankings or scenario values are involved.

Offense is the midrank percentile of attack. Defense is the midrank percentile
of negative concede. Eligibility: at least eight matches in the window and a
latest match within 730 days. Reference population: every eligible national team
in the source, including opponents outside the 44-team UI catalog.

Form is descriptive recent performance against frozen expectations. Fit the
same model at cutoff - 365 days, before every form observation. For matches in
the following year, compute `(goal_difference - expected_difference) /
sqrt(home_mean + away_mean)`, with opposite signs for the opponents. Weight by
half-life 180 days, sum and divide by `5 + sum(weights)` to shrink sparse results.
Only matches between teams represented in the frozen model qualify. Require at
least three form matches plus attack/defense eligibility. Convert to midrank
percentiles among eligible form teams. Missing evidence returns null, never 50.
Ratings are rounded to two decimals; tied reference values receive equal ranks.

These are scores per recorded match, INCLUDING extra-time goals and EXCLUDING
shootout goals, not per-90 xG or official ratings. Coverage, tournament selection,
source omissions and sparse opponents limit interpretation. There are no
validated uncertainty intervals. All thresholds/hyperparameters are explicit
versioned design choices, not empirically proven universal constants.

### Validation and publication limits

Two disjoint 180-day holdouts end at cutoff - 365 days and cutoff. Each model is
fitted only through the preceding boundary. Report mean joint Poisson negative
log likelihood against a training-only global-goal-mean baseline. An additional
diagnostic applies pre-holdout form as opposing log-rate adjustments. No parameter
is chosen from holdout results. The diagnostic is NOT used by the prediction
engine or to replace Offense/Defense.

At the initial cutoff, opponent adjustment improves both held-out scores, but
adding Form worsens both. Therefore Form is displayed as descriptive recent
performance, not as proven incremental predictive information. Existing
prediction formulas, five explicit strength inputs and Monte Carlo semantics are
unchanged. Numerical range/repeatability are not claims of predictive calibration.

Reports include per-team counts, latest match, missing-data reasons and holdout
losses. The run ID hashes model version, cutoff, source checksum, ratings and
validation report. Refresh creates a new immutable cohort. If an import fails,
the old cohort remains intact. Cutoff/source dates are shown on Teams, so June
ratings are not represented as November evidence. Public deployment still needs
source permission and an explicit decision to publish experimental metrics.

Rollback must retain the new tables and data. A rollback application build must
remain compatible with the new Alembic head: an unmodified old build checks the
old head and will fail readiness. The migration downgrade locks and refuses
populated enrichment tables. Never delete history or prediction records to roll
back enrichment.

## SQL exports and verification

`001_fresh_database.sql` is generated offline from the unchanged historical Alembic
chain extended through head `b62d8e409a71`. Its final schema contains thirteen application
tables (`teams`, `competitions`, `matches`, `scenarios`, `predictions`, `users`,
`ranking_releases`, `ranking_observations`, `fifa_team_mappings`, `rating_runs`,
`team_ratings`, `user_sessions`, `auth_attempts`)
and `alembic_version`. Historical SQL creates then retires legacy
tables; it never seeds prototype records. No prototype seed artifact is supported.

Regenerate with `python scripts/database/export_football_sql.py --mode schema`,
using an explicit PostgreSQL dialect URL. Exporting opens no database connection.
Applying SQL is a separate operation, never part of an audit or export.

The forward retirement locks prototype tables, verifies ownership, rejects records
and drops with RESTRICT. A populated installation must be inventoried, backed up and
archived through a separately reviewed operation. Downgrade restores empty schema
only. Never execute schema SQL against persistent data without target verification.

### Read-only historical acceptance

`verify_historical_import.sql` uses SELECT statements inside a REPEATABLE READ,
READ ONLY transaction. It never imports, migrates, repairs, advances sequences or
writes records. `ON_ERROR_STOP` makes invalid states exit nonzero with failed-check
names. Database identity and Alembic head are reported; an optional expected database
name enables target assertion.

Default **current** mode permits absent editions, but each present approved edition
must be complete and consistent. The complete dataset contains 44 teams, nine competitions and 348 matches.

```sh
docker compose --env-file .env.local -p goalstats-service-local \
  -f docker/compose.local.yml exec -T postgres \
  psql -X -v ON_ERROR_STOP=1 -U goalstats -d goal_stats_service_local \
  < sql/verify_historical_import.sql
```

Explicit **complete** acceptance requires all nine editions, 348 matches and 44
shared team identities. With an already configured `psql` connection:

```sh
PGOPTIONS='-c goalstats.verify_complete=true -c goalstats.verify_database=goal_stats_service_local' \
  psql -X -v ON_ERROR_STOP=1 -f sql/verify_historical_import.sql
```

For the Docker invocation, place `-e PGOPTIONS='-c goalstats.verify_complete=true'`
after `exec` and before `-T postgres`. Complete mode fails if any approved edition is missing or incomplete.

Assertions cover edition/competition identity, counts, exact participant keys, goals,
date bounds, source namespace/revision/checksum/URL, score semantics, source labels,
duplicate identities and orphaned references. Expected facts mirror the checked-in
coverage evidence and are checked for drift by tests. Historical validation scopes
itself to the approved World Cup source and editions; other legitimate sources,
competitions and scenarios are not rejected.

The `preservation` result contains counts and deterministic full-record MD5 digests
for catalog, scenario and prediction tables, including IDs, timestamps
and provenance. Save this JSON before a transition and compare afterward. For an
automated assertion, supply that exact JSON as the session setting
`goalstats.verify_preservation` (for example through a properly quoted libpq
`options` value). Equality is enforced, including table names and row counts.
Without a supplied baseline, digests are evidence only; a single snapshot cannot
prove that earlier records were preserved. MD5 here is a change detector, not an
authenticity or security certificate.

No historical SQL INSERT generator exists. Real data uses the guarded Flask importer.
No prediction ratings are inferred from historical results. Source ordering/venue
limitations remain. Explicit historical `make seed` now invokes the guarded Flask importer; it does not execute these SQL exports. Dated local acceptance
is retained in [verification evidence](../data/verification/README.md#historical-catalog-acceptance).

### Artifact inventory

- `001_fresh_database.sql`: deterministic offline migration-chain export.
- `verify_historical_import.sql`: read-only historical evidence and preservation checks.

The approved seed workflow is `make seed DATASET=womens-world-cup` with explicit
target safeguards. There are no SQL data inserts replacing that importer.

The five additive enrichment tables hold FIFA releases/observations/mappings and
versioned rating runs/team snapshots. They do not replace historical tables. See
[Teams enrichment](database.md) for explicit imports.

Retirement revision `d91e6a4b208f` locks the three prototype tables, requires ordinary tables
owned by the current migration user in the current schema, rejects populated tables and
uses no CASCADE. Unexpected dependencies abort transactionally. Preserve external backups
and agree rollback before an authorized persistent upgrade; empty-schema downgrades cannot
recover removed data or justify bypassing a refusal.
