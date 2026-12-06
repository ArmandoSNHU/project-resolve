# Phase 1 verification — 2026-12-01

## Operations/security documentation follow-up

See the Linux milestone section at the end for the newer layer verification. This section records the earlier documentation-only inspection.

Read-only inspection on 2026-12-01 against the core implementation at `dd2e28a` produced the following results. No service restart, incident injection or application change was needed for this documentation pass. The functional suite results below are from the implementation pass, not a new suite execution.

| Check | Actual output / observation |
|---|---|
| Scoped Compose process/publication inspection | API, PostgreSQL and Redis `running healthy`; web `running`, only `127.0.0.1:8088->8080/tcp` published |
| HTTP readiness through NGINX | `ready`; API/PostgreSQL/Redis `healthy`; timestamp `2026-12-01T16:04:15.639246-06:00` |
| HTTP liveness and selected response headers | `200`; CSP self-only resource policy with `frame-ancestors 'none'`; nosniff; frame `DENY`; cache `no-store` |
| PostgreSQL listener | `/run/postgresql:5432 - accepting connections` |
| Redis command | `PONG` |
| Runtime database role metadata | `resolve_app`: `rolsuper=f`, `rolbypassrls=f` |
| Table policy metadata | `tickets` and `audit_events`: `relrowsecurity=t`, `relforcerowsecurity=t` |
| Migration version | `1` |
| Effective API process user | `uid=10001(resolve) gid=10001(resolve) groups=10001(resolve)` |
| Web read-only filesystem / configured user | `true nginx` |
| NGINX configuration test | `syntax is ok`; `test is successful` |

These observations prove selected runtime properties at inspection time. Metadata alone is not an authorization test; listener/PING alone is not a customer workflow. See [OPERATIONS.md](OPERATIONS.md), [TEST_MATRIX.md](TEST_MATRIX.md) and [SECURITY.md](SECURITY.md) for reproducible commands, enforcement tests and limitations.

## Core implementation verification

Executed against the working Phase 1 core slice, before its initial commit. This verifies the implemented ticket/dashboard/deployment scope, not the full roadmap or production readiness.

| Command/check | Actual result |
|---|---|
| `python scripts/lab.py test` — backend container with real isolated PostgreSQL and Redis | `15 passed, 1 warning in 1.31s` |
| Same command — pinned Node frontend container | `Test Files 2 passed (2)`; `Tests 8 passed (8)` |
| `python -m unittest discover -s scripts -p test_safety.py` | `Ran 2 tests` / `OK` |
| `python scripts/smoke.py --restart` | `8 live smoke checks passed (including API restart persistence)` |
| `python scripts/lab.py recover`, then smoke with restart | `Project services recovered; data preserved. Run smoke validation next.` followed by the same 8 passing smoke checks |
| TypeScript + Vite build with `BASE_PATH=/project-resolve/` | Build succeeded; assets reference `/project-resolve/assets/` |
| Local static-server navigation and refresh at `/project-resolve/#tickets` | Heading `Follow the evidence.`, 3 fixture rows, demo label and subpath assets loaded |
| Browser create/update flow | `created: true`, `updated: true`, `mode: Demo workspace` |
| Desktop/mobile inspection | Captures reviewed; no document horizontal overflow; ticket table scrolls within its container |

Backend coverage includes missing/bad credentials; spoofed tenant header; cross-tenant read/write denial; create/read/update; validation; persistence between application instances; direct RLS read/write enforcement; role privilege checks; readiness dependency failure; bootstrap disabled/weak token behavior; API docs-as-contract; and interactive-docs-disabled behavior.

Frontend coverage includes demo labeling, create/search, failed live connection without demo fallback, modal Escape/focus return, rejected external or credential-bearing API URLs, refusal to send bootstrap credentials from a public Pages origin, and acknowledgment of a saved ticket when the following refresh fails.

Safety regressions cover an inherited hostile COMPOSE_PROJECT_NAME and gateway access logs excluding query/referrer/authorization fields. A fresh read-only review found these issues plus mutation-refresh behavior and Swagger CSP conflict; all four were corrected and their regressions watched fail then pass. The initial test runs failed because application modules were absent; later behavioral regressions produced assertion failures before fixes.

Build logs are local under ignored `artifacts/phase1-tests.log`, `phase1-start.log` and `phase1-rebuild.log`. Smoke checks retain synthetic tickets and do not create completed exercise records. Only the web service publishes a host port (`127.0.0.1:8088`); database/cache/API have no host publication. The test database was stopped after verification. Recovery did not delete volumes.

Final inspection found API/PostgreSQL/Redis healthy and web running. One idle-memory snapshot reported API 47.52 MiB, PostgreSQL 42.18 MiB, Redis 5.793 MiB and web 6.324 MiB; this is not a load/performance benchmark. Documentation verification reported `39 local documentation links verified; AGENTS.md within 150 lines`. Local secret-value scan of nonignored candidate files reported `Secret-value scan: PASS`.

## Limits and follow-up

- One backend warning: Starlette deprecates the httpx test transport in favor of httpx2; all tests passed. Migrate the test dependency in a future pinned update.
- Host Node 24.14.1 is below jsdom 31.0.1's supported minimum. Container Node 24.23.0 is authoritative for tests; host test results alone are insufficient.
- Static preview emitted one favicon 404; application JS/CSS and hash-route refresh succeeded. A favicon is deferred polish.
- Screenshot capture used the available Playwright browser tool because the Windows computer-use runtime was unavailable. See [capture provenance](screenshots/INDEX.md).
- No enterprise SSO/TLS, customer configuration API, webhook worker, telemetry pipeline, incident injection, CI workflow, full backup-restore drill, security audit or public deployment is claimed. Phase 1 is an initial working core slice; its remaining requirements stay open.


## Linux Operations milestone - 2026-12-01

New optional tools profile verified with fresh one-shot containers after final rebuild. [Linux guide](LINUX_OPERATIONS.md), [actual report](evidence/2026-12-01-linux-report.txt), [screenshot](screenshots/2026-12-01_linux-operations.png) and [troubleshooting record](troubleshooting/linux-layer.md) preserve the commands, vantage and limitations.

| Executed check | Actual result |
|---|---|
| Linux unittest suite | `Ran 10 tests in 0.602s` / `OK` |
| ShellCheck on both scripts and test stub | Exit 0, no findings |
| Dry-run / capability check | Exit 0; fixed targets listed / `capabilities=ready network_calls=0` |
| Live DNS/TCP/HTTP from internal data network | `checks=7 failures=0`, timestamp `2026-12-01T23:21:47Z` |
| Disposable permission deny and repair | `uid=10002 initial_mode=0`; `unreadable=confirmed`; `repair=verified mode=600 cleanup=on-exit`; exit 0 |
| Effective runtime assertions | UID 10002, capabilities 0, no-new-privileges 1, root read-only, Docker socket absent, lab credentials absent |
| Parsed Compose assertions | Data network only; no ports, bind mounts or credential environment; restricted user/capabilities |
| Full backend regression | `15 passed, 1 warning in 1.43s` |
| Full frontend regression | `Test Files 2 passed (2)`; `Tests 8 passed (8)` |
| Safety suite | `Ran 2 tests in 0.004s` / `OK` |
| Core HTTP smoke | `7 live smoke checks passed`; synthetic ticket retained |
| Final core state | API/PostgreSQL/Redis healthy; web running with only `127.0.0.1:8088->8080/tcp` published |

Total automated coverage is 35 cases/methods (15 backend, 8 frontend, 2 safety, 10 Linux), excluding extra unittest parameter subtests. Live probes and smoke are separate counts. The permission test validates cleanup. No dependency outage or Linux VM administration is claimed. Test database and temporary localhost report server stopped; one-shot tools containers removed themselves. Core services remained running.

The initial tests failed before implementation. A subsequent failure exposed noexec PATH fall-through to real tools; this was corrected before final verification. The screenshot renders actual recorded command output, not a terminal or live dashboard. No learner credit is assigned.


## Organization configuration milestone - 2026-12-01 (local date)

Implemented pre-provisioned organization settings with FORCE RLS, column-scoped update privileges, optimistic concurrency and transactional audit writes. Actual live evidence: [organization report](evidence/2026-12-01-organization-live.txt). Workflow and limitations: [configuration guide](ORGANIZATION_GUIDE.md). Investigation history: [troubleshooting record](troubleshooting/organization-configuration.md).

| Executed check | Actual result |
|---|---|
| Full backend container suite | `28 passed, 1 warning in 2.25s` |
| Frontend container suite | `Test Files 2 passed (2)`; `Tests 12 passed (12)` |
| Safety suite | `Ran 2 tests in 0.003s` / `OK` |
| Linux suite | `Ran 10 tests in 0.659s` / `OK` |
| Organization HTTP acceptance through NGINX | `11 organization live checks passed` |
| Core HTTP smoke after rebuild | `7 live smoke checks passed` |
| Browser demo settings save | Default severity changed to S2, version advanced to 2, explicit session-only success shown |
| Final browser geometry | `PASS mobile` at 390 x 844 and `PASS desktop` at 1440 x 1100; no document horizontal overflow |

Total: 52 automated cases/methods, plus separate 11 organization and 7 core live checks. Frontend tests were rerun after the final mobile CSS change. Browser screenshots show demo mode, not authenticated live UI; live persistence/isolation was separately checked over HTTP. No full browser live-login suite, SSO, user-level authorization or public signup is claimed.

Migration 002 applied to the existing lab; rerunning numbered migrations preserved saved settings and existing ticket IDs. API restart preserved the profile. Original editable settings were restored using version guards; versions and audit records intentionally advanced. Two synthetic organization smoke tickets remain from the initial failed and corrected acceptance attempts. The first harness failed on transient non-JSON proxy response during restart; its restoration was recovered safely, then the corrected run passed. Core smoke retained an additional synthetic ticket. None counts as an assessed exercise.

Changed services rebuilt/restarted before capture, and the browser explicitly reloaded the final assets. UI asset provenance is in the screenshot index. Independent read-only review found no blocking isolation/transaction defect; its stale-notice recommendation was reproduced with failing tests and fixed, and its audit-count coverage improvement was applied. Application dependencies were unchanged.

## 2026-12-01 - Postman CLI verification

Executed with Postman CLI 1.96.0. `--dry-run` performed no secret read/CLI launch; `--check-tools` confirmed the version. Full script suite: `Ran 13 tests in 0.016s` / `OK`. Authenticated collection at 2026-12-02T01:27:09Z: **14 requests, 14 assertions, zero request/assertion/script errors, exit 0**. Intentional false assertion: **1 assertion, 1 failed assertion, exit 1**, expected negative control. [Exact aggregate record](evidence/2026-12-01-postman.txt), [capture](screenshots/2026-12-01_postman-verification.png), [investigation](troubleshooting/postman-cli.md).

One synthetic ticket and one same-value organization audit/version revision retained. Raw credential-bearing reports discarded. Prior 28 backend / 12 frontend / 10 Linux results remain historical; those suites were not rerun here because no application/container behavior changed. No learner completions created. Capture is a browser rendering of recorded results, not live telemetry or a terminal capture.

## 2026-12-02 TLS resume verification

`python -m unittest discover -s scripts -p 'test_*.py'`: `Ran 26 tests in 1.377s` / `OK`. Intentional failure-path tests print sanitized Postman/TLS failure messages; these are not failed live checks.

`python scripts/tls.py verify --run` exited 0: `valid: true`, `https_live: true`, `tls_protocol: TLSv1.3`, `health_checks: 2`, `wrong_hostname_rejected: true`, `untrusted_ca_rejected: true`, `host_trust_changed: false`. CA SHA-256 matches the [saved evidence](evidence/2026-12-02-tls.txt). Separate tools/certificate/live stage probes all returned PASS. Existing secrets, certificates and persistent data were not changed.

Earlier TLS implementation baseline (not rerun during documentation closure): backend `28 passed, 1 warning in 2.16s`; frontend `Tests 12 passed (12)`; Linux `Ran 10 tests in 0.669s` / `OK`; disable/re-enable, three private-path nondisclosure probes and read-only leaf-only loopback mounts passed. Red/green review corrections are documented in [troubleshooting](troubleshooting/tls-foundation.md).

Captured and visually reviewed the recorded evidence report via Playwright at localhost:8107, then stopped that temporary server. The screenshot shows historical command output, not a browser-trusted HTTPS page, live telemetry or completed training. No browser trust installed; Keycloak remains pending.

## 2026-12-02 Keycloak foundation

Red: identity module absent (`Ran 1 test` / `FAILED (errors=1)`). Implemented nine initial checks; review's inherited-role regression red `Ran 10 tests in 0.046s` / `FAILED (errors=1)`, then final scripts `Ran 36 tests in 1.104s` / `OK`. Commands: `python -m unittest discover -s scripts -p 'test_*.py'`; explicit local Compose backend/frontend/Linux test services. Backend `28 passed, 1 warning in 2.31s`; frontend `Tests 12 passed (12)`; Linux `Ran 10 tests in 0.786s` / `OK`. Total 86 automated cases/methods. Existing Starlette/httpx deprecation remains.

After setup/start dry runs, real preflight returned configuration_valid true; start returned backup_retained/restore_counts_match true and all realm/client/issuer/JWKS checks true. Repeated provision and verify passed. Scoped dry-run/restart of Keycloak followed by verify passed. After review fix, real database provisioning returned database_ready true and password_rotated false; realm verification remained green. SQL inspection showed keycloak owned by resolve_identity with five privileged flags false. Keycloak has only internal identity-data and no host publication; PostgreSQL retains its original volume plus data/identity-data networks. Web loopback HTTP/HTTPS unchanged.

Final TLS probe: original CA SHA-256, TLSv1.3, two health checks and both negative handshakes passed. No app smoke/Postman write runs. Test DB stopped; core and identity services remain running. [Report](evidence/2026-12-02-keycloak.txt), [screenshot](screenshots/2026-12-02_keycloak-verification.png) and [investigation](troubleshooting/keycloak-foundation.md). Final report listeners 8107/8108 closed after explicit PID/command verification. Screenshot is recorded-command evidence, not browser-trusted sign-in. App auth remains bootstrap; identity database backup/restore, user provisioning, JWT/membership enforcement, gateway routing and frontend PKCE remain future work.

Fresh read-only review identified one important inherited-role adoption issue, fixed with red/green regression and actual re-provisioning. No other critical/important finding was reported. No host trust or unrelated service changed; no existing secret/certificate replaced or training exercise credited.


## 2026-12-02 identity application integration

Final backend: `58 passed, 1 warning in 4.89s` (existing Starlette/httpx deprecation); frontend: `Test Files 3 passed (3)` / `Tests 18 passed (18)`; scripts: `Ran 44 tests in 1.519s` / `OK`; Linux: `Ran 10 tests in 0.669s` / `OK`. Total 130 cases/methods. Backend command: local Docker Compose test service via captured/redacted runner; frontend: explicit project Compose profile test run --build --rm frontend-test; scripts: unittest discover -s scripts -p test_*.py; Linux: profile tools run --rm --no-deps linux-tools python test_linux.py. All Compose calls used project-resolve and the local Docker endpoint.

Final migrate-api dry-run then run returned backup_retained, restore_counts_match and api_migrated true, auth_cutover false. Web dry-run then build/recreate succeeded. After restart TLS returned original CA fingerprint, TLSv1.3, health_checks 2 and both handshake negatives true. Gateway returned canonical_issuer, http_identity_denied, login_form and keycloak_csp true, denied_paths 8. Private operator returned realm_contract, client_pkce_contract, issuer_verified and jwks_rs256 true, auth_cutover false. Earlier repeated real users provisioning returned fixture_users 6, assigned_memberships 5, passwords_rotated false with retained identity backup and matching restore counts.

[Reviewed browser capture](screenshots/2026-12-02_identity-bootstrap.png) shows the rebuilt deployment in demo mode over HTTP, not authenticated live tenant data or OIDC acceptance. Browser trust import remains pending at the Windows dialog. No training completion or real-token API acceptance claimed. [Investigation](troubleshooting/identity-integration.md) records failures, review fixes and credential-output exposure.


## 2026-12-02 guarded transition increment

`python -m unittest discover -s scripts -p 'test_*.py'`: `Ran 53 tests in 1.570s` / `OK`. Initial missing module red: one error; review regression red: nine tests, one failure and one error; both review fixes then passed the complete suite. Backend/frontend/Linux unchanged from the prior 58/18/10 verification; not rerun for this script/config-only increment.

Both transition dry runs completed without service calls. Real OIDC attempt returned SYSTEM_TRUST_NOT_READY and exit 1, with API/web IDs and retained .env/certificate/identity-file hashes unchanged. Both overlays passed Compose config --quiet. OIDC proxy `nginx -t` returned syntax is ok / test is successful. Disposable mode save/read and legacy downgrade guard passed. Scoped Keycloak stop dry-run preceded a real stop; bootstrap proxy `nginx -t` passed with identity unavailable; finally restarted Keycloak. Post-restart private realm/client/issuer/JWKS checks passed; gateway canonical issuer, eight denied routes, HTTP denial, login form and CSP passed; TLS original CA/TLSv1.3/two health checks/wrong-host and untrusted-CA negatives passed. Live mode verifier returned mode_verified bootstrap, ready true, browser_acceptance false.

The Windows current-user root import still waits at Security Warning. No successful OIDC transition, browser sign-in or complete recovery transition is claimed. No visible UI change or new screenshot in this increment.


## 2026-12-02 trusted OIDC acceptance increment

The approved CA import completed in CurrentUser Root; normal system TLS check passed. Guarded OIDC dry-run/run returned mode_verified oidc, ready true. Existing credentials/certificates/volumes preserved; both databases backed up and restore counts checked before cutover. HTTP now redirects to the fixed HTTPS root; bootstrap tokens are rejected. Include compose.oidc.yaml after the other three overlays for builds; use auth_mode.py for recreation.

Real browser sign-in reached Keycloak VERIFY_PROFILE for synthetic fixtures; supplied .invalid email and synthetic names for Northstar admin, Cedar member, Northstar support and instructor. No password reset. Login initially failed at API with 401 because the audience mapper referenced a nonexistent client. `identity.py audience --dry-run` / `--run` performs a narrow, backup-backed migration from included.client.audience to included.custom.audience, preserving Keycloak's userinfo.token.claim=false default and rejecting unfamiliar configurations. Repeat-safe contract tests and live token acceptance verify the correction. Reference: https://www.keycloak.org/admin-api/protocol-mappers.

Actual browser results: Northstar admin and Cedar member /me 200 with correct assignments; support /me 200 with assigned role; instructor /me 200 with no memberships and customer API 403. Cedar member organization PUT and ticket PATCH 403, forged Northstar header 403, organization version unchanged. Support missing reason 400, valid reason read 200 with persisted audit row, unassigned tenant and create 403. Temporarily revoked Cedar membership yielded 403, restored membership yielded 200. Expired captured access token yielded 401. POST logout had no query string, returned to the app, and next sign-in required credentials. Browser storage held one stale Keycloak callback record from an interrupted flow but no JWT matches; session storage empty. This is not a complete storage forensic audit.

Scoped Keycloak outage plus API cold-cache restart produced liveness 200/readiness 503. Restored Keycloak and API in a finally path; mode/readiness returned oidc/ready. Identity contract reverified. Test database stopped. No ticket creation or successful organization changes during these acceptance probes; synthetic profile records and support audit are intentional additions. Existing app rows preserved.

Full suites: scripts `Ran 55 tests in 1.438s` / `OK`; backend `58 passed, 1 warning in 5.13s`; frontend `Tests 19 passed (19)`; Linux `Ran 10 tests in 0.684s` / `OK` (142 cases/methods). Audience red: two errors, then normalization regression one error; final green. POST logout red: 1 failed/18 passed, then 19 passed after implementation. Mode-aware gateway probe red: one error, then green. API/frontend/Keycloak changes restarted before their live checks. Separate fresh reviews found no consequential issues in the audience repair or POST logout.

Remaining before complete 2A: bootstrap-administrator retirement/recovery design execution, full signing-key rotation and redirect-negative live checks, OIDC smoke/Postman adaptation and remaining role mutation acceptance. Onboarding and SAML remain later slices. Screenshots in screenshots/INDEX.md are real running-system evidence, not completed training.


Outage recovery follow-up: private identity/API recovery alone was insufficient. Public discovery returned502 after Keycloak stop/start; restarting web refreshed NGINX's static upstream resolution. Include gateway restart and public discovery/login checks after identity networking changes. This is a required recovery ordering step; dynamic upstream resolution is not implemented.

Final gateway restart verification: gateway_verified, canonical_issuer, http_identity_redirected, login_form and keycloak_csp true; denied_paths8; http_identity_denied false as expected for OIDC redirect. Mode verifier returned oidc/ready. TLS verify returned original CA, TLSv1.3, two health checks and wrong-host/untrusted-CA rejection true.


## 2026-12-02 scoped operator retirement

Full scripts: `Ran 65 tests in 1.546s` / `OK`. New tests cover protected/preserved service state, no auth fallback, service-only client, scope reconciliation, correct master denial, read-only capability refusal, explicit post-disable recovery and absent bootstrap runtime variables. Red evidence: initial five errors; missing setup file one failure; admin-scope two errors; review fixes two errors plus environment test failure; empty-to-null runtime regression one failure. Backend/frontend/Linux source unchanged; prior 58/19/10 results remain their baseline, not reruns this increment.

Real operator-setup and repeat returned backup_retained/restore_counts_match true, service_operator/resolve_access/master_access_denied true. The current verify command succeeded through service authentication before retirement. retire-bootstrap dry-run then run returned administrative_roles_verified/bootstrap_disabled/credentials_preserved true and backup/restore success; verify passed afterward. OIDC runtime initially rejected empty bootstrap values and restart-looped; null/unset fix followed a failing regression and recreated Keycloak. Raw secrets/logs were withheld or redacted. See troubleshooting/operator-retirement.md for limits and recovery.

Post-recreation: realm_contract/client_pkce_contract/issuer_verified/jwks_rs256 true; scoped service resolve/master-denial/admin-role checks true; bootstrap_credentials_rejected/credentials_preserved true. Gateway verified with eight denied paths, HTTPS login/CSP and fixed HTTP redirect. mode_verified oidc/ready true. Docker inspect confirmed both bootstrap environment variable names absent, not merely empty. Keycloak has no published ports.

## 2026-12-02 redirect and PKCE negatives

Initial regression: `Ran 1 test in 0.000s` / `FAILED (errors=1)` (probe module absent). Implemented probe: `Ran 4 tests in 0.002s` / `OK`. Full scripts: `Ran 69 tests in 1.464s` / `OK`. Live dry run then execution returned `{"rejected_cases": 6, "redirects_followed": false, "credentials_sent": false, "system_tls_trust": true}`. No application/service code changed or restart needed. No UI feature or screenshot added. Prior backend/frontend/Linux results remain historical.

Review correction: generic identity errors could falsely pass negatives. Added a valid authorization/login-form baseline before all six negative requests. Regression `FAILED (failures=1, errors=1)` before fix; final full suite `Ran 70 tests in 1.611s` / `OK`. No deferred review findings.

Strengthened live rerun: `{"valid_login_baseline": true, "rejected_cases": 6, "redirects_followed": false, "credentials_sent": false, "system_tls_trust": true}`.

## 2026-12-02 retained key rotation

Initial function tests `FAILED (errors=3)`; regeneration regression `FAILED (failures=1)`; actual supported-field regression `FAILED (errors=1)` before fixes. Final full script suite `Ran 81 tests in 1.698s` / `OK`.

Prepare/activate/reset returned backup_retained and restore_counts_match true. Final reset returned status ok, baseline_restored true, fixture_active false, old_key_retained true, fixture_key_retained true. Real browser acceptance: `{"keyChanged":true,"oldStatus":200,"newStatus":200,"bothKeysPublished":true}`; after reset `{"oldStatus":200,"newStatus":200}`. Memory-only capture fields cleared. No API restart during overlap, so existing validator process exercised JWKS discovery. Application/frontend/Linux source unchanged; earlier suites not rerun. No screenshot: no new visible feature; aggregate browser results are actual executed evidence. Initial reviewer approved priority-update boundary; revised metadata path self-reviewed after reviewer usage exhaustion.

## 2026-12-02 OIDC tooling

Initial missing-module failure, collection membership assertion failed before update, smoke functions missing before implementation, preflight-cleanup and cleanup-exit regressions failed before fixes. Final full scripts: `Ran 90 tests in 1.539s` / `OK`.

Postman CLI1.96.0: `passed:true`, `report_valid:true`, `exit_code:0`, `requests:14`, `request_errors:0`, `assertions:14`, `failed_assertions:0`, `script_errors:0`. Collection SHA25692b50fb3e5b9d47e59bd9e62a653353d4e6c2a587d4bb8ca818cacf70a8edc0d. Live smoke: `{"checks_passed":9,"oidc":true,"restart_persistence":true,"synthetic_ticket_retained":true}`. Handoff file existence after consumer: False. Local review found cleanup issues, regressions fixed. No independent final review due reviewer usage limit. No new UI screenshot: tooling output and existing authenticated UI are the evidence. Existing application tests not rerun because app source unchanged.

## 2026-12-02 identity acceptance and topology correction

Topology regression failed1/20 before replacing HTTP8088 artwork labels with canonical HTTPS8443. Rebuilt/recreated web with all OIDC overlays; live label count1, reviewed screenshot under docs/screenshots. Frontend `Tests 20 passed (20)`; backend `58 passed, 1 warning in 5.18s`; Linux `Ran 10 tests in 0.708s` / `OK`. Scripts most recent `Ran 90 tests in 1.539s` / `OK` (unchanged here).

Real northstar-member: login/me200, create201, attempted update403 and ticket status unchanged. Real northstar-support: reason-bearing update200, resolved true; database query found exactly1 support_engineer ticket.resolved audit for the synthetic acceptance ticket. Member profile completed with synthetic .invalid fields. Prior accepted Postman run covers admin create/update/config writes. Existing denied member config, no-membership, tenant-forgery, expired-token, logout, outage, redirect and rotation evidence remains in this file. Synthetic role ticket is retained resolved, not an exercise completion.

Fresh-setup regression: `Ran 2 tests in 0.024s` / `FAILED (failures=1)` before changing the default. Final full scripts `Ran 92 tests in 1.298s` / `OK`. No live environment modified or services restarted for this generator-only change. Full clean-checkout installation remains untested.

## 2026-12-02 onboarding server layer

Initial missing endpoints: `5 failed, 58 passed, 1 warning in 5.56s`. Initial implementation:63 passed. Added DB/audit regressions: `1 failed, 65 passed, 1 warning in 7.26s` (SQL CHECK permitted NULL accepted version). Explicit non-null guard fixed; reran migration against fresh ephemeral test DB. Final `67 passed, 1 warning in 7.40s`.

Live deployment: backup_retained/restore_counts_match true; migration004 applied; API rebuilt/restarted with OIDC overlays; web restarted for upstream DNS; mode_verified oidc/ready true. Real Northstar administrator browser fetch: initial200, confirmed200, acceptance200, accepted true, seven checks, handoff200, exerciseCredit false. Existing settings values retained; version/audit/checklist updated intentionally. No UI capture yet because wizard follows in next increment. Local review performed; independent reviewer unavailable.

## 2026-12-02 onboarding wizard

Initial missing component TS2307 before implementation. First23 frontend tests green; loading false-confirmation regression produced1failed/24passed, then25green. Live inspection found pending requests displayed needs-attention before measured response; regression1failed/25passed, then final `Tests 26 passed (26)`. Web rebuilt/recreated with all OIDC overlays after both corrections and secondary-button contrast fix.

Northstar and Cedar administrator UI: confirmation200, acceptance200, Acceptance passed count1, handoff visible. Same-value Organization save invalidated Cedar acceptance: label0, handoff button0, acceptance disabled true; reconfirm/rerun restored. API restart followed by reload retained acceptance. Final scoped Redis drill after dry-run: status200, accepted false, Redis false, handoff hidden; restored Redis in finally, rerun accepted true/Redis true. First capture was taken before response completion and was discarded; published failure capture waits for actual server result.

Database aggregate: current accepted organizations/onboarding rows `2|2`; audit actions onboarding.accepted6, onboarding.failed2, onboarding.profile_confirmed4. 390px viewport: document width375, handoff present, no horizontal overflow. Three reviewed real captures in screenshots/INDEX.md. Existing backend67/scripts92/Linux10 remain latest relevant baselines (unchanged by UI). Independent review unavailable; local review with red-green corrections disclosed. No completed learner exercises.

## 2026-12-02 private SAML foundation

Initial module/operator absence failed before implementation; newline validation regression failed before fix. Final `Ran 98 tests in 1.805s` / `OK`. Initial start: database_created true, password_rotated false, metadata_verified true, canonical_entity true, signing_certificates1. Repeat setup/seed/start preserved files; database_created false, backup_retained true, restore_counts_match true.

Explicit scoped dry-run/restart followed by metadata verification: metadata_verified true, signing_certificate_preserved true, fixture_files_preserved true. Docker inspection: running true, published_ports {}, networks [project-resolve_identity-data], bootstrap_admin_env_present false. PostgreSQL has_table_privilege for resolve_federation SELECT on organizations/memberships returned `f|f`. No private data printed. Existing app/backend/frontend/Linux code unchanged; prior baselines retained. Local review only; independent reviewer unavailable. No UI changed and no browser federation screenshot claimed.

## 2026-12-02 SAML broker integration and recovery

Gateway tests initially failed2errors, broker tests3errors, missing drill1error, missing logout patch1error and seed logout attribute1error; implementations followed. Unsupported recovery Compose flag produced1failure before correction; meaningful recovery interruption test now verifies restart and preserved seed/credentials. Final full scripts `Ran 107 tests in 1.514s` / `OK`. Existing backend67/frontend26/Linux10 remain latest unchanged-source baselines. Local review only.

Trusted gateway:11 private/unapproved paths404, canonical metadata valid. Regular OIDC gateway remained valid with federation stopped and web restarted; IdP restored. Broker provision and repeat passed, primary Keycloak/web restarted before initial browser login. Real SAML login: /me200, exactly Cedar customer_member; Cedar organization200/Northstar403. An earlier nonexistent endpoint404 probe is discarded.

First mismatch attempt reused an existing session and timed out; discarded. After fresh localhost cookies, wrong broker signing certificate returned400, exact notice Invalid signature in response from identity provider, no captured app token. Reset returned baseline_restored true; fresh login /me200. Good/bad public certificate recovery metadata retained; no signature-validation bypass/private key replacement.

Logout initially IdP400/Logout failed: omitted POST logout endpoint. Backed-up offline temporary service-admin recovery repaired only fixed client endpoint; temporary_recovery_client_removed true and fresh credentials rejected. Separate SQL count of that temporary client returned0. Initial unsupported Compose flag attempt created no client and restored IdP. Original seed retained privately, endpoint-only amendment preserved passwords/certificates. Restarted IdP, metadata verified, repeated seed/broker checks passed.

Final browser: login /me200; logout POST with no query returned root/sign-in button; choosing SAML again required IdP password without clearing cookies. Final drill-status mismatch_active false/baseline_restored true; gateway verified11 denials; OIDC ready true. Three reviewed screenshots indexed. Initial login-page capture contained masked autofill and was replaced with reviewed empty-field capture. No learner exercise credit; unknown broker identity handling not separately browser-tested.

## 2026-12-02 dynamic tenant storage

Red: `2 failed, 71 passed, 1 warning in 8.01s`, original fixed tenant checks rejected third-tenant organization/ticket inserts. Migration005 and runtime-privilege regression: `74 passed, 1 warning in 8.26s`. Retained resolve backup_retained/restore_counts_match true; corrected detached dry-run then live migration; API/web restarted. Row counts unchanged `2|10|42|6` (organizations/tickets/audits/memberships), schema version5, OIDC ready true. No new live tenant/user or screenshot; source change is database constraints only. Scripts107/frontend26/Linux10 unchanged baselines. Local review only.

## 2026-12-02 audited customer provisioning

Missing backend/script modules failed before implementation. Final backend `85 passed, 1 warning in 8.63s`; scripts `Ran 111 tests in 1.780s` / `OK`. Added real audit-failure rollback, no duplicate audits, disabled membership refusal and runtime ledger denial; simulated DB failure after user creation retains one identity/password.

Retained resolve backup/restore passed, migration006 applied, API rebuilt/recreated and web restarted, OIDC ready. First live operator failed before mutations because /operator entrypoint lacked /app import path; aggregate probe exit1/resolve_module_missing true. Fixed explicit operator PYTHONPATH; provision then created Harbor administrator/organization/membership and2 audits. Repeat returned created false/audit_added0 and unchanged manifest bytes. Keycloak/web restarted before browser acceptance; gateway contract passed.

Actual Harbor /me200 with one customer_admin membership; onboarding confirm200/accept200/handoff visible; synthetic ticket201; Northstar403/Cedar403; browser storage JWT pattern matches0. Disable changed true/audit1, same token tenant request403; enable changed true/audit1, request200. Repeat after customer profile confirmation still created false/audit0. Database aggregate ledger1/active membership1/operator audits4/current onboarding accepted true. Existing Northstar-admin and Cedar-member browser login /me200 with original assignments/no alerts. Harbor relogin and saved handoff passed; reviewed screenshot indexed. Frontend26/Linux10 unchanged baselines. No exercise credit or independent review claim.

## 2026-12-02 Kubernetes tooling

Initial missing kube_tools module failed collection before implementation. Final full script suite `Ran 117 tests in 2.103s` / `OK`. Official checksum fetches succeeded; local download and execution returned tool_checksums_verified true, kind0.33.0, kubectl1.37.3, project_local true. No cluster created. Read-only Docker query found no existing nodes labeled project-resolve; Docker memory33562927104 bytes. Registry inspect kindest/node:v1.37.3 returned not found; selected official kind release1.37.0 digest, with patch-gap limitation. No global PATH/default context/host network changes.

## 2026-12-02 Kubernetes K0 cluster

Initial missing module failed; local review added a failing partial-creation identity regression, then fixed refusal without overwriting saved identity. Final scripts `Ran 125 tests in 2.298s` / `OK`. Actual pinned node pull/create succeeded: ready_nodes1/ready_pods9, namespace_verified/api_loopback_only/ownership_verified true, memory_limit_bytes8589934592/cpu_limit4 (pids4096 checked). Default kubeconfig fingerprint unchanged. Docker inspection confirmed only6443/tcp mapped127.0.0.1:16443 and only project-resolve-kubernetes network.

Owned restart returned the same readiness and preserved node/image/CA/kube-system/project-namespace identities; Compose OIDC ready true. Actual timestamp/aggregate output is docs/evidence/kubernetes-k0.json; reviewed report screenshot indexed. Creation used the pre-review loaded implementation, while restart and final checks use current code; the partial-resume refusal is regression-tested, not a fabricated crash drill. No cluster creation failure/destructive cleanup occurred. App/backend/frontend/Linux sources unchanged; latest85/26/10 baselines retained. Independent reviewer unavailable; local review disclosed. Kubernetes1.37.0 patch gap, privileged node boundary, no NetworkPolicy enforcement and no application deployment remain explicit limitations.

K0 repeated create on the recorded ready cluster returned the same1-node/9-pod/namespace/ownership/resource verification without recreation.


## 2026-12-02 — K1 origin prerequisite

The API selects exactly one approved public origin through RESOLVE_PUBLIC_ORIGIN (Compose fixed to https://localhost:8443; Kubernetes planned https://localhost:9443). Both issuer validators reject the other deployment's tokens, including a regression using the same signing key. Internal JWKS remains the fixed private Keycloak service. Browser PKCE login and POST logout use the selected approved browser origin; arbitrary origins cannot initialize identity. No new public endpoint or credential changes.

Red evidence: backend `2 failed, 85 passed, 1 warning in 8.54s`; frontend initially TS2554, then topology `1 failed | 27 passed (28)`. Green: backend `87 passed, 1 warning in 8.47s`; frontend `Tests 29 passed (29)` across four files; scripts `Ran 125 tests in 1.815s` / `OK`. Existing Starlette/httpx warning remains. Compose API/web dry-run, build, recreation and web restart passed; OIDC ready true. Trusted browser Northstar admin login /me200, correct single membership, no alerts, local/session storage0. K1 workloads and live9443 acceptance are still pending. Local code review only; independent reviewer unavailable.


## 2026-12-02 — Kubernetes protected seed and leaf

Added default-dry-run kube_seed.py and kube_tls.py. Separate bundle contains three database passwords and six synthetic-user passwords; fixed UUID subjects, complete synthetic profiles, exact9443 PKCE client,120-second access tokens, no standing realm admin. Exclusive creation and strict validation preserve existing/partial/changed material. Separate3072-bit RSA localhost leaf uses the retained CA with random serial; no CA private key copy or host trust changes. Actual setup repeated unchanged; leaf generation and repeat verification passed, all Compose certificate file hashes unchanged. New paths are Git-ignored. No cluster application resources or9443 listener created in this layer.

Red: missing seed module, then six-test partial-file case failed; corrected explicit refusal. TLS tests failed with missing module. Final `Ran 134 tests in 2.040s` / `OK`; nine new tests cover dry-run, credential uniqueness/stability, seed contract, changed/partial/link refusal and TLS partial preservation. Actual OpenSSL chain/hostname/IP/key checks passed. Existing backend/frontend results remain from the preceding origin milestone; no application behavior changed here. Local review only. Startup import semantics verified against https://www.keycloak.org/server/importExport (existing realms skipped); actual Kubernetes import is pending.


## 2026-12-02 — K1 running workloads (recovery gate pending)

Guarded runner created17 owned resources: three immutable Secrets, two ConfigMaps, five ClusterIP Services, one PVC, one PostgreSQL StatefulSet, four Deployments and one initialization Job. All five workloads Ready; initialization succeeded. Actual database aggregate schema6/memberships5/organizations2. Fixed loopback port-forward started; system-trusted https://localhost:9443 readiness passed. No host routing/firewall/default context changed.

Browser: Northstar admin /me200, own tickets200, Cedar403; profile confirmation200, acceptance200/all7checks true, synthetic persistence ticket201. Cedar member /me200, own tickets200, Northstar403, admin onboarding403. Both logins had no alerts and local/session storage0. Kubernetes token at Compose401, Compose token at Kubernetes401; fresh original Compose Northstar login200/correct membership. Normal logout was exercised between Kubernetes users. Ports share the localhost cookie host; tested sequential switching, not independent simultaneous SSO sessions.

Tests: `Ran 155 tests in 2.193s` / `OK`. Backend87/frontend29 remain preceding origin verification, unchanged application source. Twelve manifests accepted by server dry-run before actual creation; runner also dry-runs each create/apply. Image import and repeated-build failures/fixes recorded in docs/troubleshooting/kubernetes-deployment.md. Reviewed actual onboarding screenshot in screenshot index. No exercise completion. Local review only.

K1 remains incomplete pending database backup/restore and pod-restart persistence, forward lifecycle recovery, final evidence/docs. Kubernetes network enforcement/RBAC/telemetry/operator/SAML parity remain later gates; do not infer these from Ready pods.


## 2026-12-02 — K1 recovery and Kustomize acceptance

K1 application deployment gate verified. Kustomize base/local overlay renders14 public resources; three immutable private Secrets are generated separately. Runner uses the overlay with recorded content-tagged images and performs server dry-run before mutations. Repeated actual deployment returned workloads_ready=true/resources17 and retained both database count vectors. Source/base agreement test prevents template drift. Root kustomization.yaml is a local-overlay facade; do not apply placeholder image tags directly.

Both database backups restored into new disposable databases with matching counts; archives retained privately. Resolve counts organizations2/tickets1/memberships5/onboarding1/audits3; Keycloak realms2/users6/clients14/credentials6. Successful disposable databases removed. First failed-copy target was verified empty and removed separately. All five workloads restarted and became Ready; PVC UID and both count vectors unchanged. Fresh Northstar login200, retained ticket200/count1, saved handoff200/version2/seven checks/exercise_credit=false.

Actual second web restart tested the revised forward recovery; trusted9443 readiness passed. Live listener inspection returned only127.0.0.1:9443; Compose OIDC ready true. Forward recovery probes a live recorded process, waits for stale kubectl exit, preserves old records/logs and starts a new fixed listener. It refuses to kill a still-running unresponsive process.

Final suite `Ran 165 tests in 1.787s` / `OK`. Backend87/frontend29/Linux10 remain preceding verified runs; their source unchanged by infrastructure packaging/recovery. No invented reruns. Actual aggregate evidence: docs/evidence/kubernetes-k1.json. Reviewed post-restart screenshot: screenshot index. Investigation includes multi-platform import, nondeterministic build index, Windows copy path, stale forward and Kustomize cycle/JSON stream issues. Local review only.

Limits: onehost/onenode; node1.37.0 patch gap; no enforced NetworkPolicy/Secret at-rest encryption; no clean-cluster reproduction; K2-K4 pending. Optional SAML/customer operator cluster extension remains later identity parity work. No learner exercises or production/HA claims. Next: Phase3 API keys, durable outbox, signed local webhooks/retries/dead letters; evolve K2-K4 alongside diagnostics/telemetry/delivery.


## 2026-12-02 save point — Phase3 draft, not deployed

User explicitly stopped work. Migration007/idempotent ticket creation/atomic outbox are implemented only in source and the disposable test database. Red11failed/87passed, then old cleanup FK failure1failed/97passed; final `98 passed, 1 warning in 9.68s`. Scripts `Ran 166 tests in 1.981s` / `OK`. Live Compose and Kubernetes remain schema6; no Phase3 live acceptance or screenshots claimed. Review and live backup/migration/restart/acceptance remain pending. STATE.md owns the exact restart point and stop instruction.


## 2026-12-02 — Phase3 idempotency/outbox live acceptance

Baseline98passed reproduced. Constraint regression2failed/100passed; migration008 fixes missing/null event fields. Final backend `102 passed, 1 warning in 12.42s`; scripts `Ran 166 tests in 2.022s` / `OK`. Existing warning unchanged. Actor-scoped snapshot reads and runtime deletion refusal verified. Frontend29/Linux10 remain prior runs, source unchanged.

Pre-migration Compose backup/restore counts matched. Existing counts3organizations/11tickets/49audits/7memberships preserved through007/008. API rebuilt/recreated, web restarted, OIDC ready true. Actual six concurrent POSTs201/one ticket; conflict409/unassigned403. API/web restart followed by same-key retry201/equal fields; six more retries201/one ID/equal fields. SQL schema8/events1/idempotency1/creationaudit1. One new synthetic ticket/audit/event/snapshot retained. Evidence phase3-idempotency.json and reviewed screenshot indexed. Kubernetes remains schema6/healthy9443; migration gate refuses newer API deployment. No API keys/webhook worker/receiver or exercise credit yet.


## 2026-12-02 — Phase3 scoped API-key backend

Test-first red12failed/102passed plus12 missing-table teardown errors. Initial implementation113passed with one docs-contract failure; final `116 passed, 1 warning in 15.41s`. Script suite `Ran 166 tests in 1.948s` / `OK`. Frontend29/Linux10 remain previous runs, unchanged source.

Backup retained, disposable restore counts matched. Migration009 and API/web recreation preserved3organizations/12tickets/50audits/7memberships before live acceptance. OIDC ready and trusted browser login200. Real key issue201, four concurrent ticketPOST201/oneID, read200, forbidden organization403, forged tenant403, list excludes key/hash, revoke204 then authentication401. One revoked fixture key and one synthetic ticket/event/snapshot retained, with key-created/key-revoked/ticket-created audits. See evidence/phase3-api-keys.json and troubleshooting/api-key-authorization.md. Local review only; no API-key UI screenshot or Kubernetes migration claimed.


## 2026-12-02 — API-key management UI

Initial missing component failed TypeScript compilation as expected. Component implementation then exposed the client204 parsing bug:1failed/33passed. Added empty-response handling; final `Test Files 5 passed (5)` / `Tests 34 passed (34)`. Test runner initially could not print Unicode through Windows cp1252; private result was retained and UTF-8 output configured.

Web rebuilt/recreated before live checks, OIDC ready. Actual administrator create/read-only1hour key, masked credential present, both browser stores empty, dismissal removed field, revoke refreshed status;2revoked fixture rows/no alerts. Initial browser probe syntax error occurred before UI actions; corrected probe passed. Full-page captures initially reflected a scrolled fixed sidebar; resetting scroll/focus before capture produced reviewed desktop/mobile images, no source change. Mobile viewport/document390/390. See screenshot index. Backend116/scripts166/Linux10 are preceding unchanged runs. No worker or Kubernetes parity claim.


## 2026-12-02 — no-send webhook protocol foundation

Initial collection failed with missing resolve.webhook_protocol before implementation. After implementing bounded v1 signing/verification and a fixed-target no-send plan: `135 passed, 1 warning in 13.91s`. No new dependency, database migration, secret generation, network send or live-service change in this slice. Prior frontend34/scripts166/Linux10 unchanged. Durable receiver/worker/replay/retry and live delivery remain pending.


## 2026-12-02 — durable delivery storage foundation

Initial tests failed collection because resolve.delivery_store did not exist. Added migration010 and transaction-bounded queue/receipt stores; first full run141passed. Added fifth-crash exhaustion and customer RLS/mutation tests; final `143 passed, 1 warning in 16.22s`. Scripts `Ran 166 tests in 3.062s` / `OK`. Test-only roles received explicit test credentials in resolve_test; live credentials were not created or changed. Migration010 exists only in source and the ephemeral test database. Live Compose remains schema9, Kubernetes6, no worker/receiver or sends.


## 2026-12-02 — receiver and explicit transport foundation

Initial missing receiver module failed test collection. First implementation1failed/152passed: Starlette Headers has no multi_items method. Replaced it with raw decoded header pairs, retaining duplicate detection;153passed. Added config tests before module (missing-module red), then strict bounded role/host/credential loader. Final `160 passed, 1 warning in 17.74s`. Receiver used real ephemeral receipt storage through an in-process HTTP client; transport HTTP connections were mocked. No external/local network sends, runtime credentials, live migrations or new running services. Scripts166/frontend34/Linux10 remain prior unchanged suites.


## 2026-12-02 — live private webhook delivery and recovery

Final backend `165 passed, 1 warning in 18.08s`; scripts `Ran 172 tests in 2.084s` / `OK`; frontend `Test Files 5 passed (5)` / `Tests 34 passed (34)`. Missing module/function reds, audit-test SQL placeholder, preview scope and resulting-state regressions are recorded in troubleshooting/webhook-runtime.md.

Backup/restore passed before migration010; preexisting3organizations/13tickets/55audits/7memberships preserved. Services initially healthy/no bindings/no subscriptions/deliveries/receipts.31previous secret/certificate files unchanged. Northstar explicitly enabled:2delivered/2receipts; duplicate200, tampered401, stale401. Project receiver stopped; synthetic ticket201, event became dead5/network_error. Scoped recovery and one audited retry delivered the same event. Disable/re-enable result states verified. Restarted worker+receiver healthy; SQL3delivered/3receipts/0dead/1enabled. Post-restart duplicate acknowledged; SQL10|3|3|0|1 for schema/delivered/receipts/dead/retry-audit. Existing31files still unchanged; OIDC ready. Web copy rebuilt/restarted. No learner exercise credit or external sends; Kubernetes6 unchanged.


## 2026-12-02 — tenant delivery status API/UI

Backend red2failed/165passed (missing route), then `167 passed, 1 warning in 19.66s`. Frontend missing-component compile red then `Test Files 6 passed (6)` / `Tests 37 passed (37)`. API/web rebuilt/recreated before browser validation; OIDC ready. Trusted Northstar login200; GETintegration200, enabledtrue,3delivered/latest3rows/0other states; forgedCedar403. Reviewed actual desktop/mobile captures indexed;390px document width390. Prior scripts172/Linux10 unchanged. No new data migration, credentials or writes in this UI acceptance.


## 2026-12-02 — Postman integration acceptance

Test-first3script errors, then full scripts `Ran 175 tests in 1.878s` / `OK`. Collection dry-run and pinnedCLI1.96.0 capability check passed without reading credentials. Direct browser-tool require/dynamic import attempts were unavailable; neither created a handoff or ran a collection. Switched to browser download/saveAs for the protected short-lived token handoff, then removed its extra project download copy.

Actual --integrations --oidc --run: passed=true,16requests/16assertions/0request errors/0failed assertions/0script errors. Summary checked_at2026-12-03T00:27:13.823312+00:00 and collection hash are preserved in evidence/phase3-postman.json. Both generated keys revoked; SQL4keys/4revoked/0active/4delivered/4receipts. Protected handoff and exact new download copy absent; temporary raw report directory removed. Existing postman-view/index.html is an older report view, preserved. Backend167/frontend37 unchanged. No learner credit or Kubernetes parity claim.


## 2026-12-02 Kubernetes schema10 rollout

Exact script result: `Ran 184 tests in 2.311s` / `OK`. Guarded rollout result: `{"core_rollout_ready":true,"schema":10,"original_counts_preserved":true,"original_initializer_preserved":true}`. Both backup restores passed; application counts `[2,1,5,1,3]`, identity `[2,6,14,6]`. Trusted gateway result `{"trusted_gateway_ready":true,"origin":"https://localhost:9443"}`. Real browser Northstar-admin membership200, integration200/disabled/all counts0, forged Cedar using X-Resolve-Tenant403. A mistaken X-Tenant-ID probe was ignored (200), not counted as tenant-isolation evidence.26protected files checked/0changed. New screenshot reviewed; no delivery or learner-exercise credit. See troubleshooting/kubernetes-integrations.md for rollout failures and retained recovery.


## 2026-12-02 Kubernetes integration acceptance

[Aggregate evidence](evidence/kubernetes-integrations.json): APIkeycreate201/ticket201/replay201same/conflict409/crossTenant403/restrictedRoute403/revoke204/revoked401. Private receiver duplicate200/wrong401/stale401, unchanged after service restart. Actual outage event8f153c2f-cca0-4fec-8276-f7cc06383d7d reacheddead/5/network_error; audited retry preserved its ID and delivered. Both owned webhook deployments restarted and ready. Final3tickets/1revokedkey/0active/2events/2delivered/2receipts/4operatoraudits. Northstar enabled; savedhandoff200, Composereadiness200 with trustedTLS.26protectedfiles/0changed. Full scripts `Ran 189 tests in 2.508s` / `OK`; backend167/frontend37 are prior unchanged runs. Actual screenshot reviewed. No learner credit.


## 2026-12-04 diagnostics

Full script suite: `Ran 206 tests in 6.121s` / `OK`. Four actual shell runs in [diagnostics-host evidence](evidence/diagnostics-host.json): PowerShell and Git Bash agree for compose/kubernetes, all exit1, DNS resolved/TCPconnection_refused/TLS+HTTPskipped. Local Docker API pipe absent and com.docker.service stopped; no engine startup authorized yet. Real isolated TLS/HTTP fixture positive/negative coverage passed.26protectedfiles checked/0changed. Browser capture returned local browser access unavailable; no screenshot taken. Independent read-only review found unknown PowerShell args and TLS reset misclassification; both reproduced/fixed/re-reviewed. Live positive acceptance remains pending; no learner exercise credit.


## 2026-12-05 approved engine startup and gateway recovery

[Actual four-run evidence](evidence/diagnostics-recovery.json): PowerShell and Git Bash, Compose8443 and Kubernetes9443, all exit0; DNS resolved/TCPconnected/TLSverified/HTTPready. Kubernetes ownership verify returned1Ready node/16Ready active pods; namespace/APIloopback/ownership true. Forward result: `{"trusted_gateway_ready":true,"origin":"https://localhost:9443"}`. Full scripts `Ran 208 tests in 7.652s` / `OK`.

Retained Compose: schema10,tickets15,keys4,active0,deliveries4,receipts4,dead0. Kubernetes: schema10,tickets3,keys1,active0,deliveries2,receipts2,dead0.26protected files checked/0changed. Prior unavailable results remain in diagnostics-host.json; they are historical. Screenshot is an actual browser rendering of these measurements, labeled as a verification report, not an app dashboard. No learner incident credit.


## 2026-12-05 isolated diagnostics live acceptance

Existing pinned Python3.12.16 image built; only new diagnostic target/network started. Script suite `Ran 217 tests in 9.672s` / `OK`; focused9testsOK. Reviewer identified incomplete runtime hardening validation; negative regression and correction were reviewed before acceptance.

Recorded17actual checks from12:52:21Z through12:54:00Z: baselineHTTP200; unavailable503/http_unhealthy, redirect302/redirect_refused, malformed/http_protocol_error, slow/timeout; each resetHTTP200; closed connection_refused; missing resolution_failed; internal API/receiver readiness and PostgreSQL/Redis TCP pass; both host gateways DNS/TCP/TLS/HTTP pass. Final targetresethealthy;26protectedfiles checked/0changed. No app data mutation, learner exercise credit, DB-auth or internal TLS claim. [Machine evidence](evidence/isolated-diagnostics.json). Screenshot is a browser-rendered evidence report, not a live monitoring dashboard.


## 2026-12-05 namespace diagnostic RBAC

Three project-owned authorization objects installed using guarded server dry-run then create; repeat apply preserved UIDs. Final unit suite `Ran 224 tests in 8.411s` / `OK`, focused7testsOK. Fresh review identified wrong can-i subresource argument syntax and insufficient Forbidden matching; both covered by failing regressions and fixed before live verification.

Actual7checks passed under service-account impersonation with all three expected groups: pod/service listallowed, secret listForbidden, default-namespace pod listForbidden, API deployment patchForbidden (serverdryrun), exec/portforward can-i no. Both trusted host gateways remainedready;26protectedfiles unchanged. No token issued, workload restarted or data mutated. [Evidence](evidence/kubernetes-diagnostic-rbac.json), [investigation](troubleshooting/diagnostic-rbac.md), screenshot index. Report screenshot is recorded evidence, not continuous monitoring.


## 2026-12-06 namespace resource and Pod Security admission

Baseline224tests in8.290s OK, bothgatewaysready. Newlayer final `Ran 234 tests in 9.007s` / `OK`; focused10testsOK. Fresh review identified namespace adoption/recreation gaps, incomplete currentpod privilege auditing and insufficient policy-specific error matching; failing regressions then corrections completed. First live privilegedfixture failedschema validation because privilegedtrue conflicted with allowPrivilegeEscalationfalse; verifier refused to count it. Corrected fixture after failing regression and reran acceptance.

Actual install/repeat used ownedquota and conditional namespacepatch.5serverdryrun checks: compliant admitted; privileged/root, hostNetwork and missingseccomp rejected by Restrictedv1.37;4CPUrequest rejected by lab-budget requests.cpu.9existingpods audited; allpodUIDs andquotaUID unchanged;26protectedfiles unchanged; trusted Compose/Kubernetes DNS/TCP/TLS/HTTPready. No fixture persisted, data changed or learner credit. [Evidence](evidence/kubernetes-namespace-policy.json), [investigation](troubleshooting/namespace-policy.md). Screenshot is an evidence report, not monitoring.


## 2026-12-06 request metrics and structured logs

Official prometheus-client0.26.0/hashpins built successfully. Test-first foundation plus review fixes; final backend175passed/1warning/22.47s, scripts236tests/7.583s/OK. Existing DBrollback remains tested. Allfour gateway sourceconfigs denyinternalmetrics; Kustomizecontract agrees. ComposeAPI/web rebuilt/recreated and OIDCreadiness verified.

Liveinternal Prometheus parser saw exact counterdeltas auth-config2xx+3,tickets4xx+2,unmatched4xx+1. Threepublicinternalpaths returned404. ActualRedisoutage produced503 and5xxmetric/JSONlog; resetrestored200. First acceptance recoverypreview failed due Compose stoppeddependency simulation; immediately restoredRedis, movedpreview before injection and reran successfully.42JSONrecords checked,6responseIDs matched,syntheticcredentialcanaries absent. APIlogrotation5MiB/3files.26protectedfiles unchanged,bothtrustedgatewaysready; ephemeralpostgres-test stopped. [Evidence](evidence/request-telemetry.json), [investigation](troubleshooting/request-telemetry.md). No Kubernetes telemetry, centralmonitoring, tracing or learnercredit claim yet.


## 2026-12-06 private Prometheus/Grafana

Actual script output: `Ran 248 tests in 8.898s` / `OK`. Pinned image pulls and promtool config/rules validation passed. Live evidence: [metrics-stack.json](evidence/metrics-stack.json). Grafana trusted HTTPS healthy; anonymous dashboard401; authenticated provisioned dashboard and API scrape1. Stopping API fired ResolveAPIDown; guaranteed API/web recovery cleared it. Restart of monitoring retained exactly13 historical samples including0/1.2 monitoring credentials and26 original protected files unchanged. Both8443/9443 TLS/readiness checks passed. Real browser login/dashboard captured and visually reviewed: [Grafana](screenshots/2026-12-06_grafana-live.png). Error panel had no matching series; do not infer measured zero errors. Runtime flags reported3d/1GiB; no elapsed-retention/pressure claim. No learner exercise credit.


## 2026-12-06 OTel instrumentation source

Rebuilt pinned Python3.12.16 backend test image and ran the full suite against isolated PostgreSQL: `184 passed, 2 warnings in 20.73s`. The API/database parentage test ran without skipping. Host focused tests previously reported16passed/1skipped because the host had no test database; the container run resolves that gap. Scripts: `Ran 248 tests in 8.362s` / `OK`. [Evidence](evidence/otel-instrumentation.json) distinguishes actual SDK/database tests from unimplemented live collector validation. Fresh review found raw SDK diagnostic echo; two red canary regressions preceded transport sanitization. All26existingprotectedfiles unchanged, bothgatewaysready; ephemeral test database stopped. No UI change or screenshot claim. Existing production API/monitoring remain on their prior runtime builds; no live tracing or learner credit claimed.
