# ForestQA Cloud Edition

[Suomenkielinen käyttöönotto ja purku](cloud/README.md) · [AWS SAM](cloud/template.yaml) · [Cloud tests](cloud/test_cloud.py)

Run the existing Finnish UI on localhost with IAM-authenticated Lambda invocation and a DynamoDB audit trail. Use synthetic data only. The original SQLite demo below remains available without AWS.

# ForestQA – AI-assisted forest ERP quality assurance lab

Independent QA demonstration for a synthetic forestry ERP migration. This is not a Tornator system, customer dataset or official forestry calculation model.

## Run locally

Python 3.10+ is required. The Python application has no third-party dependencies; see `requirements.txt`. Node.js 20+ and Chromium are needed for the locked Playwright test dependency.

```powershell
python app.py
```

Open http://127.0.0.1:8000. The deliberately seeded defect produces two discrepancies and blocks approval. To run the corrected calculation:

```powershell
python app.py --fixed
```

Each audit request writes an event to `data/forestqa.db`. The table and directory are created at startup. The database survives restarts and is excluded from Git. Choose another database with:

```powershell
python app.py --fixed --port 8001 --audit-db data/fixed-demo.db
```

The **Audit history** panel displays the latest 100 committed events, newest first, with requirement references, findings, UTC timestamps and status. Older events remain stored. Refreshing the history reads existing events; reloading the page runs a new comparison and creates an event.

Approval is checked again on the server. Discrepancies, invalid identifiers, independently incorrect results, or missing/inapplicable reference values produce REJECTED. A successful response is sent only after the audit transaction commits. APPROVED describes a synthetic demo decision, not an external ERP transaction.

## API compatibility and additions

| Route | Behavior |
|---|---|
| GET /api/legacy | Original legacy records and integer values preserved |
| GET /api/v2 | Original seeded/fixed behavior preserved |
| GET /api/audit | Original comparison-array response; additionally persists an event |
| GET /api/verification | Detailed comparison plus independent verification, approval_allowed and a committed event; used by the UI |
| GET /api/audit-history | Latest 100 committed events; decoded requirement_ids and findings arrays |
| POST /api/approve | Recomputes from server-owned data: 200 approved, 409 rejected, 503 if storage fails |

The original `app.records(version, fixed=False)` and `app.audit(fixed=False)` functions remain available. Direct Python calls do not write audit events. These compatibility functions and GET /api/audit describe ERP agreement only; use /api/verification for correctness and POST /api/approve for a fresh server decision.

## Project structure

`app.py` handles HTTP and startup; `index.html` contains the Finnish UI.

The forest theme is inspired by [Tornator](https://www.tornator.fi/) and retains ForestQA branding. `static/styles.css` defines the palette, typography and responsive layout; `static/app.js` contains UI behavior; `static/forest-hero.png` is original AI-generated forest artwork. All assets and fonts load locally, with no external runtime dependencies. Asset provenance and the generation prompt are in [AI review](docs/AI-review.md).

- `forestqa/validation.py`: identifiers, row shape and finite numeric values, checked before dictionary indexing.
- `forestqa/business_rules.py`: Decimal calculation and preserved BUG-001.
- `forestqa/comparison.py`: safe identifier matching and comparison.
- `forestqa/approval.py`: nonempty, discrepancy-free comparison predicate; HTTP approval additionally requires the oracle.
- `forestqa/oracle.py`: independent literal references tied to source inputs, with coverage and result checks.
- `forestqa/developer.py`: isolated synthetic demonstration scenarios.
- `forestqa/audit_log.py`: supplied SQLite schema, transactions and event metadata.
- `forestqa/geometry.py`: reserved for reviewed geometry rules; no geometry validation is implemented.
- `tests/fixtures/`: synthetic input and independent business examples.
- `docs/`: traceability, implementation plan, gap analysis and review records.

## Tests

Stop manually started servers on ports 8000 and 8001 first. Playwright starts both application modes and uses separate databases under `test-results/`, leaving `data/forestqa.db` untouched.

```powershell
python -B -m unittest discover -s tests -v
npm ci
npx playwright install chromium
npm test
npx playwright show-report
```

If PowerShell prevents execution of npm.ps1, use `npm.cmd` and `npx.cmd` equivalents.

Latest local gates on 2026-12-07: **60 Python tests passed** (35 unit / 25 HTTP integration, 14.286 s), and **17 Playwright tests passed** (9.8 s). Desktop and mobile oracle views were visually inspected; no JavaScript page errors or page-wide horizontal overflow were observed. Older results below and in [QA review](docs/QA-review-v0.2.md) are historical.

A green seeded-defect regression means the known defect was detected; it does not mean the migration is acceptable. No existing regression was removed or disabled.

## Limits and review

The audit database is persistent; source stands remain a small synthetic in-memory dataset. There is no authentication or production ERP approval transaction. The actor is explicitly `anonymous-demo`. Fractional Decimal outputs use strings to avoid binary float conversion; existing integer payloads are unchanged. The runtime oracle covers the documented baseline examples and the accepted Decimal demonstration. General numeric bounds, business rounding and geometry rules remain open; unsupported inputs cannot be approved without applicable reference values.

The supplied REQ-05/09/10/11 history examples are not represented as approved requirements. Review [QA model](docs/QA-model.md), [gaps](docs/QA-gap-analysis.md) and [AI review](docs/AI-review.md). The user accepted the bounded oracle contract on 2026-12-07; implementation review and other business policies remain pending. No commit or push was performed.

## API regression follow-up - 2026-12-07

Added four HTTP regressions for empty datasets, missing identifiers (null, empty and whitespace-only), and server data changing after a passing review. They verify HTTP 409, a committed REJECTED event, and preservation of the earlier review. The calculation case uses independent REQ-01 arithmetic: (12 - 2) * 100 = 1000 versus the preserved BUG-001 value 1200, a difference of 200.

Actual local results: `python -B -m unittest discover -s tests -v` passed **30 tests** (19 unit, 11 HTTP integration) in 6.538 s; `npm.cmd test` passed **7 Playwright tests** in 13.4 s. Suites ran sequentially. Original regressions remain enabled and pass; application behavior, fixtures and dependencies are unchanged. Hosted CI remains unverified. These tests do not resolve the independent runtime oracle, numeric policy, non-finite audit or geometry gaps. See the dated follow-ups in [QA model](docs/QA-model.md) and [AI review](docs/AI-review.md).

## Audit reliability follow-up - 2026-12-07

Non-finite source numbers (float/Decimal NaN and positive/negative infinity, plus existing string forms) now produce persistent validation failures. POST /api/approve returns 409 with a committed REJECTED event; GET /api/audit returns 422 with a committed FAILED event. If storage fails, either route returns 503 without claiming a saved event. Finite Decimal source values can also be audited without converting them to binary floats.

Ordinary JSON dataset hashes remain unchanged. Inputs needing extended numeric representation use a versioned, type-tagged hash encoding documented in [QA model](docs/QA-model.md). This encoding is audit evidence only; it does not make invalid numbers valid business inputs. No database migration or dependency installation is needed.

Audit-repair verification, before oracle integration: **38 Python tests passed** (23 unit / 15 HTTP integration, 11.157 s), and **7 Playwright tests passed** (6.1 s). The demo server was restarted in --fixed mode after browser testing. Independent runtime correctness, numeric bounds/rounding and geometry policies remain separate open work; no human requirement approval is inferred.

## Developer mode - 2026-12-07

Open **Kehittäjätila** in the top navigation (or expand the panel below the main comparison). Select a scenario, read its input and independent documented expectation, then choose **Aja tarkistus** or **Kokeile palvelinhyväksyntää**. The second button deliberately remains usable for invalid scenarios so the server rejection can be demonstrated. Results show the comparison, HTTP status, findings and committed audit event; **Näytä tapahtuma audit-lokissa** links to that exact event. Switching scenarios clears previous results.

Available scenarios: BUG-001, corrected calculation, missing identifier, duplicate identifier, actual float NaN, Decimal (0.3 - 0.1) * 3 = 0.6, and **Molemmat väärässä** (both systems share the same wrong calculation). Scenarios run independently of the main page and the server's --fixed option. They use fresh server-owned synthetic snapshots; browser-supplied datasets/results are not accepted. The catalogue itself is read-only. Running a check or requesting approval writes to the existing SQLite audit database with Developer comparison/Developer approval, a scenario finding and fixture_version=developer-scenarios-v2.

| Added route | Behavior |
|---|---|
| GET /api/developer/scenarios | JSON-safe input descriptions and literal expectations; no event created |
| POST /api/developer/{id}/audit | 200 comparison or 422 validation failure; response includes the committed event |
| POST /api/developer/{id}/approve | Recompute and return 200 APPROVED or 409 REJECTED with the committed event |

Unknown actions/scenarios return 404; nonempty request bodies return 400; unavailable storage returns 503 without claiming a committed event. The comparison-array route remains unchanged. Detailed responses now include independent verification. HTTP approval requires both ERP agreement and a PASS from the independent oracle; the browser cannot supply reference values. Developer mode is a demo interface, not an authentication/privilege mode.

Initial developer-mode delivery gates, before oracle integration: **46 Python tests passed** (26 unit / 20 HTTP integration; final run 11.513 s), **15 Playwright tests passed** (9.5 s). Desktop and mobile walkthroughs were inspected; no page-wide overflow or JavaScript page errors were detected. No new dependencies. Human review of the implementation remains pending; feature scope was accepted by the user.

## Independent correctness gate - 2026-12-07

Try **Kehittäjätila → Molemmat väärässä**. Both ERP adapters return 1200/960/400, so their comparison is PASS. The separate reference check expects 1000/960/0 and returns FAIL; **Kokeile palvelinhyväksyntää** returns REJECTED/HTTP 409 and records the reason in SQLite. The main page also displays the independent-check status and enables approval only when both checks pass.

Oracle version `req01-examples-v1` binds each expected value to its exact identifier and Decimal-equivalent area/protected/density inputs. A descriptive name change is immaterial. Unknown IDs, changed calculation inputs, missing/invalid references and unexecuted checks block approval. The existing F-DEC example (0.3, 0.1, 3 → 0.6) remains supported. No expected value is obtained from either ERP calculation, and no tolerance/interpolation or rounding rule is introduced.

GET /api/verification and developer action responses contain `verification` (version, status, rows, findings), `comparison`, `approval_allowed` and a committed `event`. POST /api/approve keeps its existing fields and adds `verification`. A computed correctness failure returns 200 with overall FAILED on a check, and 409/REJECTED on approval; invalid source input returns 422 on checks. Storage failure remains 503. Audit findings carry the reference version and REQ-01 mapping. See [QA model](docs/QA-model.md) for the accepted contract and traceability.
