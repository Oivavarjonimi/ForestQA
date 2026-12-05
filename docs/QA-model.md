# QA model – working draft

## Requirement sources and traceability

REQ-01 and REQ-02 are the existing project baseline. No separate human approval record was supplied; this change does not approve or redefine them. New technical behavior follows the user's schema, history example and directory-layout instructions.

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
