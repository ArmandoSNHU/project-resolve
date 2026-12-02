# Keycloak foundation investigation - 2026-12-02

## Test-first baseline

Initial `python -m unittest discover -s scripts -p test_identity.py` failed with ModuleNotFoundError for identity; implemented scoped lifecycle, protected setup and internal operator. First full run: `Ran 33 tests in 1.604s` / `OK`. Additional startup-failure/sanitization checks produced 35 passing tests.

## Startup and readiness

Initial start included an application dump/restore drill, network attachment and pinned image pull. Keycloak reported a transient bootstrap 503; bounded operator polling continued until readiness and realm/client creation succeeded. Startup logs confirmed Keycloak 26.8.2 listening internally on 8080 and management 9000; neither is published. There was no unresolved startup failure. Distribution warnings mention deprecated default identity-brokering/twitter features and sticky-session route behavior; these remain upstream warnings, not verified federation capabilities.

Base-only test commands emitted orphan warnings for Keycloak because that overlay was omitted. No cleanup was performed; the container is intentional. Include identity overlays for lifecycle and never use broad orphan cleanup.

## Review correction: inherited database privileges

Read-only review found existing role adoption checked privilege flags but not memberships. A role with ordinary flags could inherit resolve_app or resolve_admin and violate isolation. Added `test_inherited_database_privileges_are_rejected`: `Ran 10 tests in 0.046s` / `FAILED (errors=1)` because the validator did not exist. Implemented membership query plus validator rejecting any inherited membership. Full scripts: `Ran 36 tests in 1.104s` / `OK`. Re-ran real database provisioning: database_ready true, password_rotated false; real realm verification remained green. No production role escalation was injected.

## Verification and limits

Start returned backup_retained/restore_counts_match true. Repeated provisioning and explicit verification returned all realm, client PKCE, issuer and RS256 checks true. Scoped restart after dry-run retained the realm and client. SQL inspection confirmed keycloak owner resolve_identity and all five privileged role flags false. Application suites: backend `28 passed, 1 warning in 2.31s`, frontend `Tests 12 passed (12)`, Linux `Ran 10 tests in 0.786s` / `OK`. TLS continued to verify using the original CA. No application data writes from smoke/Postman, no credential rotation, no browser sign-in or learner completion.

Restore comparison covers three row counts, not complete RLS/schema/data equality or disaster recovery. Identity backup, browser routing/trust, user provisioning, JWT/memberships and authentication cutover remain separate work.

## Report capture recovery

Reusing localhost:8107 initially showed a cached TLS title, then empty HTTP responses. A file-backed replacement on 8107 also failed; no valid capture was claimed from those attempts. Served the same report on a freshly bound 8108, verified the Keycloak title, captured and visually reviewed it. Scoped listener inspection found a remaining project report Python process on 8107 after the first cleanup; verified its exact script command and stopped it. Final listener query returned no listeners on 8107/8108. Root cause of the empty responses remains unresolved; do not treat session completion alone as listener cleanup proof. Only the reviewed 8108 image is published.
