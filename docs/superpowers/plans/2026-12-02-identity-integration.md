# Identity application integration plan

> Execute inline using executing-plans and test-driven-development; independent review before delivery. Existing full-auto authorization applies.

**Goal:** Connect the private identity service to the HTTPS gateway and application authorization without replacing retained credentials/data.
**Architecture:** Optional identity overlay extends web routing and API JWKS connectivity. Keep bootstrap explicitly active until tested OIDC cutover. JWT identities select subject-scoped memberships; API enforces roles and audit. Browser uses in-memory PKCE tokens.
**Spec:** ../specs/2026-12-01-identity-design.md

## Global constraints

Preserve certs/resolve, .env and secrets/identity; no model/cloud work, host networking or public exposure. Host/browser trust requires explicit approval. Use CA verification, never insecure bypass. All subprocess output containing credentials/tokens stays private. Keep identity admin and management endpoints unproxied. Test DB separate. Maintain one STATE.md ledger.

## Tasks

- [x] Gateway: failing configuration/probe tests; add infra/nginx-identity.conf and identity overlay web network/mount. Proxy only discovery, selected OIDC endpoints, login-actions and resources; deny other auth/master/admin paths and HTTP auth. Override forwarded headers, preserve Keycloak CSP and suppress token-bearing error logs. Add dry-run gateway lifecycle and live CA-verified positive/negative probes. Restart web before live checks; preserve HTTP bootstrap until cutover.
- [x] Identity fixtures: protected separately generated synthetic passwords; create missing fixed users only, refuse conflict and never rotate on retry. Back up identity DB and validate disposable restore before identity changes. Verify stable subjects, correct enabled state and no app password grant. No membership grant from editable claims.
- [x] API: pin supported JWT/cryptography dependencies; failing signature/claim/cache tests; implement bounded fixed-JWKS validator. Add membership RLS migration and actor audit; failing tests for roles/tenant selection/revocation/support audit and bootstrap exclusion. Full backend regressions.
- [ ] Browser: pin adapter, failing local-only/in-memory/role tests, PKCE init/refresh/logout and role-aware controls; demo independent. CA trust approval only after concrete routing/certificate checks are ready. Real sign-in evidence requires trusted browser.
- [ ] Cutover: explicit dry-run mode migration preserving values, backup and tested restore, transient real-token acceptance, failure/recovery and issuer tests. No fallback from OIDC to bootstrap.
- [ ] Document and deliver each verified layer with exact counts, screenshots, staged secret/outgoing history scan, sequential commit/push and updated Restart Point.

## Review focus

Gateway prefix/encoded-path bypass, HTTP credential exposure, upstream error-log token leakage, repeated fixture creation/password loss, stale signing keys, membership revocation and support-audit failure. No completed Phase 2A claim until real trusted browser validation.

Browser code and regression checks delivered; real trusted flow remains pending. Cutover is intentionally unchecked. See STATE.md for the authoritative restart point.

## 2026-12-02 cutover command increment

Pre-flight shared interfaces: auth-config reports mode; the transition verifier consumes the exact mode object and readiness. OIDC overlay clears runtime bootstrap tokens and disables bootstrap while retaining .env. The existing identity gateway uses HTTP denial; the OIDC gateway instead redirects HTTP to a fixed HTTPS root as required by the design. Existing identity lifecycle helpers do not include the OIDC overlay: after cutover, use mode-aware commands and explicit overlays to avoid reverting the mode.

Ruling: deliver guarded transition commands while Windows trust remains pending; no actual OIDC mode change or complete 2A claim until the gate passes. Cost if wrong: deferred live-path defects remain possible; mocked control-flow tests are not acceptance.

Test-first: new auth_mode module absent produced one collection error, then seven new tests passed with the full 51-script suite. Live trust-negative test and configuration validation are recorded in VERIFICATION.md.

Final review fixes: recovery proxy identity dependency and legacy downgrade risk each reproduced RED, corrected, full suite 53 tests green. Mode-aware transition remains pending system trust. Ruling: block legacy recreation after OIDC selection instead of rewriting every lifecycle helper; callers must use auth_mode.py. Cost if wrong: manual Compose can still omit overlays, so this remains an explicit operator boundary.

2026-12-02 acceptance: trust passed and OIDC cutover is active. Real browser login/role/tenant/revocation/support/expiry/logout checks executed. Audience and POST-logout fixes reviewed separately with no consequential findings. Full2A remains unchecked for bootstrap-admin retirement, key rotation/redirect checks and tooling adaptation. Minor deferred: static topology still says HTTP8088; live capture notes disclose it.
