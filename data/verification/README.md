# Historical verification evidence

The canonical Phase 2 review is [Task 2 acceptance](README.md#historical-catalog-acceptance)
(2026-11-13): nine-edition source verification, bounded authoritative comparisons,
accepted current statistics definitions and explicit validation limitations. Supporting evidence:
[fixture comparisons and discrepancy ledger](historical-comparisons.md) and
[independent calculations](source-calculations.md). These supplement, and do not
replace, the original regression artifact below.

[womens-world-cup-coverage.json](womens-world-cup-coverage.json) records verification
of the pinned Mart Jürisoo CSV on 2026-10-11. All nine selections pass: **348 matches,
44 distinct participants, 1,081 goals**. The full source has 11,650 rows. Its revision
and SHA-256 are fixed in every manifest and the coverage artifact.

## Prepared contract schema

Each manifest in `../womens-world-cup/` retains the existing 2023 field structure. The logical
prepared contract joins a manifest to its coverage `editions` entry by `dataset_id`.
The companion entry declares exact sorted `participants`, `participant_count`,
`total_goals`, date bounds, match count, `fixture_sha256`, `score_basis`,
`home_away_policy: preserve_source_order`, `identity_policy: source-record-key-v1`,
`approval_status: approved_pinned_basic_results` and `runtime_supported`.

When this evidence was generated, only 2023 was supported by the runtime importer.
The artifact’s `runtime_supported` values preserve that historical state and are not
the current runtime allowlist. They have not been rewritten.

The current importer validates all nine approved editions: 1991, 1995, 1999, 2003,
2007, 2011, 2015, 2019 and 2023. It joins each manifest to typed approval metadata
and validates participants, goals, ordering and identity policy. The existing 2023
manifest and source-record-key algorithm remain unchanged.

The pinned source covers nine editions; runtime support does not mean they have
been imported. The [2026-10-08 local acceptance](README.md#historical-catalog-acceptance)
observed a 2023-only catalog: 32 teams, one competition and 64 matches. That is a
historical observation, not a statement of current database contents. Current
database state was not inspected during this review; environments may contain
different imported editions. Additional editions require explicit authorized
imports; startup imports nothing.

## Reproduce the read-only source verification

From the repository root, with development dependencies installed and the exact
pinned CSV in `data/raw/martj42-womens-results/1855e313ae8bcd0330426e62c8e4cf15ce45077c/results.csv`:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -B scripts/database/verify_historical_contracts.py
```

An optional positional file path selects source bytes, never an alternate manifest,
revision or checksum. Missing or mismatched bytes fail; this tool does not download,
rewrite evidence, access PostgreSQL, or import records. It checks UTF-8 decoding,
headers, all source-row dates and nonnegative SMALLINT scores, required fields,
neutral values, selection boundaries, complete World Cup coverage, exact participant
sets, goal totals, repeated/reversed associations and contradictory fixture facts.
Failures identify the source ordinal for malformed or duplicate rows.

Each fixture digest hashes UTF-8 compact JSON (`ensure_ascii=False`, sorted object
keys, separators comma/colon), containing full selected row dictionaries sorted by
`date`, `home_team`, `away_team`. It preserves source labels, scores, home/away order,
city/country and neutral fields while being independent of CSV row order. Combined
with the pinned full-file checksum, this detects fixture changes even when counts
and total goals still agree. It is a reproducibility check, not independent proof
that every upstream fact is correct.

`make test` is the standard automated verification command. Its synthetic fixtures
exercise rejection paths without depending on the pinned raw CSV. It also validates
all nine tracked manifest/coverage pairs and current nine-edition runtime support.
The source verifier preserves the original evidence flags while checking source facts.

## Identity, semantics and limitations

All 44 source labels are retained. No reviewed aliases are needed or registered.
The coverage artifact records the reviewed external names (China PR, Chinese Taipei,
Korea DPR, Korea Republic, USA and Côte d'Ivoire); these are not automatic mappings.
China/Taiwan and England/Scotland remain distinct. No unresolved source-label identity
was found among the selected records.

Scores include extra time and exclude shootout goals. Home/away order and optional
venue/neutral values retain source semantics. No stadium, stage, regulation-time
split, shootout details, rankings or prediction ratings are fabricated or certified.

Secondary references in the artifact describe **prior conversation audit evidence**,
not a comparison rerun by this verifier. That audit reported agreement on all 348
dates, participant pairs and scores after accounting for source ordering. Secondary
agreement is not official FIFA certification, and source independence is not proven.
Ordering and city/country disagreements remain unresolved; no source bytes are changed
to reconcile them. Approval is limited to the pinned basic-results contract.

The exact pinned CSV is committed and included in fresh clones; local seeding reads
it from the repository. Other raw sources remain ignored. `data/raw/` is excluded
from Docker build contexts; the production image separately downloads and verifies
the approved source. Prototype inputs remain separate. This read-only verification
does not import records or migrate a persistent database.

## Explicit historical seeding

`make seed DATASET=womens-world-cup DRY=true` previews all nine editions.
Use `DRY=false` to write, or select an individual ID such as `womens-world-cup-2023`.
Omitted `DRY` means `false`; empty/other values and legacy `DRY_RUN` are rejected.
Contracts remain in `data/womens-world-cup/`, with pinned source in `data/raw/`.
The command requires prepared infrastructure and schema; it never starts services,
migrates or selects prototype data. Each edition commits separately, so earlier
commits survive later failure and unchanged imports can be safely retried. Dry-run
team estimates are edition-local, not additive. Startup imports nothing.
See [seed prerequisites, safeguards and reporting](../../docs/database.md#historical-imports) for the full contract.

## Verification receipts

These dated observations are retained independently of current runtime instructions.
Full original reports, exact inventories, limitations and uncommitted additions are
preserved in the separate `goalstats-handoff-evidence-2026-12-03/documentation-before-consolidation.zip` handoff bundle.

- Historical import acceptance, October 8, 2026: 64 selected matches, 32 teams and one competition; repeated import reported 64 unchanged matches. Preserved SQL digest: `fb1d44d3c2278cf02c2ef27a976e9bc8`. The then-current suite recorded 453 tests in 25.36 seconds. This predates the current architecture.
- October 11, 2026: source-inclusive focused acceptance recorded 546 tests; the standard suite recorded 861 tests. OpenAPI preservation digest: `3d01a9d6b8d1730ed7661b306ab516991209b5de5d1d1877dd5217a17e38b22b`. Persistent row digests were unchanged; this was not a new persistent import.
- October 12, 2026: seed dispatch recorded 105 host checks; the standard suite recorded 903 tests and eight container-skipped GNU Make cases that passed separately on the host. Reimports, conflicts, wrong targets, stale schemas and per-edition preservation were covered.
- October 14, 2026: the coverage baseline was 87.942029% combined statement/branch coverage. Subsequent coverage additions passed the unchanged 95% gate. [Baseline gaps](coverage-gap-baseline.csv), [results](coverage-gap-results.csv) and [added cases](coverage-additions.csv) preserve module-level evidence; coverage is not a proof of correctness.
- October 15, 2026: the source-inclusive host certification recorded 1,143 tests (813 unit, 330 integration), zero skips/deselections; standard testing recorded 1,142 tests and one intentional pinned-source deselection. Both passed static checks and cleanup. Earlier 1,107-test host-run receipts excluded the pinned-source case and must not be described as source-inclusive certification.
- Retirement verification retained 345 focused checks, 974 full-suite passes and eight host-only Make checks during preparation; backend removal recorded 135 focused checks, nine migration checks and 885 full-suite passes. These counts describe earlier code. [The original baseline](item-action-retirement-baseline.json) retains historical paths and identities; current migration refusal behavior belongs in [database](../../docs/database.md#migration-preservation).
- November 13, 2026: architecture acceptance at runtime commit `d8d7452138431570cece9c1d8cdafa338d41cb0b` recorded 16 then-current application operations, 1,636 tests and one deselection in 295.38 seconds. There are now 17 operations. Warm local median read observations were approximately 0.82ms for teams, 0.61ms for competitions and 2.76ms for a 50-match page; these were not production load benchmarks.

### Team enrichment

November 15, 2026: 96 ranking releases, 16,525 observations and 44 catalog mappings
were reported. Forty-three teams had all three experimental ratings; Equatorial Guinea
remained insufficiently evidenced. Repeat application inserted no observations or ratings.
The backend recorded 1,655 passes/one deselection; frontend unit checks recorded 307 passes,
with 15 normalized and nine Home/Demo browser checks. Original catalog/saved row hashes
were unchanged. These are historical observations, not current database contents.

[Team CSV](teams-enrichment-2026-11-15.csv) and [provenance/results JSON](teams-enrichment-2026-11-15.json)
preserve detailed evidence. Held-out mean joint Poisson NLL (global / opponent-adjusted /
Form diagnostic) was 3.539238 / 3.159408 / 3.213133 for 338 matches ending June 10, 2025,
and 4.135178 / 3.306850 / 3.327796 for 360 ending June 10, 2026. Form did not improve either
holdout. Ratings remain dated, experimental, without calibrated uncertainty or general
accuracy guarantees; FIFA source-use permission is not established by acquisition.

### Historical catalog acceptance

The project owner accepted the implemented statistical definitions and bounded validation scope.
This is not individual contributor or instructor sign-off, independent verification of every fixture,
or production certification. Recorded final scores include extra time and exclude shootout kicks;
ties remain draws, appearances count matching editions and date bounds are inclusive.
Empty selections do not establish nonparticipation or prediction-ready historical ratings.

The [independent calculations](source-calculations.md) retain seven examples and 126 contribution
rows. USA's all-edition example is 54 matches, 41 wins, nine draws, four losses, 142 goals for,
39 against, 103 goal difference and nine appearances. These are source calculations, not live totals.
The [comparison ledger](historical-comparisons.md) corroborates ten fixtures, not all 348.
Separate publications do not prove independent data lineage. D02 (Solna/Stockholm) and D10
(missing original comparison ledger) remain unresolved and outside accepted venue/all-fixture claims.

The November 13, 2026 source review recorded 266 focused passes in 0.36 seconds and reproduction
of all seven totals/126 contributions. It did not run PostgreSQL or a fresh complete regression;
the separately cited 1,607-pass/one-deselection CI result was prior evidence.
