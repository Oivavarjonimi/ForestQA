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

