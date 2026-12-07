# ForestQA QA gap analysis

Assessment date: 2026-12-05

Branch: `feature/forestqa-v0.2`

Inspected HEAD and baseline tag: `c707b8c30d69d45b9adab1277457e877590f6a5f` (`v0.1.0`)

Assessment: Codex, repository inspection, existing test execution and isolated diagnostic probes.

Human review of this analysis and proposed changes: **pending**.

## Scope and evidence rules

This assessment covers the user's twelve target requirements. T01–T12 below are assessment references to that list, not newly approved business requirement IDs. Existing REQ-01/REQ-02 mappings are retained.

Only this document and IMPLEMENTATION-PLAN.md are updated. Application code, existing tests, fixtures, workflows, Git history and tags are unchanged. Test execution regenerates ignored reports/databases. The pre-existing untracked file `uusi 135.txt` is outside scope.

- **IMPLEMENTED**: the scoped behavior exists and is supported by executed tests/probes. This is not a claim of exhaustive coverage.
- **PARTIAL**: useful implementation exists, but a target behavior, acceptance policy or essential evidence is incomplete.
- **MISSING**: the target capability has no executable implementation.
- **NOT VERIFIED**: available evidence cannot establish the claim. This does not imply failure.

## Git history: confirmed facts

The actual ancestry is:

```text
f7a0925  feat: implement ERP data validation   [root commit]
   |
c707b8c  ForestQA v0.1 baseline               [HEAD, feature/forestqa-v0.2, v0.1.0]
```

- `f7a0925` introduces 44 files and 1,574 text insertions: the application, validation/comparison/approval/audit modules, UI, tests, fixtures and CI configuration. Its title understates its scope.
- `c707b8c` adds one blank line to docs/AI-review.md. It introduces no application or test behavior.
- Before this review's documentation edits, `git diff v0.1.0 HEAD` and the tracked working-tree diff were empty. There are no implementation commits after the baseline.
- The baseline already contains the forest UI, SQLite history and metadata declaring application version 0.2.0. The v0.1.0 tag therefore does not identify a simpler pre-validation application.
- `git remote` returns no configured remotes. Hosted Actions runs and repository protection rules cannot be associated with this checkout.
- The existing documents describe historical RED/GREEN work, but the two-commit graph cannot independently prove that sequence. Commit titles alone are not coverage evidence.

Do not re-create features based on the apparent order of the supplied commit titles. Do not move the tag or rewrite history without separate human authorization.

## Actual test execution

Environment: Windows; Python 3.11.9; SQLite 3.45.1; Node.js v24.23.0. Existing installed dependencies were used; no installation or dependency changes were made.

| Execution | Command | Actual result |
|---|---|---|
| Python run 1, launched alongside Playwright | `python -B -m unittest discover -s tests -v` | 26 tests; 25 passed, 1 error; 12.140 s; exit 1 |
| Python isolated rerun, after both initial processes completed | Same command, unchanged files | 26 passed; 3.919 s; exit 0 |
| Playwright | `npm test` | 7 passed; 15.2 s; exit 0 |
| Hosted CI, required checks and deployment | Not available from this checkout | **NOT VERIFIED** |

Python comprises 19 unit tests and 7 real HTTP integration tests. Playwright comprises one API-only scenario and six scenarios using a browser. Neither suite reported skipped tests. The geometry test file defines no tests; it contributes zero executions.

The initial error was the `/static/styles.css` subtest of `test_local_ui_assets_are_served_with_correct_content_types` at tests/test_api.py:103: its five-second urllib request timed out. The server subsequently reported HTTP 200 and a connection-aborted write after the client disconnected. Other asset subtests completed. The isolated rerun passed. The root cause is **not established**; concurrent execution is context, not a proven explanation. Preserve this intermittent reliability observation rather than reporting an unconditional first-run pass.

Playwright evidence is generated under `playwright-report/` and `test-results/`. These are ignored and may be replaced by future runs. Earlier counts in README/QA-review are historical records; the table above records this assessment's actual runs.

## Requirement coverage matrix

| Target | Status | Confirmed implementation and evidence | Gap / qualification |
|---|---|---|---|
| **T01 Empty datasets** | **IMPLEMENTED** | validation.py:5–14 rejects an empty ID sequence; approval.py:4–5 rejects an empty comparison. Existing `test_empty_dataset_is_rejected` and `test_empty_comparison_blocks_approval` pass. Diagnostic HTTP approval with SEED=[] returns 409 and stores REJECTED. | Empty-input HTTP behavior is currently demonstrated by an exploratory probe, not a permanent regression. There is no dataset upload API. |
| **T02 Missing identifiers** | **IMPLEMENTED** | validation.py:8 rejects non-string, empty and whitespace-only IDs before indexing. The invalid fixture's empty-ID case passes; additional probes reject None and whitespace. HTTP None-ID approval returns 409 and stores REJECTED. | Permanent fixture covers an empty string, not every missing-ID representation. Identifier normalization rules are unspecified. |
| **T03 Duplicate identifiers** | **IMPLEMENTED** | validation.py:10 and comparison.py:9–12 validate before ID dictionaries. Fixture, comparison and real HTTP duplicate-ID regressions pass. | Uniqueness is exact, case-sensitive string equality. Case/whitespace normalization is a policy question, not an asserted defect. |
| **T04 Negative areas and invalid numeric values** | **PARTIAL** | validation.py:27–33 parses Decimal-compatible values and rejects malformed/non-finite values. Probes reject 'abc', 'NaN' and float infinity. | Negative area, protected area and density, and protected > total area are accepted. A negative-area dataset is actually approved in a diagnostic HTTP request. Existing numeric-negative/non-finite regression coverage is absent. Bounds beyond negative-area rejection need explicit policy. |
| **T05 Decimal precision and rounding** | **PARTIAL** | business_rules.py and comparison.py use Decimal. Existing tests verify (0.3 - 0.1) * 3 = 0.6 and fully protected area = 0. Integer API compatibility is retained; fractions serialize as strings. | No explicit precision, quantization, rounding stage/mode, tolerance or magnitude contract. A probe shows default precision 28 alters a 29-digit identity calculation. Whether that magnitude is permitted is unapproved. No rounding tie/boundary tests exist. |
| **T06 GeoJSON geometry validation** | **MISSING** | geometry.py and test_geometry.py contain explanatory docstrings only; geometries.geojson is an empty FeatureCollection. | No parser/validation functions, substantive fixtures, executed tests or approval integration. File presence is not coverage. |
| **T07 Server-side approval validation** | **PARTIAL** | app.py:60–90,114–124 recomputes server-owned data and commits the decision before returning success. Existing tests verify 409 for seeded discrepancies/duplicates, 200 for fixed data and 503 on a mocked storage failure. Probes also verify empty/missing-ID rejection. | The gate checks agreement, not independent correctness; negative areas and equal wrong outputs can reach APPROVED. The test named `test_REQ_02_server_rechecks_data_before_approving` enables fixed mode and posts approval; it does not change data between a prior review and approval. |
| **T08 Persistent SQLite audit log** | **PARTIAL** | audit_log.py implements the twelve-column table, NOT NULL ID, parameterized transactional inserts, persistent path, UUID/time/hash/version metadata and history reads. Four storage tests pass for schema, reopen/reinitialize persistence, duplicate protection and NULL constraints; HTTP and UI history tests pass. | Confirmed gap: a float NaN fails hashing/serialization and returns 422 with no persisted rejection event. 'NaN' as text is rejected and logged. Process-crash durability, concurrent load, schema migration and malformed stored JSON are not tested. Existing persistence should be extended, not replaced. |
| **T09 Independent business-rule fixtures** | **PARTIAL** | business_cases.json contains literal 1000/960/0 expectations with REQ-01 references. test_documented_business_cases reads those values instead of generating expected values with production code; original regressions contain independent literals too. Values agree with the documented formula. | Only three cases; no reviewed range/rounding/geometry expectations. Formal human approval/provenance is not evidenced. Fixtures are used in tests, not as a runtime oracle. Independence of stored expectations is visible; historical independent authorship cannot be established from the root commit. |
| **T10 Identical incorrect results in both ERPs** | **MISSING** | comparison.py:17–21 reports PASS when values are equal; both adapters use the same harvestable_volume function. | Fault injection making both use area * density yields 1200/960/400 in both systems, all PASS, HTTP 200 approved=true and a stored APPROVED event despite the documented expected 1000/960/0. No runtime oracle or dedicated shared-defect regression exists. |
| **T11 Requirement-to-test traceability** | **PARTIAL** | QA-model.md maps REQ-01/02 and technical task sources to tests. The business fixture stores requirement_id; AI-review.md records suggestions and pending human review. | No complete approved catalogue for all twelve targets. REQ-05/09/10/11 were illustrative labels. Many tests lack stable target IDs; fixture requirement_id is not asserted. Validation events can have an empty requirement_ids list. No automated traceability-completeness check. |
| **T12 Playwright and CI/CD quality gates** | **PARTIAL** | Seven Playwright scenarios pass on Chromium; two server modes and isolated test databases are configured. qa.yml runs Python and Playwright on push/pull_request and uploads the HTML report even on failure. | Hosted execution/required merge checks are NOT VERIFIED. CI uses Ubuntu/Python 3.12/Node 22, unlike this local environment. It uses npm install rather than npm ci. No deployment/release stage exists. An observed Python timeout remains unexplained. |

Supporting evidence that must remain **NOT VERIFIED**:

| Evidence item | Status | Reason |
|---|---|---|
| Human approval of requirement definitions and fixture expected values | **NOT VERIFIED** | Existing documents explicitly record pending human review; no approval artifact found. |
| Successful hosted CI on c707b8c | **NOT VERIFIED** | No configured remote or associated workflow-run evidence. Local tests do not prove hosted execution. |
| Enforced branch protection / required quality checks | **NOT VERIFIED** | Repository hosting settings unavailable. A workflow file alone does not enforce merging rules. |
| Historical TDD sequence and pre-feature backward compatibility | **NOT VERIFIED** | Feature implementation is in the root commit; the tag contains that implementation already. |

## Diagnostic probes and confirmed risks

These probes are supplementary observations, not added tests or part of the 26/7 counts. They use synthetic inputs, reversible in-memory unittest.mock patches and a temporary SQLite database. The default data/forestqa.db and repository fixtures were not changed. The HTTP API exposes no dataset upload, so these represent internal/import-boundary cases and future adapter risks, not ordinary client-provided payload exploits.

| Risk | Priority | Reproduction / actual observation | Implication |
|---|---|---|---|
| R1 Shared wrong calculation passes approval | P0 | Patch `forestqa.business_rules.harvestable_volume` to return Decimal(area) * Decimal(density), ignoring protected area for both adapters. GET /api/audit returns PASS for F-001=1200, F-002=960, F-003=400. POST /api/approve returns 200/true and stores APPROVED. Independent documented values are 1000/960/0. | Runtime equivalence cannot establish correctness; the independent fixture suite would catch the altered rule if run, but the runtime gate does not. |
| R2 Negative-area data can be approved | P0 | Patch app.SEED to [("NEG", "Synthetic", -1, 0, 100)] with fixed=True. Validation accepts it; both systems compute -100; approval returns 200/true and stores APPROVED. | Add reviewed bounds at the existing validator and cover the full approval path. |
| R3 Non-finite rejection can escape audit history | P1 | For a source area float("nan"), POST /api/approve returns 422, approved=false, “Out of range float values are not JSON compliant”; event count is unchanged. For the string "NaN", it returns 409 and adds REJECTED. | make_event's allow_nan=False serialization at audit_log.py:70–71 fails after validation detects the invalid number but before write_event. Rejection remains fail-closed, but the audit trail is incomplete and error behavior varies by representation. |
| R4 Precision policy is implicit | P1 | harvestable_volume("12345678901234567890123456789", "0", "1") returns 1.234567890123456789012345679E+28 under precision 28 / ROUND_HALF_EVEN, not the exact input integer. | Decimal avoids binary-float artifacts but still obeys finite context precision. Define supported magnitudes and rounding before claiming exactness. |
| R5 Geometry checks are absent | P1 | No functions or executable tests in the geometry files. | Do not describe a valid comparison as geometry-validated. |
| R6 Test/CI/release evidence is incomplete | P1 | One local timeout, successful unchanged rerun, no configured remote, tag/application version mismatch. | Investigate reliability and establish an auditable release/CI record before treating the gate as enforced. |

Priorities are QA recommendations, not business approvals. P0 addresses false-positive approval; P1 addresses missing validation, audit evidence and reliable release verification.

## Confirmed strengths to preserve

- Empty/missing/duplicate identifiers are checked before dictionary construction.
- The supplied schema, committed SQLite writes and history display work for covered inputs.
- Browser approval is backed by server computation and storage failure blocks success.
- Literal fixtures and the deliberate BUG-001 regression remain intact.
- Existing app.records/app.audit entry points and current API payload shapes are covered by regressions.
- UI assets use explicit routes; database/source path rejection tests pass on the rerun.
- Local tests introduce no third-party Python runtime dependency.

The seeded default-v2 defect is intentional and is not a recommendation to “fix” the training scenario. Preserve both seeded and --fixed modes.

## Assumptions and decisions requiring human review

No tolerance, rounding mode, area unit, coordinate reference system, supported geometry type, topology acceptance rule, identifier normalization rule or production authentication requirement is inferred as approved. In particular, negative-area rejection is a target supplied in this assessment; protected-area bounds, density bounds and numeric precision still need precise acceptance criteria.

The application is a synthetic demo without a general data-ingestion endpoint. Authentication, real ERP transactions, retention policies and production tamper resistance are deployment decisions, not automatically authorized additions.

Recommendations and proposed acceptance tests are in IMPLEMENTATION-PLAN.md. No implementation changes are made by this assessment.

## Regression evidence update - 2026-12-07

The assessment above is retained as the historical 2026-12-05 snapshot. Four new tests in tests/test_api.py now replace the T01/T02 empty/missing-ID approval probes with permanent HTTP regressions and cover T07 data changes between a successful review and approval. Rejection event IDs/findings are checked through history and a separate SQLite connection; the previous review is retained unchanged.

Actual local results: 30 Python tests passed (19 unit / 11 HTTP) in 6.538 s, and 7 Playwright tests passed in 13.4 s. Existing tests and fixtures were preserved. Sequential execution did not reproduce the historical timeout; no root cause or general reliability fix is claimed. T07 remains PARTIAL because independent correctness is unresolved; R1-R5 and hosted CI/required-check evidence are unchanged. Human review remains pending.

## Non-finite audit gap update - 2026-12-07

R3 is fixed for the documented float/Decimal/string representations: validation failures now reach SQLite instead of failing during hash serialization. Regression tests cover all three numeric fields, failed GET comparisons, POST rejections and unavailable storage. Finite Decimal source values no longer disconnect HTTP requests during audit serialization. Ordinary JSON-compatible hashes remain unchanged; extended evidence is versioned and type-tagged (see QA-model.md).

Current local evidence: 38 Python tests passed (23 unit / 15 HTTP, 11.157 s); 7 Playwright tests passed (6.1 s). T08 remains PARTIAL overall: this does not establish process-crash durability, concurrency, migration or retention policies. Independent-oracle approval remains pending; R1/R2/R4/R5 and hosted gate evidence are unresolved. Human review is pending. Historical observations above are retained as dated evidence.

## Developer demonstration coverage - 2026-12-07

Six approved-scope developer scenarios now expose existing behavior through the UI and new isolated API actions. There are 46 passing Python tests (26 unit / 20 HTTP integration) and 15 passing Playwright tests. Each developer action is linked to a committed SQLite event with scenario/version metadata; main dataset and mode isolation are covered. UI examples make the current strengths and known seeded defect demonstrable.

This is new demonstration/integration coverage, not resolution of the independent runtime oracle (R1), negative bounds (R2), rounding policy (R4), geometry (R5), hosted CI or human requirement approval. Expected literals shown in the UI do not participate in the runtime approval gate. Feature scope was accepted; implementation review remains pending.

## Independent correctness risk update - 2026-12-07

R1 / T10 is now addressed for the accepted finite reference catalogue. A real shared-calculator fault injection produces ERP agreement at 1200/960/400 but the independent literal verifier rejects against 1000/960/0; HTTP approval returns 409 with committed findings. The new both-wrong developer scenario exposes the same behavior. Missing or input-inapplicable references and UNAVAILABLE/NOT_RUN verification also block approval. This supersedes earlier statements that the bounded oracle contract was unanswered or runtime verification was absent.

Latest evidence: 60 Python tests passed (35 unit / 25 HTTP, 14.286 s), 17 Playwright tests passed (9.8 s), desktop/mobile inspected. Legacy comparison-only endpoints remain comparison-only by design; the UI and approval use the stronger path. T07 is improved but does not imply all numeric/geometric policies are defined. Negative or other unsupported inputs lack applicable references and cannot be approved; R2's explicit general bounds contract remains open. R4/R5, hosted gates and human implementation review also remain open. The precise accepted coverage and requirement/test mapping are in QA-model.md.
