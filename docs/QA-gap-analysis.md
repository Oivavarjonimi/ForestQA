# QA gap analysis

Status: implementation authorized; human review and business requirement approval pending.

| Area | Implemented evidence | Remaining gap |
|---|---|---|
| Persistent audit log | Supplied columns, NOT NULL event IDs, committed writes, restart-safe storage, duplicate protection | Retention policy, schema migrations and production access controls are unspecified |
| Audit UI | Committed history, UTC dates/times, statuses, refresh and mobile layout | Pagination beyond the latest 100 events is not implemented |
| Server approval | Fresh comparison, invalid-data rejection, fail-closed storage behavior | No authentication, signed approval or external ERP transaction |
| Identifier validation | Empty, missing and duplicate identifiers rejected before dictionaries | Whitespace normalization and identifier syntax need business decisions |
| Numeric validation | Row shape and finite Decimal-compatible values checked | Negative areas/density and protected area bounds need explicit reviewed rules |
| Decimal calculations | No binary-float business arithmetic; known examples preserved | Precision, quantization, rounding mode, tolerance and maximum magnitudes are not specified |
| Independent oracle | Independent expected values exist in tests | No runtime “Business oracle verification” event or oracle gate is claimed |
| Geometry | Requested module, test-file location and empty GeoJSON fixture exist | CRS, supported types, topology, intersections, area units and tolerances are unspecified; no geometry tests run |
| Requirement IDs | Existing REQ-01/02 retained; new task sources traced | REQ-05/09/10/11 definitions and mapping require human review |
| AI review | Suggestions, provenance and actual local results recorded | Human acceptance/rejection and CI evidence remain pending |

The geometry files are explicit reservations, not implemented checks or skipped tests. The empty GeoJSON collection is a placeholder for reviewed synthetic geometry cases.

Legacy/new agreement alone cannot establish business correctness. The UI therefore calls the runtime event “Audit comparison” and reports “All comparison values match,” rather than claiming that an independent business oracle passed.
