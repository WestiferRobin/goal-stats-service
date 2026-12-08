# TODO

## Required for Final Submission

- [x] Credential/session/API/security and legacy-record policies authorized by the 2026-12-07 authentication integration request; implemented contracts are documented in `docs/api.md`.
- [x] Include the intended documentation changes in the local integration change set; publication remains unauthorized.

## Gold Team Implementation Requirements

- [x] Add approved credential/session storage through preserving forward migrations.
- [x] Implement email/password registration, login, current-user verification and logout.
- [x] Implement session expiration/revocation and required request/credential abuse protections.
- [x] Derive scenario ownership from server identity and scope saved scenario/prediction access.
- [x] Apply the approved legacy ownerless-record policy without fabricated identities, assignments or data loss.

## Nikita PR #6 — Authentication Integration

Source: [PR #6](https://github.com/WestiferRobin/goal-stats-service/pull/6), `d71fde6`.
The 2026-12-07 integration request authorizes the policies below.

- [x] Merge locally while retaining PostgreSQL-only infrastructure, engine/services layout and ranking-query optimization.
- [x] Preserve registration/login/me/logout and scrypt hashing; enforce 15–128 character registration passwords and 24-hour PostgreSQL sessions.
- [x] Scope HttpOnly cookies to the complete API, Secure in production, SameSite=Lax; rotate/revoke login sessions and clear cookies on logout.
- [x] Add CSRF protections to unsafe browser requests and bounded PostgreSQL-backed credential abuse controls, compatible with multiple workers and production service-token middleware.
- [x] Require server-derived user identity for saved scenarios and predictions; enforce User A/User B isolation and hide legacy ownerless records without assigning or deleting them.
- [x] Preserve existing records through forward migrations and reject destructive downgrades; align SQL exports, migration-head/schema expectations and historical import tests.
- [x] Reconcile OpenAPI fingerprints, route inventories and startup tests with auth routes while preserving football payload contracts.
- [x] Add real-database auth, expiry/revocation, CSRF, abuse, guest/A/B and legacy-preservation tests; resolve the reported CI failure categories.
- [x] Update documentation and run focused tests, Ruff lint/format and mypy. Full certification, frontend integration and deployment remain deferred.

Focused integration result (2026-12-07): 730 distinct selected tests have passing results
(325 unit and 405 integration cases, including 35 auth HTTP cases and five auth migration
cases). The broad integration selection passed 403/405; two restarted-client fixtures
were corrected to retain their real session cookies, and all 52 auth/prediction follow-up
cases passed. The 354-case provider-free run overlaps 29 production integration cases;
these are counted only once. All 24 original PR #6 CI failures were mapped to current
paths and passed locally. Ruff lint, format (272 files), mypy (120 source files) and
Git whitespace checks passed. Full certification/coverage and frontend E2E were not run.

The single merge conflict in `src/main.py` retained PostgreSQL-only wiring, `engine.cli`
and `services.evaluation.base`, then added auth. 217 protected engine/evaluation/data/
pre-existing migration files and 15 infrastructure/settings/safety files are byte-identical
to the pre-auth baseline. Old football schema/spec fingerprints remain unchanged; an
additional complete auth OpenAPI fingerprint and four route entries cover the new API.
Login/logout also clear the retired narrow-path cookie. No persistent database, source
branch, frontend, remote or deployment was changed.

## Mehla PR #7 — Redis Removal Integration

Source: [PR #7 — Remove Redis dependency](https://github.com/WestiferRobin/goal-stats-service/pull/7) (`mehla-remove-redis`, reviewed at `85f52d47a5c5629c9d14495a0b3dc5b6682d0439`).

- [x] After PR #7 is merged to `master`, merge the updated `master` into `member/wes` without discarding the certified backend architecture, backtesting optimization, or unrelated team work.
- [x] Delete the accidental `export="test-$(...)"` assignment in `scripts/testing/test.sh`; verify no obsolete Redis password generation remains.
- [x] Retain the `engine/` imports and source layout from `member/wes` (in particular `engine.cli` instead of retired `football.cli`) while incorporating the PostgreSQL-only infrastructure changes.
- [x] Confirm Redis removal is complete in application wiring, settings, Python dependencies, local/test Docker Compose, development scripts, disposable test resources, and remaining active tests; distinguish intentional historical documentation from live dependencies.
- [x] Normalize unintended CRLF-only file changes without making unrelated formatting or logic edits.
- [x] Confirm the intended `/health` and `/ready` behavior after removing Redis: liveness unchanged; readiness checks PostgreSQL and required schema, returning `Healthy` (200) or `Unhealthy` (503). Update OpenAPI, fingerprints, tests, and documentation only to match the reviewed behavior.
- [x] Preserve PostgreSQL ownership, isolated disposable test sessions, source-pinning checks, migration/data-preservation protections, and existing API contracts; do not weaken test assertions, timeouts, coverage thresholds, or safety guards merely to obtain passing tests.
- [x] Integrate Nikita's authentication/session implementation with PostgreSQL-backed sessions and no Redis dependency; resolve inherited application wiring while retaining engine/evaluation imports. Her original branch remains unchanged.
- [x] Run `make test` and `make certify` on the final combined backend, plus relevant frontend normalized integration/E2E flows; investigate all regressions and preserve source/data integrity.
- [ ] Verify deployment environment, startup/readiness, and live application after the final authorized merge; do not infer deployment success from PR CI alone.

Integration review (2026-12-07): merged local `master` at `e44c247` into `member/wes`, resolving `src/main.py` with PostgreSQL-only wiring and the certified engine/evaluation imports. All 221 checked engine, evaluation, data, migration and SQL files remain byte-identical to the pre-merge baseline. Focused verification passed: 642 unit tests, 50 owned-PostgreSQL integration tests, Ruff lint/format, mypy and shell syntax checks. Schema fingerprints are unchanged; the aggregate OpenAPI fingerprint reflects the readiness contract update. No assertions, timeouts or coverage thresholds were relaxed.

At this integration checkpoint, full tests, certification, frontend E2E and deployment validation were deferred. The subsequent final certification below completes the local gates. Existing `.env.local` files with retired Redis keys require the documented configuration migration; this checkout was migrated during certification with a private ignored backup.

## Final Validation

- [x] Run make test and supported make certify against owned disposable infrastructure.
- [x] Verify backend registration uniqueness/hash handling, sessions, revocation and guest/User A/User B isolation in owned PostgreSQL.
- [x] Rehearse migration preservation and rollback guards with legacy and authentication fixture records.
- [x] Verify all 17 football contracts and joint frontend workflows remain compatible.
- [x] Reconcile documentation with implemented behavior and review local production configuration, image behavior and deployment risks.
- [ ] Verify hosted TLS, credentials, provider readiness and live application under a separately authorized deployment.

## Known Limitations

- Frontend session/CSRF transport and final local full-stack certification passed; hosted deployment remains unverified.
- Legacy ownerless records are retained but inaccessible; no automatic claim/reassignment workflow exists.
- Credential IP limits use the connection address, not untrusted forwarding headers; validate shared gateway capacity before release.
- Previously hand-aligned database schemas must be inspected before migration; never stamp or delete records to bypass a mismatch.
- Strict historical evidence and 1991 numeric-model validation remain limited; unavailable accuracy must not be fabricated.
- Source migration head and dated test results do not attest live database or hosted deployment state.
- Source-inclusive certification currently depends on the supported macOS read-only mounting facilities.

## Future Improvements

- Additional scientific evidence/calibration and live-data support need separate scope and validation.
- Account management/recovery, extra roles and alternate session infrastructure are outside current requirements.

See [architecture](architecture.md), [API reference](api.md),
[Gold Team guide](development.md#gold-team-implementation-guide) and [testing](testing.md).
Backend/frontend authentication integration and final local application certification are complete. Hosted deployment remains pending.

## December 7, 2026 — Final full-stack certification

- `make test` passed 2,034 tests (five pinned-source tests intentionally reserved for certification), including lint/format, strict mypy and owned-resource cleanup.
- Full `make certify` passed all 2,039 cases: 1,489 unit and 550 integration; no failures, errors or skips. Coverage: statements 4,991/5,139 (97.120062%); branches 1,284/1,380 (93.043478%); combined 6,275/6,519 (96.257095%), exceeding the unchanged combined 95% gate.
- The first full certification exposed a stale pinned-source fixture that attempted an anonymous save. It now registers/logs in a real owner, preserves credentials/sessions through imports, verifies a guest restart is denied, restores the same session, and asserts the removed Redis cache is absent. All import/schema/data-preservation assertions remain. No backend application code changed.
- Migration, 35 auth HTTP cases, five auth migration cases, all football/research contracts and PostgreSQL-only configuration passed. Production image build/smoke verified non-root execution, CA/source inclusion, private-file exclusion, health/readiness and security responses using no external database.
- Integrated frontend passed 535 unit/component tests, 52 lifecycle/configuration checks, 11 runner-safety checks, two Compose checks, 54 normalized browser cases, five real-account browser cases and 36 default browser cases; lint, typecheck and production builds passed. Repeated runs are not additional distinct tests.
- An external Docker Desktop update interrupted the first `make test`; an unchanged fresh run passed. All attempts remain recorded. The private local configuration's two retired Redis keys were removed with other bytes preserved and an ignored private backup; no existing database was connected or changed.
- Reviewed migration locks/downgrade guards, shared gateway IP throttling, TLS/secrets/origin requirements and hosted timeout risks. Live deployment validation remains unchecked above; no push, master merge or deployment occurred.
- Consolidated HTML report, exact timings, coverage XML/JSON/JUnit, screenshots and preservation receipts: sibling directory `goalstats-full-certification-2026-12-07/report.html` (local evidence, not published).

## December 7, 2026 — Release qualification

- Verified certified baseline, fetched remote references and reviewed master divergence and teammate preservation. No release operations performed.
- Corrected deployment documentation to require the explicit trusted frontend origin. Frontend native/Docker launchers now supply their advertised loopback origin; gateway security is unchanged.
- Release and academic qualification remain BLOCKED on provider configuration/revision evidence, backup and isolated restore rehearsal, and final rubric deliverables (including personal reflections and Canvas requirements).
- See [release gate](release.md). Consolidated local report: sibling `goalstats-release-readiness-2026-12-07/report.html`; original full certification evidence is preserved.

## December 7, 2026 — Manual registration acceptance

- Investigated browser registration rejection with the frontend: the 403 originated in the Next gateway's development origin comparison, not Flask or PostgreSQL.
- Backend authentication/CORS/application code remains unchanged. Revalidated through actual browser/database integration and an isolated production-mode Docker runtime; see frontend regression runner and sibling `goalstats-registration-fix-2026-12-07/` evidence.
- Keep production CSRF, ownership, service-token and cookie protections unchanged; hosted release gates remain pending.
- Focused backend authentication unit verification: 28 passed. Production-mode runtime migration, readiness, browser authentication and Secure cookies passed against a newly owned PostgreSQL database; no backend application changes were necessary.

## Approved guest policy — December 7, 2026

- [x] Compare prior public-interaction requirements and record the approved stricter [access policy](access-policy.md).
- [x] Protect selections, filters, details, calculations and saved workflows across four preview views; preserve the other six views.
- [x] Enforce sessions independently in Flask and forward credentials through the existing gateway.
- [x] Reset Teams alongside other feature state on logout, expiry and account changes.
- [x] Complete focused backend and real-browser regression evidence: 344 backend integration tests, 573 frontend unit tests, 7 real account/policy cases, 54 normalized feature cases, 36 default regressions, and both launcher/origin checks passed. Lint, formatting, type checks and production build passed.

- [x] Correct saved-scenario Save readiness: wait for the team catalog before validation/PATCH; deterministic delayed-catalog regression preserves the no-replay guarantees.
