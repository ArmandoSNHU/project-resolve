# Authenticated customer onboarding

Scope follows approved2B boundary: pre-provisioned organizations, assigned OIDC customer administrators only. No public registration, email, invitations, membership promotion or external checks. Existing app/identity records and secrets remain intact. Full-auto authorization substitutes for repeated design confirmations.

Approach: extend existing tenant-scoped organization configuration with one server-backed onboarding record per tenant. Reuse organization version for concurrency and invalidate acceptance on any later settings change. Alternative client-only checklist cannot prove acceptance; separate workflow engine adds unnecessary state.

Contract:
- GET /api/v1/onboarding: administrator-only current organization, confirmation version and latest measured acceptance result. Accepted only when saved acceptance version matches current organization version and result passed.
- PUT /api/v1/onboarding/profile: strict existing OrganizationUpdate body. In one tenant transaction lock/update matching organization version, increment version, record confirmation at new version, invalidate previous acceptance and audit.
- POST /api/v1/onboarding/accept: strict body {version:positive integer}. Verify current OIDC principal/membership, actual DB/Redis/identity readiness, current configured profile and confirmation version. Transaction locks organization, checks expected version, saves named check booleans/timestamp and acceptance only if all checks passed. DB failure returns503; no invented saved failure. Stale/missing confirmation409.
- GET /api/v1/onboarding/handoff: current accepted result only, otherwise409. Return synthetic organization settings, accepted version/time and actual check results, explicitly no exercise credit or secrets.

Migration004 creates onboarding_state with tenant FK, confirmation/acceptance versions, JSONB checks, measured timestamp and accepted flag. Forced RLS identical tenant scope; non-owning runtime role select/insert/update only. Every mutation writes actor audit in same transaction. Concurrent configuration change invalidates status/handoff by version comparison. GET cannot claim current health beyond measured timestamp.

UI: Onboarding section for assigned administrator, profile confirmation followed by Run acceptance checks and server-generated handoff. Existing OrganizationPanel reused; demo displays explanation only, never fake accepted state. Member/support/instructor controls absent; API enforces independently. Async results clear across tenant/mode switches. Preserve styling/accessibility patterns and show errors without claiming success.

Acceptance: fail first for endpoints, denied roles/bootstrap, cross-tenant reads, stale version/changed settings, failed dependency checks, transaction/audit and persistence. Frontend tests for no fake demo acceptance, invalidated acceptance and successful progression. Back up before migration; rebuild/restart API/web before real Northstar/Cedar admin runs. Capture real wizard, store exact output and push verified layers. New organization provisioning and SAML remain later separate work.
