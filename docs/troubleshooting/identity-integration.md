# Identity application integration investigation - 2026-12-02

Environment: Windows/PowerShell, local Docker, project-resolve, retained PostgreSQL volume and private Keycloak 26.8.2. Goal: add gateway, fixtures and application identity enforcement without replacing retained secrets/data. Production stays bootstrap pending trusted browser acceptance.

## Test-first implementation and review

Initial JWT collection failed because the identity module was absent; implementation reached 43 backend passes. Initial authorization suite had 1 failed, 43 passed, 9 errors, then 53 passed. Review identified an OIDC claim named bootstrap_tenant crossing the trusted-mode branch: a regression expected 403 but got 200. Branching on configured auth_mode fixed it; public auth-config and bypass regressions produced 2 failed/55 passed before correction. Leading control characters in a support reason were lost by trimming; raw validation regression produced 1 failed/57 passed before the fix. Final backend is 58 passed with one existing deprecation warning.

Frontend initial missing module/constructor/App props failures preceded implementation. Review found logout did not clear the pinned adapter's local token and late membership discovery could restore a workspace after sign-out. Corrected test mocks first; meaningful red run was 2 failed/16 passed: clearToken was not called, and one expected request became five. Logout now creates the redirect before clearing local credentials; epoch checks reject stale discovery/refresh results. An attempted idTokenHint logout option failed TypeScript because that option is absent in the pinned adapter type; removed it in favor of createLogoutUrl before clearToken. Final frontend build and all 18 tests passed. No real browser logout is inferred from mocks.

## Fixture marker failure and recovery

First users run created northstar-admin, then rejected it because Keycloak silently omitted unmanaged resolve.fixture. Inspection found one enabled matching user without the marker. Default unmanaged attributes remained DISABLED. Official user-profile documentation confirmed managed configuration was required. Added an admin-only managed attribute while preserving existing profile policy. A narrow recovery adopted only the known just-created user after checking its exact username, enabled state, missing marker and creation age under an hour; no password reset. Six users/five assignments then provisioned and repeated successfully, passwords_rotated false. Regression covers managed profile policy and refusal to adopt other conflicting users. Both identity backup/restore drills retained dumps and matched selected counts.

## Credential-bearing test output

A red dataclasses.replace traceback printed Settings and replacement values containing configured database/bootstrap secrets. Do not reproduce those values. Existing credentials remain unchanged under the preservation instruction; transcript exposure is not undone. Settings repr is disabled. The backend runner now captures bytes, decodes UTF-8 with replacement, redacts configured values and emits a sanitized summary. An initial Windows cp1252 decoder failure was corrected with explicit UTF-8. Source edits reading Unicode TS also required Python -X utf8.

Durable test isolation now gives postgres-test, migrate-test and test explicit disposable test-only credentials rather than inherited live values; the isolation regression failed then passed. Final 58-test backend run used those isolated credentials. This prevents that live-value inheritance path, not every possible secret leak. No raw output is published.

## Trust and live validation

Mando approved the retained public CA in CurrentUser Root. certutil attempts waited on Windows Security Warning and were stopped by exact PID; Import-Certificate is still pending the same OS dialog. No machine-wide import or certificate replacement occurred. CA-verified HTTP-client probes pass, but normal browser trust and OIDC login/cutover remain unverified. This is an OS interaction dependency, not a new approval requirement.

Migration 003 was applied after retained backup and disposable restore-count verification. Final API and web were rebuilt/restarted before live TLS/gateway checks. TLS, eight denied gateway paths, login form/CSP and private realm/client checks passed. Full exact suite evidence is in ../VERIFICATION.md. No learner exercise completion claimed.
