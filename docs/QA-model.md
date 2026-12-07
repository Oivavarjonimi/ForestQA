# QA model – working draft

## Requirement sources and traceability

REQ-01 and REQ-02 are the existing project baseline. On 2026-12-07 the user accepted the bounded independent-oracle contract recorded below. This approval applies to the stated reference examples and fail-closed coverage rule, not every open business policy. Earlier dated review statements describe their historical state.

| Source | Expected behavior | Evidence |
|---|---|---|
| REQ-01 | Harvestable volume = (area - protected) * density | Original tests/test_rules.py; tests/test_comparison.py; tests/test_rounding.py; migration.spec.cjs API test |
| REQ-02 | Discrepancies block approval; empty comparisons cannot be approved | Original tests/test_rules.py; tests/test_approval.py; tests/test_api.py; migration.spec.cjs and audit_history.spec.cjs |
| User audit_events DDL | Twelve TEXT columns, primary-key uniqueness and required metadata | tests/test_audit_log.py: schema, NULL constraints, duplicate rejection |
| User integration request / AGENTS.md | Persistent SQLite events survive reopening and initialization | tests/test_audit_log.py; tests/test_api.py |
| AGENTS.md | Validate data before converting to dictionaries | tests/test_validation.py; tests/test_comparison.py; duplicate-ID API regression |
| AGENTS.md | Use Decimal for business calculations | tests/test_rounding.py; original exact integer fixture regressions |
| User history example | Visible event type, requirement references, finding, UTC time and status | tests/audit_history.spec.cjs; desktop/mobile visual inspection |
| AGENTS.md server approval rule | Recompute approval on the server and persist before success | tests/test_api.py: rejection, approval, storage failure |
| User directory layout | Modules, synthetic fixtures, data directory and QA documents | Repository structure; geometry files explicitly reserved |

REQ-05 (validation), REQ-09 (approval), REQ-10 (audit persistence) and REQ-11 (business oracle) appeared in the user's illustrative history. Their full definitions and mapping to existing REQ-01/02 need human review. They are not emitted as approved requirement mappings. A synthetic storage test uses REQ-05 only as an opaque sample string.

## Independent expected values

The existing documented rule yields:

| Stand | Area | Protected | Density | Expected |
|---|---:|---:|---:|---:|
| F-001 | 12 | 2 | 100 | 1000 |
| F-002 | 8 | 0 | 120 | 960 |
| F-003 | 5 | 5 | 80 | 0 |

These values are stored literally in tests/fixtures/business_cases.json and in the original regressions. They are derived from the documented arithmetic, not calculated by production code to create expectations. The additional Decimal check is the direct identity (0.3 - 0.1) * 3 = 0.6; it specifies no quantization or business rounding policy.

## BUG-001 – deliberately preserved

Start `python app.py` and request /api/audit. The default v2 ignores protected area, yielding 1200 for F-001 and 400 for F-003 instead of 1000 and 0. Deltas remain 200 and 400. UI approval is disabled and a direct POST /api/approve returns 409 and stores REJECTED.

The original SQL expression has been moved into `forestqa/business_rules.py` as Decimal arithmetic. The deliberate `seeded_defect` branch still computes area * density. `--fixed` applies (area - protected) * density. No fixture was altered to hide this defect.

## Event lifecycle

1. Snapshot the server's synthetic dataset.
2. Validate identifiers and numeric representation before dictionary conversion.
3. Compute comparison and, for approval, apply the server gate.
4. Generate UUID event/run/correlation IDs, an ISO UTC timestamp, SHA-256 dataset hash, actor and fixture/application versions.
5. Insert one event using a parameterized SQLite transaction.
6. Return success only after commit; the history endpoint reads committed events.

Each current request creates one event, so run and correlation IDs identify that request independently. The hash uses UTF-8 compact JSON of the ordered dataset with sorted object keys; it identifies input content, not human approval or business correctness. The fixture version is synthetic-stands-v1; the application version is 0.2.0.

The supplied DDL is preserved with two initialization safeguards: CREATE TABLE IF NOT EXISTS and explicit NOT NULL on event_id, because SQLite TEXT PRIMARY KEY alone permits NULL. Existing databases with incompatible schemas are not migrated automatically.

History is ordered by insertion sequence, newest first, limited to 100 displayed records. All records remain stored. There is no separate self-referential “Audit event persisted” event: the visible event itself is read after its transaction committed.

## Review process

AI proposes implementation and tests. A human reviews expected values, new requirement mappings and business policies. Automated PASS/APPROVED statuses describe synthetic runtime results; they do not approve requirements or close the human review.

## Forest UI styling follow-up – 2026-12-05

| Source | Expected behavior | Test evidence |
|---|---|---|
| User Tornator-inspired style / forest background request | Local forest imagery, separate CSS/JS and usable mobile navigation | tests/test_api.py: local assets; audit_history.spec.cjs: forest design |
| Existing file access boundary | Static serving must not expose source files or the audit database | tests/test_api.py: static route rejection |

This is a presentation and static-asset change. REQ-01/02 expected values, fixture data, seeded defects and approval logic are unchanged. Static files are exposed through three explicit routes, with correct content types; no general filesystem browsing is enabled. No Python or browser runtime dependency was added.

Style and image provenance, exact generation prompt and human review status are recorded in AI-review.md.

## Approval regression traceability - 2026-12-07

This follow-up implements the existing-contract portion of implementation-plan step 6. It adds regression evidence, not new business policies or requirement approval. All test names below are in `tests/test_api.py`.

| Source / assessment target | Expected behavior | Executable evidence |
|---|---|---|
| REQ-02, existing empty validation / T01, T07, T08 | Empty input returns 409 and commits a REJECTED approval event | `test_REQ_02_empty_dataset_approval_is_rejected_and_persisted` |
| AGENTS.md identifier validation, REQ-02 / T02, T07, T08 | Null, empty and whitespace-only identifiers cannot be approved; each rejection is committed | `test_REQ_02_missing_identifier_approval_is_rejected_and_persisted` |
| AGENTS.md server validation, REQ-02 / T07 | A passing review followed by empty server data must be rejected; the original review remains in history | `test_REQ_02_approval_revalidates_dataset_changed_after_review` |
| REQ-01, REQ-02, AGENTS.md server validation / T07 | After protected area changes from 0 to 2, the server recomputes and rejects the seeded difference of 200 | `test_REQ_02_approval_recomputes_discrepancies_after_review` |

Independent arithmetic for the last case: area 12 and density 100 yield 1200 with no protection; with protection 2, REQ-01 yields 1000. BUG-001 still yields 1200, so delta is 200. These literals are written directly in the test and are not generated from production results. Existing fixture files are unchanged. T references remain assessment targets, not canonical approved requirement identifiers.

Every new rejection test matches the response event ID and findings to both history and an independent SQLite connection. Changed-data cases also check different input hashes and retain the exact earlier event. These checks cover sequential changes between requests; they do not establish atomicity during concurrent source mutation or bind approval to a particular human review.

Actual local gates: 30 Python tests passed (19 unit / 11 HTTP), 7 Playwright tests passed. Human review remains pending; the shared-wrong-result oracle and other previously documented business-policy gaps remain open.

## Non-finite audit evidence contract - 2026-12-07

Basis: AGENTS.md persistent SQLite audit requirement, existing non-finite validation and REQ-02 server rejection. This closes the serialization failure in implementation-plan step 4 for supported source values. Validation still runs before hashing and invalid values are never converted into acceptable calculation data. No numeric bounds or rounding rule is introduced.

| Technical contract | Test evidence |
|---|---|
| Float NaN/infinities, Decimal NaN/sNaN/infinities and their covered string forms remain rejected in area, protected and density fields; POST returns 409 and commits REJECTED | test_api.py: test_non_finite_approval_rejections_are_persisted_for_all_numeric_fields (30 subcases) |
| GET audit returns 422 with the validation message and a committed FAILED event | test_api.py: test_non_finite_audit_comparison_rejections_are_persisted |
| Failed persistence returns 503 without an event ID or successful approval | test_api.py: test_non_finite_rejection_storage_failure_is_reported_without_event |
| Finite Decimal input preserves the existing exact 0.6 response for (0.3 - 0.1) * 3 | test_api.py: test_decimal_source_values_preserve_exact_fractional_response |
| Legacy hash compatibility, deterministic typed evidence, numeric/string separation and tag impersonation resistance | test_audit_log.py: DatasetEvidenceTests |

Hash encoding: ordinary JSON-compatible datasets retain the existing UTF-8 compact JSON / sorted-key / allow_nan=False SHA-256 input. If JSON encoding fails on supported numbers, hash the UTF-8 string consisting of the literal prefix `forestqa-input-evidence-v1`, one newline, and compact JSON of the entire typed tree. Scalars are tagged arrays: ["null"], ["bool", boolean], ["str", text], ["int", decimal-integer-text], ["float", Python-float-text], or ["decimal", Decimal-text]. Float exceptional tokens are `nan`, `inf`, `-inf`; Decimal text preserves its representation, including sNaN. Lists and tuples both become ["array", encoded-items]; string-key dictionaries become ["object", sorted-key/encoded-value pairs]. Type tagging the full tree prevents ordinary input lists/objects from impersonating numeric tags. Float NaN bit patterns are intentionally not distinguished.

The database stores the hash and validation findings, not the raw typed tree. Hashes identify representation/content, not business equivalence or human approval. Existing schema, event metadata and JSON-compatible hashes are unchanged. Cyclic containers, arbitrary Python objects and non-string dictionary keys in extended evidence are outside this source contract. This change does not add a data-upload API, process-crash durability tests or concurrent-write guarantees.

Actual gates: 38 Python tests passed (23 unit / 15 HTTP), all 7 existing Playwright scenarios passed. No fixtures or seeded defects changed. Human review of the technical evidence format remains pending. The separately requested independent-oracle contract has not been approved or implemented in this follow-up.

## Developer walkthrough traceability - 2026-12-07

User-approved feature scope: select a synthetic scenario, inspect input and expected results with reasons, run checks, attempt server approval, and view the associated persisted event. This implements that walkthrough; it does not resolve the separately discussed independent runtime oracle or approve new numeric/geometry policies.

| Scenario / source | Independent expectation | Evidence |
|---|---|---|
| seeded / REQ-01, REQ-02 | Correct values 1000/960/0; BUG-001 modern values 1200/960/400; deltas 200/0/400; approval rejected | test_developer.py literal catalogue assertions; test_api.py developer scenario matrix; developer.spec.cjs seeded rejection |
| fixed / REQ-01, REQ-02 | Both systems yield 1000/960/0; approval accepted | Same API matrix; corrected-scenario browser test on seeded main server |
| missing-id / AGENTS.md validation, REQ-02 | Missing ID blocks comparison and approval | API matrix; missing-id browser test |
| duplicate-id / AGENTS.md validation, REQ-02 | Duplicate ID F-001 rejected before identifier indexing | API matrix; duplicate-id browser test |
| nan / existing non-finite validation, persistence, REQ-02 | Real float NaN rejected; failure persisted | Unit type check; API matrix; nan browser test |
| decimal / REQ-01 and Decimal rule | (0.3 - 0.1) * 3 = 0.6, with exact string response for fractions | Unit literal/type checks; API matrix; Decimal browser test |
| User scope / isolation and evidence | Scenario calls leave SEED and server mode unchanged; event response equals history and independently committed SQLite row | test_developer_scenarios_do_not_change_main_data_or_server_mode; test_developer_scenarios_use_real_comparison_approval_and_persistence |
| Server-owned actions / fail-closed persistence | Unknown scenario/action rejected, client result overrides rejected, storage error does not claim an event | test_developer_rejects_unknown_scenarios_and_client_supplied_results; test_developer_storage_failure_never_claims_a_committed_event; browser storage-error test |
| UI state / mobile | Scenario switch clears earlier results; controls lock while executing; tables scroll inside their containers | developer.spec.cjs mobile/state test; desktop/mobile inspection |

Scenario definitions are in forestqa/developer.py. Numeric expectations are literal documented examples and are not calculated by production code. Each get_scenario call returns a deep copy; the display catalogue converts source values to text solely for JSON-safe presentation, preserving an explicit NaN (float) label. Display records are never used as business input or indexed by stand ID. Actual calculations still validate the original source snapshot before identifier dictionaries are built.

Both routes share Handler.evaluate_and_log with the original API: validate, compute, decide, create event, commit, respond. Developer audit retains HTTP 200 for a computed discrepancy and 422 for invalid input; developer approval uses 200/409. The envelope contains scenario_id, status, approved (null for comparison), comparison and the committed event. Scenario identification is recorded in findings and fixture_version=developer-scenarios-v1; the main fixture version remains synthetic-stands-v1. Every action creates a new event/run/correlation ID, with no implied approval of an earlier review.

Legacy APIs and original regression expectations are unchanged. All 46 Python tests and 15 Playwright tests passed. Scope acceptance is recorded; human implementation review remains pending. Earlier statements about the oracle being pending remain valid: displaying expected values does not add an oracle gate.

## Accepted independent-oracle contract - 2026-12-07

The assistant proposed literal F-001=1000, F-002=960, F-003=0 for their current inputs, independent checks of both adapters, and rejection when an expectation is missing or inapplicable to changed inputs. User response: **"toteuta suunnitellusti"**. Contract accepted by the user; implementation review remains pending. Earlier statements that this specific contract was unanswered are superseded by this entry. No other numeric/geometry policy or illustrative REQ-05/09/10/11 identifier is approved by implication.

| Reference ID | Area | Protected | Density | Expected | Basis |
|---|---:|---:|---:|---:|---|
| F-001 | 12 | 2 | 100 | 1000 | Accepted REQ-01 baseline example |
| F-002 | 8 | 0 | 120 | 960 | Accepted REQ-01 baseline example |
| F-003 | 5 | 5 | 80 | 0 | Accepted REQ-01 baseline example |
| F-DEC | 0.3 | 0.1 | 3 | 0.6 | Preserve the previously accepted Decimal demonstration; no general rounding policy |

Runtime references are literal data in forestqa/oracle.py, version `req01-examples-v1`. The verifier never calls harvestable_volume, make_records or either adapter to produce expectations. IDs match exactly; area/protected/density match by finite Decimal equality. Names are descriptive. All input rows must have applicable references; unused extra reference cases are allowed. Unknown IDs yield MISSING_EXPECTATION; changed numeric inputs yield INPUT_MISMATCH. Both cases expose expected=null, avoiding presentation of a stale value as applicable. Invalid/duplicate/missing comparison coverage fails before dictionary indexing. Invalid, duplicate or empty reference catalogues return UNAVAILABLE. Source validation failures leave the runtime verification NOT_RUN. Only PASS can contribute to approval.

Every HTTP approval requires valid input, nonempty discrepancy-free comparison and independent PASS, then commits the SQLite event before returning success. A UI preflight is not sufficient: POST recomputes from the current server snapshot. The existing can_approve predicate checks only comparison agreement; Handler.evaluate_and_log combines it with the independent result. The public Python app.audit and GET /api/audit preserve comparison-only payloads and event semantics for compatibility. Their PASS is not a correctness/approval claim. The UI now calls GET /api/verification, which returns the same comparison plus independent results and a committed event. Developer checks use the same path.

| Contract / requirement | Test evidence |
|---|---|
| REQ-01: correct/correct, correct/wrong, wrong/correct and wrong/wrong results | test_oracle.py: test_both_erp_outputs_must_match_the_independent_value |
| Approved coverage policy: unknown and changed inputs fail; equivalent Decimal inputs retain applicability | test_oracle.py: unknown_identifier, changed_calculation_inputs, equivalent_decimal_representations tests |
| Missing/invalid reference data and invalid actual values fail closed | test_oracle.py: missing_and_invalid_reference_catalogues, non_finite_or_missing_actual_values tests |
| Validate before indexing all source/result/reference identifiers | test_oracle.py: result_coverage_and_duplicate_ids, invalid_source tests |
| Existing Decimal behavior | test_oracle.py: test_accepted_decimal_demonstration_remains_supported; existing Decimal/API/browser regressions |
| REQ-01/02: shared production fault cannot be approved and rejection persists | test_api.py: test_REQ_01_shared_wrong_calculation_cannot_be_approved (real calculator fault injection) |
| REQ-02: missing/stale references, UNAVAILABLE and NOT_RUN block approval | test_api.py: missing_or_stale_reference and unavailable_or_unexecuted_oracle tests |
| Accurate developer demonstration and committed evidence | test_api.py: test_developer_both_wrong_has_agreement_but_failed_oracle_and_rejected_approval; developer.spec.cjs both-wrong browser test |
| UI approval requires independent execution | developer.spec.cjs: main approval stays disabled when independent verification is not executed |
| Fixed data passes; persistence failure never claims success | test_api.py: test_fixed_verification_passes_and_storage_failure_is_fail_closed |

Developer scenario `both-wrong` explicitly runs the preserved BUG-001 calculation for both adapters without global monkeypatching or changing SEED/server.fixed. ERP comparison returns PASS with deltas 0; independent checks fail for F-001/F-003 and approval returns 409. Catalogue version is now developer-scenarios-v2. Existing six scenarios and their business expectations remain intact; catalogue membership/version assertions were updated for this authorized addition, not to conceal a failure.

Oracle findings persist the version, REQ-01, failure code, identifier and expected/actual values where applicable. Existing event columns and transaction behavior are unchanged. Approval events retain their existing REQ-02 requirement_ids, with REQ-01 recorded on oracle findings. Each request remains a fresh event/run/correlation; this is not human review correlation.

Quality gates: 60 Python tests passed (35 unit / 25 HTTP integration, 14.286 s); 17 Playwright tests passed (9.8 s). Desktop/mobile result views inspected without page-wide overflow or JavaScript page errors. General range, precision/rounding and geometry policies remain open. The limited reference catalogue rejects unsupported inputs rather than asserting their business validity.
