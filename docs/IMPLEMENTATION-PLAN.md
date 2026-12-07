# ForestQA implementation plan

Date: 2026-12-05

Basis: QA-gap-analysis.md, HEAD c707b8c, branch feature/forestqa-v0.2, tag v0.1.0.

Status: **proposal only; human review pending**. No application/test/workflow implementation is authorized by this analysis turn. No commit is created.

## Starting point: preserve the working system

The current baseline already includes validation, Decimal arithmetic, comparison, server approval, SQLite audit storage/history, independent literal fixtures, the forest UI and a GitHub Actions workflow. Reuse these components and their public entry points.

Actual evidence: the first Python run had 25 passes and one static-asset request timeout; an unchanged isolated rerun passed all 26 tests. Playwright passed all seven tests. Hosted CI and branch protections are not verified. See the gap analysis for exact commands, durations and the diagnostic findings.

Do not reimplement empty/missing/duplicate-ID checks, replace SQLite, recreate the history UI, remove the seeded defect, or change existing expectations to match production outputs. Keep the existing 19 unit / 7 HTTP tests and seven Playwright scenarios enabled.

## Work sequence and acceptance evidence

### 1. Confirm requirement contracts and traceability — P0 prerequisite

Targets: T04, T05, T06, T09, T10, T11.

- Review the twelve assessment targets and map them to a canonical requirement catalogue. Reconcile existing REQ-01/02 with illustrative REQ-05/09/10/11; do not silently relabel approved requirements.
- Confirm negative-area rejection; specify total/protected area relationships, density bounds, treatment of bool/null/strings, and accepted numeric representations.
- Define precision, supported magnitude, unit, rounding mode, quantization scale, rounding stage and any comparison tolerance.
- Define geometry scope: accepted GeoJSON structure/types, coordinate system, coordinate validity, ring/topology rules, empty/null geometry handling, area relationship and tolerances.
- Define the independent runtime oracle contract: expected values and coverage must come from reviewed business requirements, not either ERP adapter or the same production calculation function.
- Record requirement owner/reviewer, source, rationale, approval state and fixture version. Pending business decisions remain visibly pending.

Exit evidence: human-reviewed acceptance criteria and independent synthetic examples sufficient for RED tests. No requirement approval is performed by the agent.

### 2. Add independent correctness to the existing approval pipeline — P0

Targets: T07, T09, T10; risk R1.

**RED:** Add a regression where both adapters return the same wrong values. Use literal F-001=1000, F-002=960, F-003=0 expectations from the established examples; injected equal wrong results are 1200/960/400. Cover correct/correct, correct/wrong, wrong/correct and wrong/wrong combinations. Add missing/incomplete oracle coverage cases according to the reviewed contract.

**GREEN:** Extend the comparison result or add a small independent verification component consumed by the existing server approval path. Require validation success, ERP comparison success and independent correctness before approval. Do not call harvestable_volume to create the oracle's expected values. Do not treat agreement or an unexecuted oracle as success.

**REFACTOR:** Preserve original comparison-array consumers and existing function signatures where feasible. Introduce any richer outcome/version change explicitly, with compatibility tests. Avoid creating a second approval or persistence subsystem.

Acceptance evidence: identical wrong values produce a deterministic failed verification and a server rejection with a committed finding; valid reviewed cases still approve. BUG-001 remains detectable in default mode; --fixed passes the approved examples. A Playwright test should show rejection despite ERP-to-ERP equality.

Dependency: step 1's oracle contract. Existing literal examples can establish the first RED case before broader policy decisions.

### 3. Complete numeric bounds and precision handling — P0/P1

Targets: T04, T05, T07; risks R2/R4.

**RED:** Extend validation tests with negative total/protected areas, protected > total, negative density and zero/boundary cases only after their rules are reviewed. Add malformed strings, null/bool, NaN and infinity representations, plus equivalent HTTP rejection cases. Add independently calculated rounding ties, below/above ties, fractional areas/density and maximum-magnitude cases.

**GREEN:** Extend forestqa.validation rather than replacing it. Keep checks before ID dictionary conversion. Establish an explicit Decimal context/quantization strategy at the reviewed calculation boundary; reject unsupported values rather than accidentally accepting or rounding them.

**REFACTOR:** Centralize error classification and numeric policy while retaining current integer payload compatibility. Clarify fractional string serialization and any future API contract change.

Acceptance evidence: the negative-area probe becomes a permanent rejecting regression; approved boundary cases pass; invalid/non-finite input never reaches successful approval; precision/rounding matches reviewed literals under both adapters.

Dependency: step 1. Do not choose a rounding policy merely because Python's default is ROUND_HALF_EVEN.

### 4. Close the invalid-input audit gap using existing storage — P1

Targets: T08, T04; risk R3.

**RED:** Add a regression for float NaN that currently returns without an event, and compare it with string "NaN". Specify expected rejection status and audit payload before implementation. Cover other supported invalid representations and a failure while persisting the rejection.

**GREEN:** Separate raw-input evidence preparation from business-value conversion so invalid values can be represented safely and deterministically in a rejection record. Define the dataset-hash canonicalization contract for rejected input. Do not silently coerce invalid input into valid business data. Reuse initialize_database/write_event and transactional behavior.

**REFACTOR:** Use a consistent event/error path; preserve the rule that no successful approval response precedes commit.

Acceptance evidence: each supported invalid input produces the reviewed failure response and a durable rejection event; storage failures remain fail-closed. Add process-restart visibility and concurrent unique-event tests if audit reliability requirements call for them. Schema migration/retention changes need separate scope; existing storage is not replaced.

Dependency: step 1's representation contract; can proceed independently of geometry.

### 5. Implement the defined geometry subset — P1

Target: T06, then T07.

**RED:** Replace the reserved geometry test file with real tests only after independent expected outcomes are reviewed. Populate synthetic fixtures for valid geometry, malformed/empty input, invalid coordinates, open rings, self-intersections and supported multipart cases as applicable. Cases must reflect the agreed scope rather than assumed rules.

**GREEN:** Implement the smallest required validator in forestqa.geometry and integrate its result into server approval. If topology requires a library, select and document it based on the agreed capability; do not add dependencies merely to fill the module.

**REFACTOR:** Keep structural parsing, geometric validity and business area rules distinguishable in findings without duplicating numeric or identifier checks.

Acceptance evidence: real geometry tests are discovered and executed; invalid required geometry blocks approval and produces a persistent finding; valid synthetic cases preserve the existing happy path.

Dependency: step 1's geometry specification. Do not claim geometry coverage from an empty FeatureCollection or an import-only test.

### 6. Expand integration coverage at the existing boundaries — P1

Targets: T01–T03, T07–T11.

- Promote confirmed empty/missing-ID HTTP probes into permanent tests; retain existing duplicate coverage.
- Add a stale-review regression: obtain a successful comparison, change the server-side dataset, then request approval and verify it uses current validated data. The current implementation recomputes, but the existing test name alone does not prove this sequence.
- Verify review/approval correlation requirements if introduced; current event/run/correlation IDs are generated per request.
- Extend independent fixtures additively. Record source requirement, reviewed expectation and human status; never regenerate expected values from production outputs.
- Ensure every canonical requirement links to meaningful test assertions and event findings where applicable. Add a lightweight completeness check after the requirement catalogue is settled.
- Add browser scenarios for newly introduced business behavior, including equal-but-wrong rejection and invalid-data findings, while retaining all existing UI tests.

Acceptance evidence: traceable tests cover server enforcement rather than relying solely on disabled buttons; all original expected values and seeded-defect regressions remain intact.

### 7. Establish reproducible and evidenced quality gates — P1

Target: T12; risk R6.

- Investigate the observed five-second static-asset timeout with unchanged tests, isolated versus overlapping suite runs, server readiness/timing and retained logs. Identify a cause before changing timeout policy; do not hide failures with arbitrary retries or disabling tests.
- Retain the current Python/API and Playwright gates, two application modes and report upload.
- After verifying the lockfile, prefer npm ci for repeatable CI installs. Consider a structured Python test report and preserve logs on failure; avoid unnecessary runtime dependencies.
- Verify the existing workflow in its configured Ubuntu/Python 3.12/Node 22 environment. A Windows Python 3.11/Node 24 pass is not equivalent evidence.
- Once an authorized repository remote/run is available, record the run URL, exact commit SHA, results and artifacts. Check whether quality checks are required for merging.
- Decide separately whether a deployment/release pipeline is required. No deployment stage currently exists.
- Resolve the v0.1.0 tag/application-0.2.0 naming inconsistency through a human release decision. Preserve existing history and tags unless explicitly authorized otherwise.

Acceptance evidence: successful hosted run for the reviewed SHA, known required-check configuration, reproducible dependency installation and documented handling of the observed intermittent failure. Any hosting configuration or release changes require their own authorization.

## Suggested delivery order

1. Contract/fixture review and traceability decisions.
2. Equal-wrong regression and runtime oracle integration; negative-area rejection in parallel only after its contract is settled.
3. Decimal boundary policy and invalid-input audit reliability.
4. Defined geometry subset and server integration.
5. Remaining API/UI regressions and hosted gate evidence.

This is a work ordering proposal, not authorization to spawn parallel agents or modify files now. The independent oracle and numeric approval false positives have higher priority than UI expansion.

## Completion criteria for a future implementation

- Approved target contracts are linked to independent expected results and executable tests.
- All existing regressions pass without fixture manipulation or disabled tests.
- Identical wrong results, invalid numeric data and required invalid geometry cannot be approved.
- Supported rejected requests remain auditable; failed persistence never reports successful approval.
- Decimal results follow the approved precision/rounding contract.
- Hosted test results and enforced merge checks are evidenced, or remain explicitly NOT VERIFIED.
- README, QA-model and AI-review are updated with actual results and human review status in that authorized implementation phase.
- No commit, push, tag movement or business approval occurs without human authorization.

This assessment only updates the two requested analysis/plan documents.

## Progress follow-up - 2026-12-07

The user's request to continue the project authorized the existing-contract regression subset of step 6. Four additional HTTP tests now cover empty/missing-ID rejections and changed server data after a passing review, including committed findings and preserved history. No production behavior or fixtures changed. Local gates passed: 30 Python tests (19 unit / 11 HTTP) and 7 Playwright tests. See QA-model.md and AI-review.md for traceability and fault-injection evidence.

This completes only that regression subset. Step 1's business decisions, the independent runtime oracle, numeric/geometry policies, invalid non-finite audit handling and hosted gate evidence remain outstanding. Historical proposal-only statements above describe the prior analysis turn; they are not a claim that this follow-up has implemented or approved the full plan.

## Audit reliability progress - 2026-12-07

Step 4's supported non-finite audit gap is now repaired: float/Decimal exceptional values produce persistent rejections, storage failure stays fail-closed, and ordinary JSON hashes are preserved. Finite Decimal inputs also survive audit serialization. The typed evidence contract and exact test mapping are in QA-model.md; human review of the technical format remains pending. Python: 38 passed (23 unit / 15 HTTP); Playwright: 7 passed.

The separate oracle-contract question remains unanswered; steps 1-3 and 5 are not implied complete. Concurrent/crash durability, arbitrary Python source objects, schema migration and retention are outside this repair. The earlier step-6 regression coverage remains intact.

## User-authorized developer mode - 2026-12-07

Completed the separately accepted UI walkthrough scope: six synthetic scenarios, input/expected-result explanations, live comparison/server approval and linked committed audit evidence. Uses the existing validation/calculation/approval/storage path without changing the main dataset or mode. Quality evidence: 46 Python tests and 15 Playwright tests passed; desktop/mobile inspected. See README, QA-model and AI-review for use, mappings and review status.

This completes the developer-mode request, not the broader oracle/numeric/geometry/hosted-CI plan. The oracle contract remains a separate pending decision; no such gate was introduced implicitly.

## Independent correctness delivered - 2026-12-07

The user accepted the bounded oracle contract with "toteuta suunnitellusti" after the explicit values and missing/stale-coverage rule were presented. Step 1's oracle-contract subset and step 2 are now implemented for those baseline references, retaining the already accepted Decimal demonstration. Both adapter outputs must match applicable literal references before HTTP approval; missing, inapplicable, unavailable or unexecuted verification blocks approval. The both-wrong developer case shows ERP PASS, independent FAIL and persisted REJECTED.

Compatibility: comparison-only Python functions and GET /api/audit remain intact; the UI uses the richer GET /api/verification response. Developer catalogue v2 adds one case without changing the prior six numeric expectations. Actual gates: 60 Python tests (35 unit / 25 HTTP) and 17 Playwright tests passed. No fixture manipulation, disabled tests or new dependencies. QA-model records the exact contract; AI-review records authorization and implementation review pending.

Remaining plan work includes numeric bounds/precision/rounding contracts, geometry, broader reference coverage when approved, hosted gate evidence and other previously documented audit reliability limits. This is completion of the bounded oracle scope, not the entire plan.
