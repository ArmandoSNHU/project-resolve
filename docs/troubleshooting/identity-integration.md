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


## Guarded transition review and recovery checks

The pending Windows Security Warning and absent CurrentUser root were reconfirmed. The real transition trust check refused before backup or service changes; API/web container IDs and .env/certificate/identity-file hashes matched before/after. No new trust workaround was applied.

New transition tests initially failed collection because auth_mode did not exist, then passed seven cases. Independent review found bootstrap proxy still required Keycloak DNS and legacy lifecycle recreation could silently restore retained bootstrap mode. Regressions produced one failure/one import error in nine tests. Recovery now mounts TLS-only NGINX; a persisted nonsecret mode intent blocks legacy up/start/restart commands after OIDC selection. The complete script suite then passed 53 cases. Mode intent is written before recreation so partial failures cannot silently downgrade.

Real disposable mode save/read and downgrade-guard checks passed. After scoped stop dry-run, Keycloak was stopped; the recovery proxy passed nginx -t, then Keycloak restarted in a finally block. This validates removal of the proxy's identity dependency, not a complete live bootstrap transition. Post-restart realm, gateway and TLS checks are recorded in VERIFICATION.md. No new visible UI was deployed, so existing reviewed screenshots remain the visual evidence.


## Real browser acceptance failures and fixes

After approved CurrentUser CA import, guarded cutover passed. Keycloak login required VERIFY_PROFILE; synthetic .invalid profile fields completed that step. API then returned 401. Count/claim-only inspection showed issuer/client/type/lifetime correct but aud contained account only. Mapper referenced nonexistent resolve-api as an included client. Official Keycloak mapper documentation confirms custom audience for arbitrary API identifiers. Changed to included.custom.audience and added explicit narrow backup-backed repair. Two red test errors preceded implementation. First repair refused Keycloak's extra userinfo.token.claim=false default; inspected only mapper configuration, added that real fixture to regression (one error), then preserved the harmless default and repaired successfully. Restarted Keycloak and real API sign-in passed.

An acceptance probe used Node Playwright APIRequestContext, which did not use Windows CA trust; its TLS failure trace exposed an access token. Browser console inspection exposed the earlier GET logout ID hint after a startup 503. Both exposures are recorded in SECURITY.md; no values are committed. Moved probes to browser fetch and changed application logout to hidden fixed-origin POST after local credential clearing. Red 1 failed/18 passed, green 19 passed. Rebuilt/restarted web; live logout observed POST/no query, root return and fresh credential prompt. Do not print raw Playwright request failures or auth console logs.

Harness errors: browser fetch Response.status is a property (a mistaken status() call caused TypeError); Cedar had zero tickets (an assumed first row caused an undefined-id error); a stale captured token caused rows to be an error object. Corrected probes use aggregate statuses and a fixed nonexistent UUID for role denial, with refreshed tokens. A browser retry during Keycloak restart hit503 and then reused SSO; resumed only after private readiness passed. These unsuccessful probes are not counted as passed acceptance.

Final live role/tenant/revocation/audit/expiry/outage checks and all suite counts are recorded in VERIFICATION.md. No completed learner exercise claimed.


Outage recovery follow-up: private identity/API recovery alone was insufficient. Public discovery returned502 after Keycloak stop/start; restarting web refreshed NGINX's static upstream resolution. Include gateway restart and public discovery/login checks after identity networking changes. This is a required recovery ordering step; dynamic upstream resolution is not implemented.
