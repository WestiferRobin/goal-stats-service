# Backend deployment

Local Make commands and Compose remain unchanged. Production uses injected environment
variables, external PostgreSQL, and Gunicorn; it never reads `.env.local`.
The default Docker image serves the API. Named `runtime` and `tooling` targets remain available.
The production build downloads only the approved immutable `results.csv`, verifies its
SHA-256 against the manifest, and packages it at `/app/data/bootstrap/results.csv`.
Unrelated raw data and local credentials remain excluded. A download/checksum failure
fails the build. Runtime and tooling targets still exclude the historical raw CSV.
The reviewed FIFA snapshot is copied byte-for-byte into
`data/bootstrap/fifa-enrichment-v1`. Its pinned manifest hash and all referenced
index/response hashes are verified during the production build and every bootstrap.
No FIFA acquisition runs during build or startup; private `.host-sessions` files
remain outside the build context. Bootstrap calculates the existing O/D/F model
from the packaged historical CSV at the frozen 2026-06-10 cutoff.

## Local Docker execution

From the backend root, run `make setup` then `make deploy` with Docker running and private local configuration prepared. Deploy builds the application, starts owned PostgreSQL, applies migrations and starts Docker Flask. It does not deploy to Render or seed historical data. Stop host Flask before switching modes. `make stop` preserves the database volume. See [development](development.md) and [database imports](database.md#historical-imports).

## Render settings

| Setting | Value |
| --- | --- |
| Service / runtime | Web Service / Docker |
| Repository | `WestiferRobin/goal-stats-service` |
| Branch | Approved branch containing these changes; `master` after merge |
| Root directory | Leave blank (repository root) |
| Dockerfile / context | `./Dockerfile` / `.` |
| Build command | None; Render builds the Dockerfile |
| Docker Command | `/bin/sh /app/scripts/deployment/start.sh --bootstrap --confirm-production` |
| Pre-Deploy Command | Leave blank, including on Free |
| Health check path | `/ready` |
| Region | Near external PostgreSQL |
| Disk | None |
| Auto-deploy | Off initially; manually deploy the reviewed commit |
| Compute | Free for initial preview; paid compute for sustained availability |

The bootstrap procedure below works on Free without shell access or one-off jobs.
Verify current plan memory, idle behavior and availability limits before release;
production workload capacity has not been certified. References:
[Docker](https://render.com/docs/docker), [deploys](https://render.com/docs/deploys),
[Free limitations](https://render.com/docs/free).

## Environment variables

Set these in Render Environment settings. Examples contain no real credentials.

| Variable | Value |
| --- | --- |
| `APP_ENV` | `production` |
| `DATABASE_URL` | `postgresql+psycopg://goalstats_app:REPLACE_ME@db.example.com:5432/goalstats?sslmode=verify-full&sslrootcert=system` |
| `BOOTSTRAP_EXPECT_HOST` | Exact full external database hostname from the Render database page; must equal the URL host |
| `BOOTSTRAP_EXPECT_DATABASE` | Exact database name from the Render database page; must equal the URL database |
| `SERVICE_API_TOKEN` | Random secret, at least 32 printable ASCII characters, no whitespace |
| `OPENAPI_ENABLED` | `false` |
| `LOG_LEVEL` | `INFO` |
| `FLASK_SKIP_DOTENV` | `1` |

Let Render supply `PORT` (normally `10000`); Gunicorn and Docker health checks use it,
with fallback `8000`. Do not set local `APP_PORT`, `HOST_APP_PORT`, or `POSTGRES_PORT`. `API_FOOTBALL_KEY` is unnecessary for the current API.

Generate the token privately: `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`.
Store it in deployment secrets, never source control or browser configuration. Production
startup and the migration CLI reject a missing/invalid token. Redis and its cache
environment variables are no longer used; readiness depends on PostgreSQL and schema.

URL-encode provider credentials. PostgreSQL accepts `postgresql://` and
`postgresql+psycopg://`, not `postgres://`, with only supported TLS query parameters.
The Docker image sets `SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt` and
`SSL_CERT_DIR=/etc/ssl/certs` so psycopg-binary's bundled OpenSSL uses Debian's
existing CA trust store for `sslrootcert=system`. Its compiled-in paths can point
outside Debian's certificate directories. No Render environment change is needed;
keep `sslmode=verify-full&sslrootcert=system` and do not override these image defaults
with nonexistent paths. HTTPS source downloads use Python's separate OpenSSL library,
so a successful download alone does not prove libpq can find its trusted roots.

For a private CA, mount a secret certificate and replace `sslrootcert=system` with its
absolute readable path, such as `/etc/secrets/postgres-ca.pem`. Allow Render
through provider firewalls and check provider connection limits.

**Use Render PostgreSQL's external URL for bootstrap**, including its full hostname.
Render's internal endpoint does not support `verify-full`; do not downgrade to
`sslmode=require` or bypass the cloud-import guards. Allow the web service's outbound
addresses in the database's external access rules. See
[Render PostgreSQL connections](https://render.com/docs/postgresql-creating-connecting).
The expected host/database must be independently copied from the intended database,
not guessed or replaced with local values. No local `.env.local` or Mac import is needed.

## Database and migrations

Provision a durable PostgreSQL database (17 matches local) and a role allowed to create
and alter its application tables. Use a direct database endpoint for migrations.
Alembic initializes a fresh database; no SQL import or revision stamping is needed.
Never run the fresh-database SQL export against an existing installation.

For existing data, verify backups and inspect the current revision and legacy tables
before deployment. Retirement migrations refuse populated legacy tables, unexpected
ownership, or dependencies. Resolve refusals separately; do not delete records or stamp
over failures. Database timeouts are bounded, so lock contention may abort migrations.
Do not run concurrent migration jobs/deploys.

Ownership preparation at `e42b7c19a603` requires coordinated deployment: old
readiness rejects the new head, and new ORM reads require the new schema. Use a
rehearsed maintenance window and verified backup; drain traffic before migration
and start the matching application after success. The default command only serves;
`--migrate` and `--bootstrap --confirm-production` migrate before Gunicorn starts.
The additive DDL/index can block reads or writes, and the 3-second statement
timeout can abort it. No zero-downtime guarantee is made. Downgrade refuses populated
users or ownership. See the [ownership plan](database.md#migration-preservation).
Service-token checks remain active. Authentication additionally scopes saved-record
visibility to verified owners; legacy ownerless records remain stored but inaccessible.

### Automatic production bootstrap (Free or paid)

Leave Pre-Deploy Command blank. Set **Docker Command** exactly to:

```sh
/bin/sh /app/scripts/deployment/start.sh --bootstrap --confirm-production
```

The single startup process (never Gunicorn workers):

1. Requires production configuration, explicit confirmation, exact target identity, and
   verified TLS. Validates all nine source selections before making database changes.
2. Takes the historical importer lock and runs Alembic `upgrade head` with existing guards.
3. Imports only when all five catalog/scenario/prediction tables are empty (users may
   exist), using the existing cloud-safe importer for 1991, 1995, 1999, 2003, 2007, 2011, 2015, 2019, and 2023.
4. Requires exactly 44 historical teams, nine competitions, and 348 matches. Verifies
   every match's facts, participant links, edition and provenance against the pinned source.
   Edition match counts are 26, 26, 32, 32, 32, 32, 52, 52, and 64.
5. Uses the existing FIFA importer to insert or verify the approved 96 releases,
   16,525 observations, 44 identity mappings, and 44 team ratings in one rating run.
   Existing matching rows are preserved; conflicting observations, projections,
   mappings, rating provenance or ratings abort the transaction. Other valid cohorts
   are retained. The existing experimental model and prediction mathematics are unchanged.
6. Commits and then replaces the startup process with Gunicorn.

Migrations and all imports share one outer PostgreSQL transaction; importer transactions
use savepoints. Import/verification failures roll back the whole bootstrap, including
earlier editions and newly applied migrations. No success is logged before commit.
Raw exceptions/credentials are suppressed. A lost commit acknowledgment stops startup;
the next attempt verifies whatever actually committed.

On repeat deployments, a complete catalog is verified without historical reimport.
Enrichment inputs are verified and recalculated before connecting, then the approved
cohort is checked by the existing importer without updates to matching records.
Existing scenarios, predictions and separately attributed team ratings are retained.
Partial, conflicting, extra, or altered historical records are refused without repairs
or deletion. An unrelated table in the target schema also blocks bootstrap. Resolve
such failures explicitly; never reset a populated database to force startup.

Keep one service instance and serialize deployments. A competing historical or FIFA import
causes safe refusal; retry after it finishes. Catalog writes are locked while bootstrapping.
Enrichment writes are also locked. Missing/corrupt FIFA evidence fails before migrations;
an enrichment conflict rolls back any migrations or historical inserts from that startup.
Allow time for rating computation before the listener starts; the run is synchronous.
Old instances may serve reads during deployment, so schema changes must remain compatible.
Gunicorn never starts on failure. `/ready` checks database/schema readiness;
the detailed historical verification runs at each bootstrap, not on every health probe.

Without startup arguments the image only serves; `--migrate` remains available for
explicit migration-only startup. Local Make/Compose commands never use bootstrap.
Verify the selected database plan’s retention/expiration policy; use a durable plan for retained data.

## Bootstrap failure diagnostics

A bootstrap failure exits before Gunicorn and prints only a fixed category, for example:
`Production bootstrap failed; no startup authorized. Category: TLS certificate verification failure.`
No exception text, connection URLs, credentials, hostnames, or database names are printed.

| Category | Check privately in Render settings or the database dashboard |
| --- | --- |
| Database connection or DNS | Endpoint availability, DNS, external access rules and connection limits |
| PostgreSQL authentication | Configured credentials and database role access |
| Database TLS transport verification | The cloud guard did not confirm TLS in `pg_stat_ssl`; investigate transport configuration without bypassing the guard |
| TLS certificate verification | Full external hostname and trusted CA; retain `verify-full` |
| Identity: configured hostname/database name | Compare `BOOTSTRAP_EXPECT_HOST` / `BOOTSTRAP_EXPECT_DATABASE` privately with the corresponding URL fields; failure occurs before connecting |
| Identity: connected driver hostname | Requested libpq hostname differs from the independently expected hostname; inspect connection overrides, not resolved IPs |
| Identity: connected database name | `current_database()` differs from the independently expected database |
| Identity: connected user | `session_user` differs from the URL username; verify the login/session authorization without relaxing the check |
| Alembic migration | Role permissions, lock contention and existing legacy migration guards |
| Historical import | Approved source and importer safeguards; do not reset existing data |
| Catalog verification | Missing, extra or conflicting historical records; resolve separately without automatic repair |

Additional categories distinguish invalid production/target/TLS configuration, source
validation, database safety guards (including a competing importer or unrelated tables),
and transaction completion. Driver authentication/TLS/connection failures take precedence
over the active stage. Other errors report the stage that failed, not an inferred root cause.
The original generic message cannot identify which category caused a previous deployment.
Likewise, the older `database identity mismatch` label cannot identify which comparison
failed; the TLS transport guard also previously fell back to that label. New identity labels distinguish all five comparisons without logging their values.
Psycopg's `info.host` (`PQhost`) retains the requested hostname when `host` and
`hostaddr` are supplied; DNS resolution is reported separately in `info.hostaddr`.
It is a connection-parameter check, not independent server authentication. Cloud
`verify-full` authenticates that hostname; the SQL checks verify database and user.
A Render proxy or DNS alias alone is not justification to remove the hostname check.
See [PostgreSQL connection status](https://www.postgresql.org/docs/current/libpq-status.html).

The user guard compares `session_user` to the URL username. `current_user` is the
effective privilege role and may differ after `SET ROLE`; that alone is not a login
identity mismatch. A different session user remains rejected, even when its effective
role matches the configured username. This does not grant privileges or change roles;
PostgreSQL permissions and migration/import safeguards still apply.
See [PostgreSQL SET ROLE](https://www.postgresql.org/docs/current/sql-set-role.html).

Do not disable TLS verification or migration guards to resolve a failed startup.

## Authenticate goal-stats-app

Production requires `Authorization: Bearer <SERVICE_API_TOKEN>` on every method except
GET, HEAD, and OPTIONS. Missing/incorrect credentials return 401 before domain handlers.
Initial unfiltered catalog reads and health endpoints stay public. Detail/filter reads,
calculations and saved records independently require a valid user session in every
environment; the service token does not bypass this. See [access policy](access-policy.md).

Set these **server-only** variables in the frontend deployment:

```text
FOOTBALL_API_BASE_URL=https://YOUR-SERVICE.onrender.com
SERVICE_API_TOKEN=<same secret as backend>
GOALSTATS_APP_ORIGIN=https://<approved-production-domain>
```

The frontend proxy appends `/api/v1`. Its server-side fetch helper must set the backend
header itself, replacing any browser-provided Authorization value:

```ts
const headers = new Headers(existingHeaders);
headers.set('Authorization', `Bearer ${process.env.SERVICE_API_TOKEN}`);
// Pass headers to the existing backend fetch, preserving method/body handling.
```

Never use a `NEXT_PUBLIC_` variable or expose the token to the browser. The proxy must
enforce intended user permissions before forwarding mutations: this token authenticates
the frontend server, not individual users. Browser calls remain same-origin through the
proxy; no backend CORS change is required. The frontend gateway enforces the trusted browser origin and CSRF header; Flask
remains authoritative for user identity and ownership.

## Deployment verification

After the approved changes are pushed and Render builds the selected commit:

1. Logs must show Gunicorn listening on `0.0.0.0:<PORT>` without worker boot errors.
2. `curl -i https://YOUR-SERVICE.onrender.com/health` must return `200 Healthy`.
3. `curl -i https://YOUR-SERVICE.onrender.com/ready` must return `200 Healthy`.
   Database/schema failure returns `503 Unhealthy`.
4. Logs must report `44 teams, 9 competitions, 348 matches verified`. Catalog teams and
   competitions endpoints must return all 44 teams and all nine editions; empty is a failure.
5. POST JSON `{}` to `/api/v1/scenarios` without authentication: expect 401.
   Through the frontend proxy with a valid user session and CSRF header, expect 400
   validation failure. A service token alone still returns 401; a missing CSRF header
   is rejected with 403. These checks do not create records.
6. Exercise a valid workflow through the frontend using authorized test data.

Local tests/builds do not verify Render networking, provider credentials/TLS, or frontend
integration. Record the deployed commit and actual results before declaring it operational.

## Planned account release boundary

SERVICE_API_TOKEN authenticates the calling application, not an end user.
Backend user sessions, CSRF, credential limits and ownership checks are implemented.
The integrated frontend gateway implements [the authentication contract](api.md#authentication-and-saved-record-access). Validate HTTPS/Secure cookies, trusted browser-origin handling,
session forwarding, shared proxy-IP throttling and private-cache clearing in that integration.

Migrations, backend ownership checks and frontend session behavior must be released
together or under an explicitly reviewed compatibility plan; an old anonymous write
path must not remain available during private-account cutover. Rehearse preservation
and rollback guards on disposable infrastructure. Final release validation follows
implementation; these instructions are not a claim of current Render/Vercel readiness.
See [Gold Team guide](development.md#gold-team-implementation-guide) and [TODO](TODO.md).

## Explicit PostgreSQL TLS and import targets

Factory/CLI/Alembic execution reads an explicit `DATABASE_URL`; it never falls back
to `.env.local`. Direct `python src/main.py` remains the separate local-development
entry point. Cloud jobs must inject credentials via deployment secrets and set
`FLASK_SKIP_DOTENV=1` when using the Flask executable.

The shared URL validator allows only `sslmode`, `sslrootcert`, `sslcert`, and `sslkey`
query parameters. Supported explicit modes are `disable`, `require`, `verify-ca`,
and `verify-full`. Verification modes require an explicit CA; certificate paths must
be absolute POSIX paths for the application container, except `sslrootcert=system`
with `verify-full`. Client certificate and key must be supplied together. Actual file
availability and certificate validity are enforced by libpq at connection time.
Unknown/duplicate parameters, relative paths, host/service overrides and implicit
TLS fallback modes (`allow`/`prefer`) are rejected. Local URLs without TLS query parameters
retain their existing behavior; explicitly requested TLS disables GSS preference so TLS is actually used.

Cloud imports require `verify-full`, which verifies both the certificate chain and
hostname, plus `--confirm-production` and exact expected host/database flags.
This follows [PostgreSQL's TLS guidance](https://www.postgresql.org/docs/current/libpq-ssl.html).
These safeguards are independent of `APP_ENV`, and apply to dry-runs too. SQLAlchemy
hides parameters and CLI errors suppress raw connection/driver messages. Migrations
and imports share `DatabaseSettings` and the same engine construction. The importer
checks schema readiness but never migrates automatically.

See [historical import operations](database.md#historical-import-operations) for local
and cloud one-off commands. No production credentials belong in the repository.

Legacy configuration conversion and host-session discovery are retired. Old secret-file
names remain ignored by Git; they do not authorize a runtime target. `APP_ENV=dev` remains
an explicitly injected application label for compatibility, with no separate DEV lifecycle.
