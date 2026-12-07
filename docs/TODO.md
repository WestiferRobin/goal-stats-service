# TODO

## Required for Final Submission

- [ ] Approve credential/session/API/security and legacy-record policies before implementation.
- [ ] Include the intended documentation changes in the eventual reviewed submission change set.

## Gold Team Implementation Requirements

- [ ] Add approved credential/session storage through preserving forward migrations.
- [ ] Implement email/password registration, login, current-user verification and logout.
- [ ] Implement session expiration/revocation and required request/credential abuse protections.
- [ ] Derive scenario ownership from server identity and scope saved scenario/prediction access.
- [ ] Apply the approved legacy ownerless-record policy without fabricated identities, assignments or data loss.

## Mehla PR #7 — Redis Removal Integration

Source: [PR #7 — Remove Redis dependency](https://github.com/WestiferRobin/goal-stats-service/pull/7) (`mehla-remove-redis`, reviewed at `85f52d47a5c5629c9d14495a0b3dc5b6682d0439`).

- [x] After PR #7 is merged to `master`, merge the updated `master` into `member/wes` without discarding the certified backend architecture, backtesting optimization, or unrelated team work.
- [x] Delete the accidental `export="test-$(...)"` assignment in `scripts/testing/test.sh`; verify no obsolete Redis password generation remains.
- [x] Retain the `engine/` imports and source layout from `member/wes` (in particular `engine.cli` instead of retired `football.cli`) while incorporating the PostgreSQL-only infrastructure changes.
- [x] Confirm Redis removal is complete in application wiring, settings, Python dependencies, local/test Docker Compose, development scripts, disposable test resources, and remaining active tests; distinguish intentional historical documentation from live dependencies.
- [x] Normalize unintended CRLF-only file changes without making unrelated formatting or logic edits.
- [x] Confirm the intended `/health` and `/ready` behavior after removing Redis: liveness unchanged; readiness checks PostgreSQL and required schema, returning `Healthy` (200) or `Unhealthy` (503). Update OpenAPI, fingerprints, tests, and documentation only to match the reviewed behavior.
- [x] Preserve PostgreSQL ownership, isolated disposable test sessions, source-pinning checks, migration/data-preservation protections, and existing API contracts; do not weaken test assertions, timeouts, coverage thresholds, or safety guards merely to obtain passing tests.
- [ ] Confirm runtime compatibility with Nikita's authentication/session implementation after its separately authorized integration. Source review at `d71fde6` confirms PostgreSQL-backed `user_sessions`; the auth service has no Redis dependency. Her branch still has inherited Redis application wiring and retired imports that must be reconciled during that future merge.
- [ ] Run `make test` and `make certify` on the final combined backend, plus relevant frontend normalized integration/E2E flows; investigate all regressions and preserve source/data integrity.
- [ ] Verify deployment environment, startup/readiness, and live application after the final authorized merge; do not infer deployment success from PR CI alone.

Integration review (2026-12-07): merged local `master` at `e44c247` into `member/wes`, resolving `src/main.py` with PostgreSQL-only wiring and the certified engine/evaluation imports. All 221 checked engine, evaluation, data, migration and SQL files remain byte-identical to the pre-merge baseline. Focused verification passed: 642 unit tests, 50 owned-PostgreSQL integration tests, Ruff lint/format, mypy and shell syntax checks. Schema fingerprints are unchanged; the aggregate OpenAPI fingerprint reflects the readiness contract update. No assertions, timeouts or coverage thresholds were relaxed.

Full `make test`, `make certify`, frontend E2E, authentication integration and deployment validation are explicitly deferred. Existing `.env.local` files with retired Redis keys need the documented configuration migration; no private configuration or existing provider was changed.

## Final Validation

- [ ] Run make test and supported make certify against owned disposable infrastructure.
- [ ] Verify registration uniqueness/hash handling, sessions, revocation and guest/User A/User B isolation.
- [ ] Rehearse migration preservation and rollback guards with existing fixture records.
- [ ] Verify all 17 football contracts and joint frontend workflows remain compatible.
- [ ] Reconcile documentation with implemented behavior and verify authorized deployment configuration/readiness.

## Known Limitations

- `users` contains identity/timestamp only; an ownership foreign key does not enforce authorization.
- Current saved APIs are shared; no end-user credential or session workflow exists.
- Strict historical evidence and 1991 numeric-model validation remain limited; unavailable accuracy must not be fabricated.
- Source migration head and dated test results do not attest live database or hosted deployment state.
- Source-inclusive certification currently depends on the supported macOS read-only mounting facilities.

## Future Improvements

- Additional scientific evidence/calibration and live-data support need separate scope and validation.
- Account management/recovery, extra roles and alternate session infrastructure are outside current requirements.

See [architecture](architecture.md), [API reference](api.md),
[Gold Team guide](development.md#gold-team-implementation-guide) and [testing](testing.md).
Authentication and final application validation remain pending.
