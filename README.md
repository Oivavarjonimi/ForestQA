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

Approval is checked again on the server. Discrepancies or invalid identifiers produce REJECTED. A successful response is sent only after the audit transaction commits. APPROVED describes a synthetic demo decision, not an external ERP transaction.

## API compatibility and additions

| Route | Behavior |
|---|---|
| GET /api/legacy | Original legacy records and integer values preserved |
| GET /api/v2 | Original seeded/fixed behavior preserved |
| GET /api/audit | Original comparison-array response; additionally persists an event |
| GET /api/audit-history | Latest 100 committed events; decoded requirement_ids and findings arrays |
| POST /api/approve | Recomputes from server-owned data: 200 approved, 409 rejected, 503 if storage fails |

The original `app.records(version, fixed=False)` and `app.audit(fixed=False)` functions remain available. Direct Python calls do not write audit events.

## Project structure

`app.py` handles HTTP and startup; `index.html` contains the Finnish UI.

The forest theme is inspired by [Tornator](https://www.tornator.fi/) and retains ForestQA branding. `static/styles.css` defines the palette, typography and responsive layout; `static/app.js` contains UI behavior; `static/forest-hero.png` is original AI-generated forest artwork. All assets and fonts load locally, with no external runtime dependencies. Asset provenance and the generation prompt are in [AI review](docs/AI-review.md).

- `forestqa/validation.py`: identifiers, row shape and finite numeric values, checked before dictionary indexing.
- `forestqa/business_rules.py`: Decimal calculation and preserved BUG-001.
- `forestqa/comparison.py`: safe identifier matching and comparison.
- `forestqa/approval.py`: nonempty, discrepancy-free approval gate.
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

Verified locally on 2026-12-05: **26 Python tests passed**, including **7 HTTP integration tests**, and **7 Playwright tests passed**. Desktop and mobile forest-theme views were visually inspected; no browser errors or page-wide horizontal overflow were observed. See [QA review](docs/QA-review-v0.2.md).

A green seeded-defect regression means the known defect was detected; it does not mean the migration is acceptable. No existing regression was removed or disabled.

## Limits and review

The audit database is persistent; source stands remain a small synthetic in-memory dataset. There is no authentication or production ERP approval transaction. The actor is explicitly `anonymous-demo`. Fractional Decimal outputs use strings to avoid binary float conversion; existing integer payloads are unchanged. A business rounding policy, geometry rules and a runtime independent business oracle remain open.

The supplied REQ-05/09/10/11 history examples are not represented as approved requirements. Review [QA model](docs/QA-model.md), [gaps](docs/QA-gap-analysis.md) and [AI review](docs/AI-review.md). Human review and business requirement approval remain pending. No commit, push or approval is performed by this change.
