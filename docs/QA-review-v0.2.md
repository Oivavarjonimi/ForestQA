# QA review v0.2

Date: 2026-12-05  
Reviewer: Codex automated implementation review  
Human review: **pending**

## Delivered behavior

The application initializes data/forestqa.db with the supplied audit_events schema and explicit NOT NULL event IDs. Audit comparisons and approval attempts persist metadata and findings. The history API and responsive UI display committed events. Approval is evaluated on the server and cannot report success when the audit insert fails.

The requested forestqa package and test/fixture/document layout is present. Geometry files are reserved for requirements; they do not implement or claim geometry validation. Calculation rules now use Decimal and identifier validation precedes dictionary indexing.

## Actual verification

| Gate | Actual result |
|---|---|
| Baseline Python suite | 4 passed |
| RED: new storage/API/module tests | Expected import failures before implementation; original 4 tests stayed green |
| RED: Playwright | 3 new tests failed; original 3 passed |
| Final Python: python -B -m unittest discover -s tests -v | 24 passed (19 unit tests, 5 HTTP integration tests) |
| Final Playwright: npm test | 6 passed (API and browser regressions) |
| Visual inspection | Desktop 1200 px and mobile 390 px screenshots inspected; history readable, comparison table horizontally scrollable on mobile |
| CI | Not run in this session |

The first sandboxed final npm invocation was blocked by the local PowerShell script policy; the permitted execution completed all six tests successfully.

Playwright report: ../playwright-report/index.html. Local screenshots: ../test-results/audit-history-desktop.png and ../test-results/audit-history-mobile.png. Generated reports and test databases are excluded from Git and may be replaced by subsequent runs.

## Backward compatibility

Original tests/test_rules.py and tests/migration.spec.cjs were preserved. F-001/F-003 seeded deltas remain 200/400, corrected values remain 1000/0, and F-002 remains 960. Original GET payload shapes and app.records/app.audit imports remain available. Existing launch flags still work. New behavior is the persistence side effect of HTTP audit requests and server-backed approval.

The source-data SQLite calculation was replaced with Decimal calculations on the same synthetic rows. The persistent SQLite database is dedicated to audit events.

## Remaining review items

See QA-gap-analysis.md for explicit limits. Business rounding, geometry and runtime-oracle requirements remain unresolved. Human review of AI-generated implementation, fixtures and tests is pending. No commit, push or business requirement approval was performed.

## Forest UI follow-up – 2026-12-05

The Tornator-inspired forest theme is implemented with local CSS, JavaScript and original generated artwork. ForestQA retains its own branding.

Latest verification supersedes the earlier totals above: **26 Python tests passed (19 unit, 7 HTTP integration)** and **7 Playwright tests passed**. The added RED tests failed for missing assets and hero before implementation. Existing calculation, seeded-defect, approval and audit-history regressions still pass.

Inspected full-page previews at 1440 px desktop and 390 px mobile: test-results/forest-ui-desktop.png and test-results/forest-ui-mobile.png. No browser errors or page-wide horizontal overflow were observed. The comparison table can scroll horizontally inside its container.

Human review remains pending. No new business requirements were approved.
