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
