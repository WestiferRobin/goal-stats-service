# Women's World Cup backend API

Base path: `/api/v1`. Generated OpenAPI: `/swagger/v1/swagger.json`; UI: `/swagger`.
This is the authoritative human-readable football API reference. Flask schemas and generated OpenAPI define executable validation. Frontend integration has dated verification evidence in [frontend testing](https://github.com/WestiferRobin/goal-stats-app/blob/master/docs/testing.md); this document does not certify current hosted deployment.

The active API has **17 application operations**, two infrastructure operations and
three optional Swagger route rules. There is no parallel prototype API.

| Method | Path beneath `/api/v1` | Behavior |
|---|---|---|
| GET | `/catalog/teams` | Normalized teams, ordered by name then ID |
| GET | `/catalog/teams/{team_id}` | Team metadata; unknown ratings remain null |
| GET | `/catalog/teams/{team_id}/summary` | Historical totals across all matching World Cup records |
| GET | `/catalog/competitions` | Historical competition editions |
| GET | `/catalog/matches` | Historical matches; team/competition/date filters |
| GET | `/catalog/matches/{match_id}` | Historical result and score basis |
| GET | `/catalog/matches/insights` | Head-to-head and both teams' histories |
| POST | `/scenarios` | Save explicit scenario state and rating assumptions |
| GET | `/scenarios` | List full saved scenarios |
| GET | `/scenarios/{scenario_id}` | Reopen a scenario |
| PATCH | `/scenarios/{scenario_id}` | Update supplied match-state fields |
| POST | `/scenarios/{scenario_id}/predictions` | Bodyless calculation and append |
| GET | `/scenarios/{scenario_id}/predictions` | Saved prediction history |
| GET | `/predictions/{prediction_id}` | Exact saved result and effective inputs |
| POST | `/predictions/preview` | Calculate without persistence |
| POST | `/competitions/simulate` | Hypothetical caller-ordered knockout bracket |
| POST | `/evaluations/backtests` | Read-only historical evaluation with approved evidence/model selection |

## Authentication and saved-record access

| Method | Path | Behavior |
|---|---|---|
| POST | `/auth/register` | `{email,password}`; 201 public user; does not log in; duplicate normalized email 409 |
| POST | `/auth/login` | `{email,password}`; 200 public user and session cookie; invalid credentials 401 |
| GET | `/auth/me` | 200 public user or 401 for absent/invalid/expired session |
| POST | `/auth/logout` | Revoke presented session, clear cookie; repeated logout returns 200 |

Email is trimmed/lowercased and limited to 254 characters. Registration passwords
contain 15–128 characters, without trimming; login accepts 1–128 characters.
Passwords use salted `scrypt:32768:8:1`; responses contain only user_id, email and
created_at, never hashes or session tokens. Validation errors use the existing safe
problem-details contract (400). Auth request bodies are limited to 16 KiB.

`goalstats_session` is host-only, HttpOnly, SameSite=Lax, Path=/api/v1, Secure in
production, with Max-Age=86400. Random 256-bit tokens are stored only as SHA-256
hashes in PostgreSQL. Login replaces/revokes the presented session; sessions expire
24 hours after creation without sliding renewal. Logout deletes server state. Login/logout
clear the retired `/api/v1/auth` cookie so it cannot shadow the API-wide cookie.
Auth and saved-record responses use `Cache-Control: no-store` and `Vary: Cookie`.

Unsafe auth and saved-record requests require `X-GoalStats-CSRF: 1`. A supplied
Origin must exactly match the backend request origin; cross-site Fetch Metadata is
rejected (403). No cross-origin CORS permissions are granted, so browser requests
with the required custom header cannot bypass preflight. Non-browser clients may
omit Origin but must still send the header. A frontend gateway must validate its
browser Origin/Fetch Metadata before forwarding, transport the session cookie, and
supply the custom header; it must not blindly strip or rewrite unvalidated origins.
Frontend changes are not part of this backend integration.

Registration and login each allow 10 attempts per normalized account and 100 per
connection IP per fixed 15-minute window, counting success and failure. Atomic
PostgreSQL counters work across workers and return 429 with Retry-After. Raw account
and IP strings are not stored in counters. Forwarded-IP headers are not trusted;
a reverse proxy shares the connection-IP budget, so proxy topology and these limits
must be validated before release. A database failure fails closed.

All saved scenario/prediction operations require a verified user (401 otherwise).
Lists filter by owner before pagination; direct access to another user's or an
ownerless record returns 404, including generation/history and PATCH. Clients cannot
supply owner_user_id. Legacy records are retained without assignment, deletion or a
claim endpoint. Initial unfiltered catalogs remain public. Filtered/paginated reads,
details, prediction calculations, simulations and backtests require an end-user
session. Payloads are unchanged. See [the approved access policy](access-policy.md).

Production SERVICE_API_TOKEN remains required on every unsafe request, including
registration/login/logout and calculations. It authenticates the gateway,
not a user: protected operations additionally require a session; writes require the CSRF header.

## Inputs and factual data

Historical catalog records come from the approved 1991–2023 source. The full import
contains 44 teams, nine editions, 348 matches and 1,081 goals. Startup does not seed.
Use returned integer IDs; names are display values, not lookup keys.

The source has no offense, defense, form, star-power or clutch ratings. Callers must
supply these five 0–100 assumptions for each prediction participant. Optional FIFA
rank is a positive integer. Catalog nulls never fall back to prototype values.
`prediction_ready: false` on a catalog team means catalog membership alone does not
provide the complete model inputs; it does not prohibit explicit-input predictions.

Scenario and preview requests use `team1_id`, `team2_id`, `match_minute`, and flattened
`team1_*` / `team2_*` fields. Required state includes goals, shots, shots_on_target,
big_chances, defender_blocks, goalkeeper_saves, corners, yellow_cards, red_cards and
possession. Possessions must total 100. Rating fields are offense, defense, form,
star_power and clutch; fifa_rank is optional. Modifier totals default to zero.
See generated schemas for numeric bounds and complete examples.

Preview accepts the same explicit state/rating fields, without scenario title or
match association. It additionally accepts `extra_minute` (0–30, default 0) and
`status` (maximum 10 characters, default empty). Preview returns the v2 engine
report directly, including probabilities, scorelines, xG, momentum, confidence and
reasoning. It never creates scenarios or predictions. Calculations run after the
identity-validation transaction ends. Probabilities are fractions, while momentum
and confidence are percentages.

## Prediction model and horizon

New previews and generated predictions use `road-to-the-final-heuristic-v2`.
Ratings and match statistics are user-provided hypothetical assumptions; historical
browsing does not automatically supply ratings. Predictions are calculated estimates,
not recorded historical match facts. The report's `reasoning` describes these limits.

| Supplied minute | V2 behavior |
|---|---|
| 0–89 | Predict additional goals through the nominal minute-90 horizon |
| 90 | Zero remaining modeled time; summarize the supplied current score |
| 91–120 | Outside the supported horizon; summarize the supplied current score |

At and beyond minute 90, remaining xG is exactly zero, W/D/L is deterministic from
the supplied score, and the only scoreline has probability one. The supplied minute
is retained. This does not confirm the real final whistle or reconstruct the score
at minute 90. Stoppage time, extra time, and shootouts are not forecast.

Preview `status` and `extra_minute` retain their accepted ranges. Status is uppercased
and echoed; neither field determines completion, a match phase, or a future horizon.
These preview metadata fields are not persisted in saved scenarios. Saving retains
the fixed saved-input defaults below, not a lossless copy of nondefault preview metadata.

V2 removes artificial time/xG floors and uses adaptive independent Poisson tails
with omitted joint mass bounded by `1e-12`. Default/legacy engine callers and
tournament simulation retain their existing behavior. This is a numerical correction,
not calibration or measured accuracy.

Confidence remains a percentage heuristic derived from the margin between the two
leading W/D/L probabilities. Advancement remains a fraction using hypothetical
clutch-weighted tiebreak shares for draws (equal shares when both clutch values are
zero). It is not an observed shootout result or a forecast of extra-time play.

Preview and generation preserve `effective_shots = max(shots, shots_on_target)`.
Only copied calculation inputs are normalized; the saved scenario remains unchanged.
Saved prediction input snapshots record those effective shots. No stricter validation
is introduced.

## Saved workflow

Create a scenario, retain its integer ID, then POST with **no body or query** to its
`/predictions` resource. Each successful generation creates a new prediction.
Creation and generation are two transactions: a generation failure leaves the
scenario available. Retain its ID, inspect the error, reopen it to check inputs,
and reload prediction history before retrying after an uncertain network failure.
Retries are not idempotent and may append another result.

Saved responses include `prediction_id`, `scenario_id`, timestamp, model version,
immutable `input_snapshot`, and `output`. Reads never recalculate. Scenario edits do
not change old predictions. Existing `scenario-v1` snapshots remain compatible:
extra minute is zero, status empty and modifiers represented by totals. This phase
does not add new persistent state fields or claim lossless legacy snapshot conversion.

New saved records have `model_version == output.model == "road-to-the-final-heuristic-v2"`.
Existing v1 records retain their original model identifier, inputs, and numerical
outputs. Reads and history do not execute either model. V1 and v2 can coexist in
the same history; no records are rewritten and no migration is required.

History is newest first by generation time then prediction ID, with limit 50 by
default, maximum 200, and nonnegative offset. Scenario lists can filter by `team_id`.
A dedicated pair-wide prediction history contract remains an optional extension;
the API retains per-scenario history without an alias.

### Frontend presentation requirements

The existing parsers accept both model identifiers with the same fields and units.
Frontend views implement the normalized workflows; preserve these presentation requirements when extending them. Label the fixed
90-minute horizon; distinguish minute 90–120 supplied-score summaries from forecasts
and avoid presenting their confidence as measured certainty about an actual result.
Explain heuristic confidence and hypothetical advancement. Align the Matches
shots-on-target submit check with backend normalization. Distinguish legacy v1
snapshots from corrected v2 outputs without rewriting their historical descriptions.

## Historical insights

`GET /catalog/matches/insights?team1_id=1&team2_id=2&limit=50&offset=0`
validates two distinct existing IDs. The response includes `head_to_head`,
`team1_history`, `team2_history`, participant names/IDs, and pagination metadata.
Each list independently applies limit/offset and is ordered by match date then ID,
oldest first. Head-to-head matches either home/away orientation and retains original
orientation, competition, dates and score basis. No meetings returns an empty list.
These are historical result records, not invented observations or recent-form ratings.

## Historical team summary

`GET /api/v1/catalog/teams/{team_id}/summary` reads existing database records without
changing them. These definitions are **accepted project behavior for the current
implementation scope**, as accepted by the project owner. This does not claim
individual contributor sign-off or instructor/course approval. Existing catalog and
match-history response shapes are unchanged. Source-validation limits and unresolved
D02/D10 evidence remain in the [discrepancy ledger](../data/verification/historical-comparisons.md).

The required path `team_id` and optional query `competition_id` are positive integer
IDs, bounded to 2,147,483,647. Optional `date_from` and `date_to` must be valid calendar
dates in exact `YYYY-MM-DD` form. Both boundaries are inclusive; reversed ranges are
rejected. Unknown query fields, including `limit`, `offset`, and query-string
`team_id`, are rejected. Summary totals are never paginated.

Matches must involve the selected team and belong to competitions with
`name_key = "fifa women's world cup"` and `category = "women_senior_national"`.
Competition and date filters combine with this scope. A valid but nonexistent or
out-of-scope competition ID produces no matching records, not an unknown-team error.

Every response includes all of these fields:

| Field | Meaning/type |
|---|---|
| `team_id`, `name` | Requested team's integer identity and nonempty display name |
| `matches_played` | Nonnegative integer count of all matching stored matches |
| `wins`, `draws`, `losses` | Nonnegative integer result counts from the team's perspective |
| `goals_for`, `goals_against` | Nonnegative integer sums, correctly oriented for home/away matches |
| `goal_difference` | Signed integer: `goals_for - goals_against` |
| `tournament_appearances` | Nonnegative integer count of distinct World Cup editions represented after filtering |
| `filters` | Applied `competition_id`, `date_from`, and `date_to`; all three keys remain present, with null for omitted values |
| `score_basis` | `including_extra_time_no_shootout`, or null when no records match |
| `result_definition` | `recorded_final_score` |
| `coverage_status` | `available_records_only` or `no_matching_records` |

Wins/losses compare recorded final scores; equal scores count as draws, including
matches whose shootout winner is unavailable. Recorded scores already include
extra-time goals where applicable; shootout goals are excluded. Totals include all
matching rows, regardless of the match-history page being displayed. Rankings and
ratings are not inferred or fabricated.

The response enforces `wins + draws + losses == matches_played`,
`goal_difference == goals_for - goals_against`, and
`tournament_appearances <= matches_played`.

`available_records_only` describes matching imported records; it does not certify
complete historical coverage or independent verification of every match.
`no_matching_records` means the requested team exists but the stored selection is
empty. All statistics are then zero and `score_basis` is null. This does not prove
that the team never participated or that all historical records have been imported.

| Status | Meaning |
|---|---|
| 200 | Valid summary, including labeled empty results |
| 400 | Invalid IDs, dates, reversed ranges, or unsupported query parameters |
| 404 | Requested team does not exist |
| 500 | Unexpected database failure or any matching record with an unsupported score basis |

Unsupported or mixed score bases fail safely instead of silently dropping records
or returning misleading totals. Errors use the existing Problem Details responses;
database details and unsupported stored values are not exposed.

## Hypothetical simulation

POST `/competitions/simulate` with `teams`, an ordered array of objects containing
`team_id`, the five required strength assumptions and optional `fifa_rank`.
Supply exactly 4, 8, 16 or 32 distinct IDs. `simulations` defaults to 1,000 and is
bounded to 1,000–2,000, preserving the reference HTTP budget.

Adjacent entries meet in the first knockout round. No group stages, qualification,
official brackets or historic ratings are inferred. The response preserves champion,
semifinal/final distributions and most-common-final output, marks
`kind: hypothetical_knockout`, and declares `probability_unit: percent`.
No simulation records are persisted. Requests accept an optional integer `seed`
from 0 through 4,294,967,295. Omitted or null seeds generate a seed; the response
returns the actual `seed` used. The engine constructs a request-local random
number generator; it neither consumes nor restores global random state.
Reproduction requires the same ordered participants, assumptions, simulation count
and seed under the same implementation. Names are display values, not identity.
`results[].team_id`, `predicted_champion_id`, and
`most_common_final.team1_id` / `team2_id` identify participants even when names
are duplicated; `most_common_final` is nullable.

A sampled tied score is resolved with the conditional share
`team1.clutch / (team1.clutch + team2.clutch)`, or 0.5 when both are zero.
The overall advancement probability is win probability plus draw probability
times that share; it is not reused as the conditional draw probability.

Existing engine tests cover bracket progression, seeded reproducibility, participant
identity and four independent Poisson comparisons (20,000 samples per case,
six-standard-error tolerance). Router tests repeat a seeded request and verify no
persisted changes; isolated simulation tests check concurrent requests, unchanged
global random state, seed boundaries and duplicate display names. These checks establish the implemented mathematical contract,
not predictive calibration. Tournament UI execution and live UI acceptance remain
separate frontend scope.

## Historical evaluation

`POST /api/v1/evaluations/backtests` accepts BacktestRequest and returns BacktestResponse
with HTTP 200 for a completed evaluation, including an honest unavailable result when
no cases qualify. It does not insert scenarios/predictions. Invalid selection/input
returns safe 400; approved asset unavailability can return 503 with
`reason: evaluation_asset_unavailable`. Service authorization still applies in production.

```json
{"dataset_id":"womens-world-cup-recorded-v1","mode":"strict_historical","offset":0,"limit":1}
```

The response includes dataset/model/protocol identities, cohort/eligibility counts,
metrics or null unavailable metrics, case-level results/exclusion reasons and provenance.
Schemas under `src/schemas/evaluation/` define the complete response and nested fields.
No eligible sample must not be presented as zero accuracy.

| Selector | Current behavior |
| --- | --- |
| dataset_id | recorded World Cup, two-match 2023 pilot, or full World Cup package |
| mode | strict_historical, retrospective_assumptions, or research-only retrospective_replay |
| prediction_model_version | Existing five-input heuristic or approved three-input research model |
| recovery_package_id | Optional approved international-results recovery overlay for full package |
| research_model_version | Optional evidence-blocked 80-minute research selection for 1991/all |
| edition, offset, limit | Validated cohort selection; full package up to 348 cases, others up to 16 |
| assumption_package_id, assumptions | Explicit hypothetical special inputs; full package up to 696 entries, others 32; incompatible research/strict combinations rejected |

The gateway reads request text and applies a 131072-character evaluation ceiling;
requests over 32768 characters require the full-package selector. Flask separately
checks encoded request bytes. These are not interchangeable streaming body limits.
See [evaluation protocol](api.md), [full package](api.md) and
[current research integration](../data/research/full-integration-verification-v1/README.md)
for exact eligibility, examples and provenance. Research replay is not a replacement
for the production prediction engine or proof of prospective accuracy.

## Gateway and authentication boundary

Browser clients use `/api/football/*`; Next validates a finite route/method allowlist,
positive bounded IDs, target origin and request size before forwarding to `/api/v1/*`.
POST/PATCH service credentials remain server-only. Only initial unfiltered catalog
GETs remain public; protected reads require a user session and saved-record reads
require the owner session. The frontend gateway forwards sessions for this contract. Safe
Problem Details, no-store responses and normalized created-record Location headers
preserve backend semantics. Feature controllers retain mutation HTTP outcomes and
never automatically retry uncertain creates, PATCHes or prediction appends.

The backend authentication endpoints and policies are defined above. Service authorization
is separate from end-user authentication. Frontend cookie/CSRF transport and private-state
handling are implemented in the companion frontend under the approved access policy. See [implementation guide](development.md#gold-team-implementation-guide).

## Errors and retired contracts

Validation returns safe Problem Details with 400; absent identities return 404;
integrity conflicts return 409 where documented; unexpected failures return 500.
Infrastructure routes remain `/health` and `/ready`.

Legacy `/teams`, stateless `/predictions`, `/snapshots`, `/history`, `/insights`,
`/backtests`, `/tournaments/simulate` and `/live/refresh` contracts are inactive.
Their supported replacements are listed above. `/evaluations/backtests` is implemented; retired `/backtests` is not an alias. Live observation routes remain unsupported. Historical/research eligibility depends on approved evidence, not the presence of an endpoint.

## Evaluation and backtesting

`POST /api/v1/evaluations/backtests` performs read-only evaluation, not prediction
persistence. Existing production bearer service authentication applies unchanged.
The existing Next.js proxy and Analytics Backtesting interface consume this endpoint.

### Approved package and release status

The original HTTP-selectable package is `womens-world-cup-recorded-v1`: the nine approved
Women's World Cup editions, 1991–2023, with 348 records from revision
`1855e313ae8bcd0330426e62c8e4cf15ce45077c` of Mart Jürisoo's international results.
The source SHA-256 is
`de1dc4322c2d686981da32f577bfb5ddce4d3f71dea8023e05acfba7250743b0`.

**This package has no approved regulation outcome labels or observed historical
Star Power/Clutch evidence. Its historical publication-availability evidence is also
unverified. Consequently it publishes no accuracy, log loss, or Brier score.**
Recorded final scores include extra time and exclude shootout kicks. Neither a
non-draw nor a draw proves what the regulation score was. No tournament-stage or
winner heuristic substitutes for an approved regulation label.

`EvaluationPackage` is a server-owned approval boundary. It binds each approved
regulation score to the source record key, match date, source participant names,
source citation/hash, and explicit regulation definition. Observed special ratings
also require source/hash and an availability date strictly before match day.
Approval of new evidence requires a reviewed package version and dataset identifier;
callers cannot upload observations, labels, source files, or arbitrary model versions.
Synthetic packages are injected by tests only and respond with
`evidence_kind: synthetic`. There is no public synthetic dataset selector.

The dataset hash covers the ordered historical projection, including recorded
scores and source identities, excluding database-generated IDs. The package hash
covers the approved evidence registry and source identity. The manifest hash covers
both hashes, protocol/model versions, request, assumptions, rankings and case results.
Thus source, input, label, ranking or assumption changes alter the replay manifest.
Database IDs identify local records; source record keys identify matches across imports.
An incomplete/oversized/duplicate catalog fails closed instead of silently shrinking
this approved cohort.

### Modes and cutoffs

- `strict_historical`: no caller-supplied strengths. Cases need approved regulation
  labels, historical Star Power/Clutch evidence, and verified historical source
  availability. Missing evidence excludes the case.
- `retrospective_assumptions`: a nonblank `assumption_package_id` and explicit
  per-match/per-team Star Power/Clutch values (finite 0–100, including zero) are
  required. Missing participant assumptions exclude that case. They remain labeled
  hypothetical in both request manifest and per-case provenance. Assumptions never
  establish regulation outcomes and never become observed ratings.

Cutoff is the previous calendar day. The existing
`international-recorded-score-poisson-v1` rating calculator receives only results
on/before that cutoff, excluding the evaluated match, all same-day matches and future
matches. Its existing four-year fit and frozen pre-form baseline remain unchanged.
Only the pinned, checksum-verified source may be loaded, from the repository raw
source or production bootstrap source. No current stored rating cohort is consulted.
Failure to fit or missing per-team ratings is explicit. If earlier evidence gates
fail, `rating_reconstruction: not_attempted` avoids pretending a fit was attempted.

Historical match dates alone do not prove contemporaneous publication availability.
Retrospective mode records this limitation; strict mode requires reviewed evidence.
Experimental ratings are based on recorded-match scores including extra time and are
not calibrated regulation forecasts. Cutoff safety does not establish predictive
quality or historical deployment of this model.

FIFA rank uses the latest release **published strictly before match day**. Missing
releases, mappings or observations remain null with reasons; no current rank or older
observation is silently substituted. Ranking provenance is returned even for excluded
cases. Ranking is optional in the existing prediction contract.

### Prediction inputs and metrics

The unchanged `road-to-the-final-heuristic-v2` pure `predict_state` adapter receives:
minute zero; 0–0 goals; zero shots, cards, corners, saves, blocks, big chances and
modifiers; and a fixed 50%/50% possession convention. These values are pregame
conventions, not observed final statistics. Reconstructed strengths and dated ranks
are explicit. The existing preview input schema validates the values. No scenario or
prediction is inserted, and no database transaction stays open during calculation.

Class order is `[home_win, draw, away_win]`. Metrics use regulation labels only:

- Accuracy is a fraction in [0,1], using three-class argmax; exact ties select the
  first class in the declared order.
- Confusion matrix rows are actual classes and columns predicted classes.
- Each probability must be finite, numeric, nonnegative and at most one. Sums must
  be within 1e-9 of one; only this floating-point residual is normalized away.
- Log loss is mean negative natural log of the true-class probability, clipped
  below at 1e-15 solely for that logarithm.
- Brier score is the mean **sum** of all three squared probability errors, not
  divided by three: range [0,2]. No clipping is used for Brier or argmax.
- Invalid probabilities or incompatible prediction versions cannot produce metrics.
- Zero eligible cases return null for all metrics, including the confusion matrix.
  Exclusion reasons count cases, not missing fields; reasons may overlap.
- The original recorded-package/five-input path does not establish calibrated accuracy.
  The separately versioned three-input research replay includes a frozen calibration
  experiment; it is not prospective validation or a change to the production engine.

### Bounded API and examples

For the original recorded package and two-match pilot, `offset` is 0–347;
`limit` is 1–16 (default 16). Full-package limits differ as described below. At most 16
historical cutoffs can be fitted per request, each using the existing bounded fitting
algorithm. At most 32 assumption entries are accepted, with unique match/team keys
belonging to the selected page. The catalog query caps at 349 to detect overflow.

```json
{"dataset_id":"womens-world-cup-recorded-v1","mode":"strict_historical","offset":0,"limit":1}
```

On the complete current catalog, the response includes `dataset_match_count: 348`,
`total_candidate_matches: 1`, `eligible_matches: 0`, `excluded_matches: 1`,
`status: unavailable`, null metrics and the case's actual source key and cutoff.
Its exclusions are `regulation_outcome_evidence_missing`,
`historical_star_power_clutch_evidence_missing` and
`historical_source_availability_unverified`. This is an unavailable result, not 0%
accuracy. All candidate cases remain discoverable by pagination.

### 2023 Retrospective Evaluation Pilot

The additional selector `womens-world-cup-2023-opening-pilot-v1` loads the reviewed
package `2023-opening-official-regulation-v1` from
`data/evaluation/womens-world-cup-2023-opening-pilot-v1/`. The original package is
unchanged and remains unavailable. The pilot contains official regulation labels
for New Zealand–Norway and Australia–Republic of Ireland on 20 July 2023, both 1–0.
Each label explicitly certifies 90-minute regulation, completed group-stage play,
and no extra time or shootout. Source URLs, evidence locations, retrieval dates,
hash scopes and checksum values are in the package manifest and evidence record.

The full catalog is still required to contain exactly 348 distinct records with
the approved source revision/hash. The pilot additionally verifies the approved
catalog projection hash, then selects by its two source keys, never hardcoded
database IDs. Response `dataset_match_count` remains 348; `cohort_match_count` is 2.
Offset/limit paginate that selected cohort. Original-dataset cohort count is 348.
For example, the complete strict pilot inspection is:

```json
{"dataset_id":"womens-world-cup-2023-opening-pilot-v1","mode":"strict_historical","offset":0,"limit":2}
```

Strict mode excludes both cases for missing historical Star Power/Clutch and
unverified source availability. Pilot retrospective requests require a nonblank
`assumption_package_id`; an empty/partial assumptions list returns explicit
per-case missing-assumption exclusions. Each complete entry still requires the
source match key, current catalog team ID, and finite 0–100 values for both ratings.
Entries outside the selected page or duplicate match/team entries are rejected.
No default assumptions or production example results are supplied.

The frontend lists **2023 Retrospective Evaluation Pilot**, defaults its page to
offset 0 / limit 2, and labels the two-match sample, experimental historical
ratings and lack of prospective forecasting evidence. Loading participant inputs
also displays strict-mode exclusions. Blank pilot fields remain missing; no
prediction or metric is shown for an excluded case. Metrics describe only eligible
cases on the selected page; exclusions remain visible when a page is partly scored.

The rating verification artifact records reconstruction through 2023-07-19 from
9,416 earlier results, latest event 2023-07-18. Runtime uses the existing calculator
and latest pre-match ranking release, not the artifact or current stored ratings.
Per-case manifests include a reconstruction hash and the package provenance.

All approved labels now require 90-minute duration and completed status before
scoring; an 80-minute label is excluded even if its scores are valid. The package
loader verifies pinned artifact hashes without network requests. The FFF source
was verified through browser PDF text, but direct PDF retrieval returned HTTP 403:
its recorded checksum is explicitly for the reviewed evidence extract, not the
unavailable original PDF bytes. FIFA match report hashes identify original bytes.

Release classification: **Retrospective assumption-based evaluation**. Two matches
are insufficient for meaningful accuracy conclusions. Historical special ratings
and input publication timing remain unverified. Test-only assumptions used by
automated checks are not historical observations or user-approved pilot results.

The following is **synthetic request syntax**, not a genuine historical observation;
replace the key and IDs with those returned for the selected page:

```json
{
  "dataset_id":"womens-world-cup-recorded-v1",
  "mode":"retrospective_assumptions",
  "limit":1,
  "assumption_package_id":"explicit-user-experiment-v1",
  "assumptions":[
    {"match_key":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","team_id":1,"star_power":0,"clutch":25},
    {"match_key":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","team_id":2,"star_power":60,"clutch":40}
  ]
}
```

Unknown datasets/modes, extra fields, invalid bounds, duplicate assumptions and
assumptions outside the page are rejected. Errors follow existing safe Problem
Details handling; internal paths and exception messages are not returned.

Counts and metrics describe the selected page; `dataset_match_count` describes the
whole approved catalog and `cohort_match_count` the selected package's cohort.
Traverse with a stable `dataset_hash` and `package_hash`;
restart if either changes. Do not average page averages unweighted. Combine scored
cases (or eligible-count-weighted losses/accuracy and summed confusion matrices).
For eventual expensive eligible cohorts, clients should start with `limit: 1`.

### Verification and next phase

Pure tests use independent known values for all metrics, exact ties and clipping.
Synthetic service tests use both controlled rating fixtures and the unchanged real
rating calculator plus unchanged prediction adapter. PostgreSQL/API tests use
ownership-verified disposable databases and verify read-only transaction settings,
ranking release boundaries, no persistence, auth, strict schemas and safe failures.

The prototype functions `backtest_matches`, `historical_backtest_matches`, and
`print_backtest_summary` in
[RoadToTheFinal/main.py](https://github.com/Estebansito1/RoadToTheFinal/blob/main/main.py)
were consulted only for separating labels from inputs and aggregating results.
Winner-only scoring, CSV defaults, terminal rendering and mutable prototype state
were not copied.

The Next.js proxy, typed client, eligibility/provenance display, explicit assumption
entry, pagination and unavailable states are implemented. Browser E2E uses isolated
data. The pilot exercises retrospective scoring only with explicit test assumptions;
strict historical metrics remain blocked by the unchanged historical-input gates.

### Full 1991–2023 evidence package

The full project package now accounts for all 348 matches and all nine editions.
See [full coverage, protocols, source review and remaining work](api.md).
The original recorded package and the two-match pilot remain available unchanged.

### Current full-package and research selection

The full package permits limit up to 348 and up to 696 explicit assumption entries;
non-full packages retain the 16/32 limits above. BacktestRequest validates all selector
combinations, editions, offsets and assumption identities. The gateway applies character
limits while Flask checks bytes; see the authoritative [API reference](api.md#historical-evaluation).

Current modes include `retrospective_replay` for explicitly selected three-input
research models with the approved recovery package and no supplied special assumptions.
The optional 80-minute research selector remains evidence-blocked. See the
[full integration specification/evidence](../data/research/full-integration-verification-v1/README.md)
and [1991 limitations](../data/research/duration-80-v1/README.md). Keep original-package,
base-full-package, opt-in recovery and research results distinct. No new scientific
validation is implied by exposing a selector in the API.

## Full-cohort evaluation evidence

> Base-package implementation and evidence snapshot. The coverage counts below precede
> opt-in recovery/research extensions; they are not universal current API eligibility.
> See [recovery](../data/evaluation/international-results-recovery-v1/README.md) and
> [research integration](../data/research/full-integration-verification-v1/README.md).
> Scientific remaining work is not an additional Tasks 13–14 implementation requirement.

The `womens-world-cup-full-v1` package accounts for the existing 348 World Cup
matches across nine editions. It extends the existing evaluation service, prediction
adapter and metric functions. No prediction, Monte Carlo or rating formulas changed.
The existing recorded package and two-match pilot are preserved.

### Coverage audit

No caller assumption package was supplied. The retrospective audit uses a named
empty request solely to expose missing-input exclusions; it is not a hypothetical
performance experiment. **No historical accuracy results are claimed.**

| Edition | Total | Verified labels | Rating complete | Strict eligible | Retrospective eligible | Excluded | Remaining evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1991 | 26 | 26 | 19 | 0 | 0 | 26 | Special inputs / availability; 7 rating gaps; 80-minute validation |
| 1995 | 26 | 26 | 19 | 0 | 0 | 26 | Special inputs / availability; 7 rating gaps |
| 1999 | 32 | 32 | 26 | 0 | 0 | 32 | Special inputs / availability; 6 rating gaps |
| 2003 | 32 | 32 | 32 | 0 | 0 | 32 | Special inputs / availability |
| 2007 | 32 | 32 | 31 | 0 | 0 | 32 | Special inputs / availability; 1 rating gaps |
| 2011 | 32 | 32 | 29 | 0 | 0 | 32 | Special inputs / availability; 3 rating gaps |
| 2015 | 52 | 52 | 48 | 0 | 0 | 52 | Special inputs / availability; 4 rating gaps |
| 2019 | 52 | 52 | 52 | 0 | 0 | 52 | Special inputs / availability |
| 2023 | 64 | 64 | 64 | 0 | 0 | 64 | Special inputs / availability |
| Total | 348 | 348 | 320 | 0 | 0 | 348 | See exact exclusions below |

`data/evaluation/womens-world-cup-full-v1/coverage.json` records exact per-match
exclusions, participant coverage and ranking-release evidence. Counts overlap:

- 348 lack observed historical Star Power/Clutch and verified historical source
  publication availability (strict mode).
- 348 lack caller Star Power/Clutch assumptions (the empty retrospective audit).
- 28 have insufficient offense/defense/form coverage for at least one participant.
- 26 use the unvalidated 80-minute model horizon and fail the 90-minute adapter gate.
- 87 have at least one ranking gap; rankings remain optional, as before.

Rating-incomplete participants (affected match appearances):

- 1991: Brazil (3), Nigeria (3), United States (2).
- 1995: Brazil (2), Canada (1), Nigeria (1), Australia (3).
- 1999: Nigeria (3), Germany (1), Ghana (2).
- 2007: New Zealand (1).
- 2011: Germany (3).
- 2015: Ecuador (3), Spain (1).

### Sources, duration and unresolved evidence

The byte-preserved [RSSSF edition archives](https://www.rsssf.org/tablesw/wwc2023f.html)
expressly permit reuse with author acknowledgement. All nine authors, URLs, content
revisions, checksums and source locations are recorded in the registry. Catalog
reconciliation uses date, edition and exact reviewed team aliases, explicitly reverses
orientation when necessary, and rejects duplicates, missing identities and score
conflicts. All 348 final scores agree; this is not independent corroboration because
martj42 lists RSSSF as an upstream source. The two pilot FIFA reports retain priority.

1991 uses 80-minute regulation, supported by [U.S. Soccer's historical account](https://www.ussoccer.com/stories/2023/07/womens-world-cup-memories-10-most-memorable-uswnt-world-cup-matches).
1995–2023 use a separate 90-minute protocol. Original regulations for the first eight
editions remain unacquired; unknown extra-time maxima are null rather than guessed.
Observed extra-time, golden-goal and shootout procedures are recorded per match.

The 1999 Brazil–Nigeria and 2003 Germany–Sweden golden goals are excluded from
regulation scores. FIFA and RSSSF disagree on the recorded goal minute by one minute
in each case, but agree that it occurred after regulation. Both discrepancies remain
in the relevant registry rows; neither changes the certified regulation draw.

For 1999 Brazil–Norway, the RSSSF third-place entry indicates a shootout without
extra time. Contemporary reporting explicitly confirms this procedure:
[Lisa Dillman, Los Angeles Times, July 11, 1999](https://www.latimes.com/archives/la-xpm-1999-jul-11-sp-55079-story.html).
A candidate FBref listing describes extra time, so that listing was not imported or
used to override the reviewed evidence. Its disagreement is retained here; the
regulation result is 0–0 under either account.

[StatsBomb's public-data agreement](https://github.com/hudl/open-data/blob/master/LICENSE.pdf)
restricts redistribution and commercial exploitation. No StatsBomb event data was
imported into this package. The source review records the agreement checksum.

### API and Analytics

The existing backend endpoint and frontend proxy accept the full dataset ID, an
optional edition and a bounded selection of up to 348 cases. Entire-catalog integrity
checks run before filtering. Every case carries duration/protocol, label evidence,
rating coverage, ranking provenance, status and explicit reasons.

Analytics offers all nine editions, all-348 selection, strict/retrospective modes,
manual participant inputs and explicitly named assumption-package JSON. Fields are
blank until the caller enters values. Summary tables include catalog and selected
counts, labels, ratings, eligibility and metrics. Numerical metrics only aggregate
eligible 90-minute cases; the 1991 protocol summary is unavailable. The existing
probability table, confusion matrix and provenance remain available for eligible cases.

## Reference calculation boundaries

RoadToTheFinal is the attributed mathematical reference, not a second production catalog
or persistence service. `engine/evaluation/report.py` owns pure formatting. Inactive reference
helpers in `engine/data/historical.py`, `engine/live.py` and `engine/provider.py` have no active HTTP route;
they do not define `/evaluations/backtests`. Parser defaults are not observed facts, and
the old advancement-winner metric is not three-way accuracy. Live feeds remain unsupported.
