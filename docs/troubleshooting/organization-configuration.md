# Organization configuration: build investigation

## Intended gap and test-first reproduction

On 2026-12-01 the next Phase 1 gap was persistent organization configuration. New tests first returned `13 failed, 15 passed, 1 warning in 1.86s` because routes/schema were absent. UI tests returned `3 failed | 8 passed (11)` because no Organization section existed. These were implementation gates, not customer incidents.

## Accessible navigation name

After implementation, three UI tests still could not find the Organization button by its accessible name. The test role inventory showed the decorative navigation glyph included in the name (`◇Organization`). Root cause was the unhidden icon span. Marking the decorative span `aria-hidden="true"` made the control discoverable as Organization. UI tests then returned `Tests 11 passed (11)`. No network or authentication repair was needed.

## Stale success across connection modes

Independent read-only review identified that a saved-configuration banner survived demo/live mode changes. Added regression coverage reproduced `2 failed | 10 passed (12)`: demo save then live connection, and live save then disconnect. The notice belonged to the previous connection context. Clear it on connect/disconnect; retain form drafts on rejected writes and require an explicit refresh for version conflicts. Final results are in [verification](../VERIFICATION.md).

## Data integrity

### Mobile overflow and stale browser assets

At 390 px, adding the fifth navigation entry caused document width 413 px. A live browser assertion failed (`Mobile viewport overflow: 413 > 390`). The mobile navigation inherited full-width items inside a non-wrapping flex row. Allow wrapping with automatic item widths and flexible sizing. After rebuilding, hash navigation initially retained the prior stylesheet; computed style still showed nowrap and the old CSS asset. Explicit page reload loaded the rebuilt asset and verified no horizontal overflow. Capture from scroll position zero to avoid full-page capture artifacts from fixed elements.

### Transient proxy response during restart verification

The first live acceptance run passed nine checks, then its temporary verification harness attempted JSON decoding on a transient non-JSON HTTP error while the API restarted. The resulting JSONDecodeError stopped the run before restoration completed. This was a probe error, not evidence that persisted configuration was lost. After readiness recovered, the operator check confirmed the exact smoke version/values, then restored the original seeded settings with the version guard; no newer edit was overwritten.

The rerun wrote an ignored recovery checkpoint before mutation, treated non-JSON HTTP errors as retryable only during a bounded readiness wait, and recorded each check incrementally. It returned `11 organization live checks passed`, including post-restart persistence and original-setting restoration. Two synthetic configuration smoke tickets (one from each attempt) and audit history remain; versions advanced. No destructive reset was used. This verification harness was an executed local script, not a committed reusable smoke command; the core smoke helper remains separate.

Migration 002 and optimistic version checks preserve tenant separation. The backend suite checks exact audit-count increase for a save, no audit for stale writes, and real transaction rollback when the audit operation raises a synthetic database error. Live migration-rerun/restart evidence is separate from these in-process tests; consult the verification record. No user exercise credit or resolution duration is inferred from build work.
