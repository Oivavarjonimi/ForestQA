# ForestQA – Agent instructions

## Project purpose
ForestQA is an independent AI-assisted QA demonstration for a synthetic forestry ERP migration.

## Mandatory development rules
- Preserve the existing working functionality.
- Follow test-driven development: RED, GREEN, REFACTOR.
- Derive expected results from approved business requirements.
- Never derive expected test values from production implementation.
- Never modify fixtures merely to make failing tests pass.
- Do not disable failing tests.
- Preserve deliberately seeded defects and their regression tests.
- Validate data before converting records into dictionaries.
- Use Decimal for business calculations.
- Validate approval on the server, not only in the browser.
- Use persistent SQLite storage for audit events.
- Use synthetic data only.
- Keep dependencies minimal and documented.
- Maintain requirement-to-test traceability.
- Record AI-generated suggestions and human review status.

## Quality gates
Run Python unit tests, API integration tests and Playwright tests.
Check backward compatibility and report actual test results.

## Documentation
Maintain README.md, docs/QA-model.md and docs/AI-review.md.

Use English identifiers and clear comments. The UI may remain Finnish.

Do not commit, push or approve business requirements without human authorization.