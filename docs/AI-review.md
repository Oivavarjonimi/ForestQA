# AI-katselmointiloki – täydennettävä työnäytettä varten

Tämä aloituspaketti on luotu ChatGPT:n avulla. Alla oleva prompt on tarkoitettu käyttäjän omaan Codex-kokeiluun; sitä ei ole vielä ajettu eikä tuloksia pidä väittää toteutuneiksi.

## Prompt
Analysoi docs/QA-model.md:n REQ-01 ja REQ-02. Ehdota riskiperusteisia positiivisia, negatiivisia ja raja-arvotestejä. Perustele odotusarvot vaatimuksesta riippumatta toteutuksesta. Älä muuta sovellusta. Erottele tiedossa olevat vaatimukset avoimista liiketoimintakysymyksistä. Ehdota yhtä API- ja yhtä Playwright-regressiotestiä.

## Oma katselmointi
- Päivämäärä ja työkalu:
- Ehdotettu testi:
- Hyväksytty / hylätty ja perustelu:
- Muutos/commit:
- Ajotulos ja linkki:

## Implemented audit integration – 2026-12-05

Tool: Codex. The original prompt above remains a sample; this entry records the actual audit-integration session.

User authorization: integrate the supplied audit_events DDL, add an Audit history presentation, and adopt the supplied project structure. This authorizes implementation, not business requirement approval.

| AI-generated suggestion/change | Basis | Human review status |
|---|---|---|
| Add explicit NOT NULL to event_id | Verified SQLite permits NULL in a TEXT PRIMARY KEY | Pending |
| Initialize persistent data/forestqa.db and use parameterized committed inserts | User DDL and AGENTS.md | Pending |
| Display actual persisted history instead of prepopulating illustrative events | User history example | Pending |
| Recompute approval on the server and persist before success | Existing REQ-02 and AGENTS.md | Pending |
| Split validation, Decimal rules, comparison, approval and audit storage into modules | User directory layout | Pending |
| Validate IDs before dictionary conversion and preserve BUG-001 | AGENTS.md and existing regressions | Pending |
| Generate UTC/UUID/hash/version metadata; use anonymous-demo without authentication | Technical integration convention, not a business rule | Pending |
| Retain REQ-01/02 in runtime events; defer REQ-05/09/10/11 mapping | Example IDs have no supplied complete requirement definitions | Pending |
| Reserve geometry files and document missing rounding/oracle policies | No reviewed expected behavior supplied | Pending |

Independent expectations: original REQ-01 examples (1000, 960, 0), seeded deltas (200, 400), and direct Decimal identity (0.3 - 0.1) * 3 = 0.6. Expected business values were not obtained from production outputs. Original test files and fixtures were not changed to force a pass.

RED evidence: missing-module/API errors before implementation; 3 new Playwright tests failed and the original 3 passed. Final evidence: 24 Python tests passed, including 5 real HTTP integration tests; all 6 Playwright tests passed. Desktop/mobile screenshots inspected. Details and limits: QA-review-v0.2.md and QA-gap-analysis.md.

AI self-check is recorded separately from human approval. No human acceptance/rejection is inferred from passing tests, and runtime APPROVED means only the demo comparison decision.

Commit/push: none. Human reviewer, decision, rationale and date: pending.

## Forest UI redesign – 2026-12-05

User request: make ForestQA's UI visually similar to https://www.tornator.fi/ and add a forest background. Implementation authorized; human review of the result remains pending.

Reference inspection: the public homepage and its stylesheets use forest green (#31502b), light warm surfaces, lime (#a4c152), large landscape imagery and humanist typography. ForestQA uses its own tree mark, original Finnish copy and local system fonts. No Tornator logo, font file, photography or stylesheet was copied.

AI-generated changes: separate static/styles.css and static/app.js, responsive header/hero/comparison/history/footer, keyboard skip link and table scrolling, reduced-motion support, an original forest image, and an explicit allowlist of public static routes. The existing JavaScript behavior was extracted without changing approval/audit logic. Business requirements and fixtures were unchanged.

Human review: **pending**. No business approval, commit or push was performed.

### Artwork provenance

- Mode: built-in image_gen tool, new generation (no input/reference image).
- Final project asset: static/forest-hero.png.
- Original output retained at C:/Users/extri/.codex/generated_images/01a24589-4395-7d81-bda9-da4853e76d53/exec-1b93e54b-93c9-451d-b68a-2799418317c2.png.
- Purpose: decorative website background; it does not represent ERP source data or a real audited property.
- No external image/font requests occur when ForestQA loads.

Exact generation prompt:

```text
Use case: photorealistic-natural. Asset type: wide website forest hero background for ForestQA, an independent Finnish forestry QA demonstration. Create an original photorealistic panoramic Finnish boreal forest in late summer: tall Scots pine and spruce trunks, lush moss and fern forest floor, layered green canopy, soft morning sunlight and faint atmospheric mist. Natural editorial landscape photography, believable textures, restrained deep forest greens and warm green highlights. Wide horizontal composition, darker uncluttered left half suitable for white HTML headline overlay, brighter sunlit forest depth toward the right. No people, buildings, roads, text, letters, logos or watermark. This is a background image only, not a website mockup.
```

### Actual verification

RED: all three new static asset requests returned 404 before implementation; the new mobile forest design test failed because the hero did not exist. Source/database path rejection already passed.

GREEN: 26 Python tests passed (19 unit tests, 7 HTTP integration tests); all 7 Playwright tests passed. Original seeded/fixed behavior, server approval and audit-history regressions remain green.

Visual inspection: 1440 px desktop and 390 px mobile renders inspected. Forest imagery and text are legible, navigation works, table scrolling stays within its container and history status badges remain visible. No browser page errors; document width was 390 px at a 390 px viewport. Previews: test-results/forest-ui-desktop.png and test-results/forest-ui-mobile.png.


## API regression coverage - 2026-12-07

Tool: Codex. User request: continue the project. Selected scope: existing-contract HTTP regression coverage from implementation-plan step 6. Human review of this change and of existing business requirements remains **pending**.

AI-generated suggestions implemented: add four tests covering empty input, three missing-ID representations, revalidation after a passing review, and recomputation after a protected-area change. Verify response/event correlation, committed SQLite findings and preservation of previous history. No new business rule or canonical requirement ID was introduced.

Expected outcomes come from existing REQ-01/02 documentation and AGENTS.md server-validation/persistence rules. The numeric example is literal (12 - 2) * 100 = 1000; preserved BUG-001 gives 1200 and delta 200. No production calculation generated expected values; fixtures were untouched. Formal human approval of the baseline remains unverified.

Actual verification:

- Baseline: all 26 Python tests passed in 4.508 s.
- RED sensitivity check: a process-local mock bypassed invalid-input evaluation and reused the first successful comparison. All four new tests detected incorrect HTTP 200 approval where 409 was required (six failing assertions including the three missing-ID subcases). An initial constant-response probe also failed at a review row-count assertion; the refined probe preserved the valid review and verified every failure at the approval-status assertion. Production files were never mutated.
- GREEN: removing the in-memory fault required no production change. All 30 Python tests passed in 6.538 s, including 11 HTTP integration tests. This is coverage of existing behavior, not a claim that a new production defect was fixed using TDD.
- REFACTOR review: persistence assertions share `assert_rejection_is_persisted`; no application refactoring was needed.
- Browser gate: `npm.cmd test` passed all 7 existing Playwright scenarios in 13.4 s. Python and browser suites ran sequentially; no tests were disabled. No UI change or new visual inspection was performed.

Compatibility evidence: all original regressions passed, including seeded/fixed results, API comparison payloads, approval, static routes and history. The earlier intermittent timeout did not recur in these runs; its cause is still unestablished. Hosted CI remains unverified. Tests use synthetic inputs and temporary/test-results databases. Pre-existing untracked data files and `uusi 135.txt` were left untouched.

Reviewer, decision, rationale and date: pending. No commit, push or business approval was performed.

## Persistent non-finite rejection audit - 2026-12-07

Tool: Codex. User request: "Kaikki ok. Jatka projektia". Implementation scope: repair the known non-finite audit gap using existing validation, HTTP status conventions and persistent SQLite storage. No new business requirements were approved. A separate human decision was requested for the independent runtime oracle (current literal cases and missing/stale coverage rejection); no answer is recorded at this point, so that work remains pending.

AI-generated change: retain ordinary JSON hashing, but add versioned type-tagged evidence when float NaN/infinity or Decimal values cannot be serialized as ordinary JSON. The full tree is tagged to avoid ambiguity between numeric evidence and user-provided strings/lists. Reuse make_event/write_event and existing transaction/error paths; no duplicate logging subsystem, schema migration or new dependency. Human review of this technical format: **pending**.

Tests were added before production edits. RED: `python -B -m unittest discover -s tests -v` ran 38 tests in 8.405 s and failed with 16 failures / 22 errors (counts include subtests). Float inputs returned serialization errors instead of committed rejections; Decimal inputs caused unhandled serialization exceptions and disconnected HTTP requests. String controls and existing regressions continued to work. One new compatibility test already passed against the original implementation.

GREEN: after the audit serialization fix, the same full command passed all 38 tests in 11.157 s (23 unit / 15 HTTP). Thirty approval subcases exercise ten representations across all three numeric fields; separate tests cover failed GET audit logging, storage failures, exact finite Decimal output and independent hash-format literals. Expected business value 0.6 comes from the existing documented arithmetic, and expected hash preimages are explicit test literals rather than production-generated expectations.

REFACTOR review: evidence encoding is isolated in two private helpers; existing transaction, validation, calculation and approval functions retain their interfaces. No additional application refactoring was needed. Original test cases, fixtures and BUG-001 are retained.

Browser gate: `npm.cmd test` passed all 7 existing Playwright tests in 6.1 s, sequentially after Python. The manually running fixed demo was stopped for the test ports, then restarted with --fixed. GET /api/v2 returned the expected 1000/960/0 afterward. UI code was unchanged; no new visual inspection is claimed. Hosted CI and branch protections remain unverified.

No commit, push or business approval. Human reviewer, decision, rationale and date: pending.

## Developer mode implementation - 2026-12-07

User request: add a developer mode to illustrate ForestQA behavior. Proposed scope: scenario selection (BUG-001, corrected calculation, missing ID, duplicate ID, NaN and Decimal), visible source/expected data with reasons, live server checks/approval and linked audit evidence. User response: "Yllä oleva rajaus ok". **Feature scope accepted; implementation review pending.** This does not infer approval of the previously unanswered independent-oracle contract or any new business policy.

AI-generated implementation: forestqa/developer.py stores synthetic scenarios and literal expectations; app.py exposes a read-only catalogue and POST actions through the existing evaluation/SQLite path. Each request gets an isolated snapshot; no global dataset or mode is changed. New developer events identify the scenario and developer-scenarios-v1. Browser code shows the input/expectation/decision/event workflow, clears stale state on selection/error, and locks controls during a request. Native details/summary and a labeled select support keyboard access. Existing main functionality and local forest styling are retained; no dependency was added.

RED evidence: before implementation, Python discovery ran 44 tests and reported 1 failure / 13 errors (including subtests and the missing developer module); the original regressions passed. The focused seeded developer browser test failed waiting for the absent developer-toggle. A later metadata RED check failed for all six scenarios because their event fixture_version still referred to the main dataset.

GREEN evidence: after implementation, all 46 Python tests passed in 11.796 s and all 15 Playwright tests passed in 9.5 s. After the final scenario-version metadata refinement, all 46 Python tests passed again in 11.513 s (26 unit / 20 HTTP integration). The browser run preceded that metadata-only refinement; UI behavior did not change. No tests were removed, disabled or relaxed, and no existing fixtures were edited.

REFACTOR: extended the existing evaluate_and_log path with an optional scenario snapshot, preserving original response shapes. Scenario expectations remain separate from actual calculation. No alternative approval gate or persistence subsystem was introduced.

Visual checks: 1440 px desktop and 390 px mobile developer walkthroughs inspected. Automated layout checks reported no page-wide horizontal overflow and no JavaScript page errors. Wide data tables scroll within their containers. Screenshots are under test-results/developer-*.png; the long mobile element capture includes the sticky header overlay, so a separate viewport inspection is used for the actual mobile layout. The demo remains in --fixed mode after test execution.

Compatibility and limits: all existing Python/API/browser regressions passed, including BUG-001 detection and corrected behavior. Developer expectations are illustrative; identical wrong outputs in both systems are still the separately documented oracle gap. No privileged mode/authentication, generic upload, geometry policy or rounding rule was added. Existing untracked data files and uusi 135.txt were preserved. No commit/push or business requirement approval. Human reviewer, decision, rationale and date: pending.

## Independent oracle and shared-fault demonstration - 2026-12-07

Human decision: the assistant presented F-001=1000, F-002=960, F-003=0 for their existing input tuples, independent checking of both ERP values, and rejection for missing/inapplicable expectations. The user replied **"toteuta suunnitellusti"**. This records acceptance of that bounded contract and implementation scope. Implementation review remains **pending**; other business policies and illustrative requirement mappings remain unapproved. The previously accepted Decimal demonstration is preserved with its literal 0.6 expectation.

AI-generated changes: independent input-bound reference verifier, enforced HTTP approval gate, detailed /api/verification endpoint, seven-scenario developer catalogue with both-wrong fault injection, separate agreement/correctness indicators and expected-versus-actual table. All expectations are literals from documented arithmetic, not production output. The reference version is req01-examples-v1 and developer catalogue version developer-scenarios-v2. References do not import calculation helpers. No fixture files or dependencies changed.

RED: full Python discovery before implementation ran 52 tests (including the missing-oracle-module placeholder) in 14.242 s: 12 failures / 5 errors, including subcases. Missing/stale reference approval still returned 200, the new endpoints/module were absent, and the planned new catalogue/version were not present. The focused both-wrong Playwright test failed because the scenario option did not exist. Tests and intended contract changes preceded implementation.

GREEN: `python -B -m unittest discover -s tests -v` passed all 60 tests in 14.286 s, including 25 real HTTP integration tests. `npm.cmd test` passed all 17 Playwright tests in 9.8 s. The shared-calculator injection test proves that equal wrong values cannot pass server approval; coverage tests include both adapter directions, missing/stale references, invalid catalogue data and unexecuted checks. Original regression tests remain enabled. The only old expectation edits add the authorized scenario and increment its catalogue version; no business fixture was adjusted to fit production output.

REFACTOR: reused the existing snapshot/evaluation/event/commit path, retaining comparison-only APIs and pure Python entry points. The existing comparison predicate remains compatible; full HTTP approval explicitly requires independent PASS. Typed parsing and result/finding formatting are local to the verifier. UI preflight and approval both use server computation; the browser cannot provide reference data.

Visual checks on the restarted --fixed demo: 1440 px desktop and 390 px mobile show ERP PASS alongside oracle FAIL and REJECTED/HTTP 409 for both-wrong. No page-wide overflow or JavaScript page errors. Screenshots: test-results/oracle-desktop.png and oracle-mobile.png. The main fixed view reports independent PASS. Hosted CI and branch protections remain unverified.

Limits: finite reference coverage only; this does not implement a general business formula oracle, geometry validation, new bounds/rounding policies or authentication. Legacy GET /api/audit still reports ERP agreement only, as documented; neither that result nor the old can_approve predicate alone is the new HTTP approval decision. Existing untracked files were preserved. No commit or push. Human implementation reviewer, decision, rationale and date: pending.
