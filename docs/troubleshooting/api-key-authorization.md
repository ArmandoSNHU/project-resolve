# Scoped API-key acceptance — 2026-12-02

New key tests initially returned404 and teardown reported the absent integration_keys table: `12 failed, 102 passed, 1 warning, 12 errors in 10.94s`. This was the expected missing capability, confined to the ephemeral test database. Added migration009, hash-only storage, tenant RLS, column-limited revocation, OIDC administrator management and route/scope-bound authentication.

First implementation run: `1 failed, 113 passed, 1 warning in 12.52s`. The docs-as-contract test identified missing API route entries; updating API.md and rebuilding the test image resolved it. Added active-limit, cross-tenant revocation, tampered-secret and database privilege tests. Final `116 passed, 1 warning in 15.41s`; scripts `Ran 166 tests in 1.948s` / `OK`.

Live backup restored into a fresh disposable database with matching counts. Migration/recreation preserved organizations3/tickets12/audits50/memberships7. API and web were restarted; trusted OIDC login200 and readiness passed. Browser fetch kept the generated credential in memory and returned only statuses/IDs: issue201, four concurrent create201 with one ticket, read200, organization403, cross-tenant403, metadata excluded secrets/hashes, revoke204 then authentication401. The fixture key remains revoked; one synthetic ticket/event/idempotency record and three audits were intentionally retained. No raw credential was logged or saved by the probe.

A follow-up aggregate SQL command initially failed at PowerShell quoting before executing Python. Reissued through a literal here-string; no database mutation involved. No authentication fallback, secret rotation or data replacement occurred. UI management and Kubernetes schema parity remain subsequent work; no exercise completion is claimed.


## UI empty-response regression

The shared browser client assumed every successful response contained JSON. DELETE returns204 with no body, so a successful revoke would be shown as an error. A failing client test reproduced Empty body; handling204 before JSON parsing fixed it. Frontend final34passed. Actual UI revoke refreshed two revoked fixture records without alerts. Credential state is excluded from metadata and cleared on workspace changes, including late responses.
