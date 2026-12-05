# Implementation plan – audit integration

## Requested scope

Integrate the supplied audit_events table into persistent SQLite storage, add the illustrated Audit history presentation, and adopt the supplied module/test/document structure while retaining the existing synthetic demo and seeded defect.

## Execution

1. **RED – completed.** Added storage/API tests before implementation. Missing modules and create_server failed as expected; original four unit tests passed. Added three history/approval browser regressions: all three failed while the original three Playwright tests passed.
2. **GREEN – completed.** Implemented the audit schema and transactional writes, server-generated event metadata, history API/UI and server approval checks. Organized validation, Decimal rules, comparison and approval into the requested modules.
3. **REFACTOR – completed.** Kept app.records and app.audit compatibility wrappers; centralized event creation and commit handling; isolated test databases; retained original regressions and expected values.
4. **Quality gates – completed locally.** 24 Python tests including 5 real HTTP integration tests passed; all 6 Playwright tests passed. Inspected desktop (1200 px) and mobile (390 px) screenshots.
5. **Documentation – completed.** Updated README, QA model and AI review; added gap analysis and v0.2 review.
6. **Human review – pending.** Confirm new technical conventions, requirement-ID mapping and business policies. No requirements are approved by this implementation.

## Deferred decisions

Geometry, a business rounding policy and a runtime independent oracle need reviewed requirements and independent expected results. The requested file locations exist without fabricated geometry checks. No external Python dependencies are introduced.

## Runtime and test data

Default database: data/forestqa.db, initialized on startup and ignored by Git. The tests create temporary or test-results databases. No fixture edits are used to make failures pass. Existing test and CI entry points remain valid.
