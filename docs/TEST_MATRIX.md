# Verification and test coverage matrix

This connects operational/security claims to **tests that exist**, what they actually assert, and gaps still to close. The latest executed result remains in [VERIFICATION.md](VERIFICATION.md); this matrix is not itself a test run. [OPERATIONS.md](OPERATIONS.md) supplies diagnostic commands and [SECURITY.md](SECURITY.md) explains control limits.

## Run the general verification

The additional [Linux layer](LINUX_OPERATIONS.md) has ten unittest methods in `linux/test_linux.py`: no-network dry-run, invalid arguments, capability probe, successful seven-check report, DNS failure continuation, TCP failure, HTTP redirects/unavailable status, HTTP client failure, permission dry-run and actual non-root deny/repair/cleanup. Network clients are mocked in these tests; live probes are separate. ShellCheck runs during the image build and can be rerun using the Linux guide. The 25-case core inventory below is unchanged; the Linux suite adds 10 methods for an initial total of 35 automated cases/methods, excluding parameter subtest counting and live checks.

```powershell
Set-Location D:\FDE\Project-Resolve
python scripts/lab.py test
python -m unittest discover -s scripts -p test_safety.py
python scripts/smoke.py --restart
```

The first command builds containers and writes to the isolated ephemeral test database. The smoke command writes a synthetic live ticket and restarts the project API; schedule it around a demonstration. Never use `python -O` for the smoke script: it relies on Python assertions. Host Node is below the pinned jsdom support range; container results are authoritative. No automated CI execution is configured yet.

Initial core inventory (historical): 15 backend cases (12 functions, one expanded into four parameter cases), 8 frontend cases, 2 lifecycle/logging cases = **25 automated cases**. The smoke helper separately performs 7 live assertions, or 8 with restart. Assertions, test cases and coverage percentage are different measures; no coverage percentage or successful exercise count is claimed.

## Backend — real PostgreSQL/Redis integration

Source: [backend/tests/test_api.py](../backend/tests/test_api.py). Requests use FastAPI TestClient; database and Redis dependencies run as real containers. These tests do not pass through NGINX or an actual browser.

| Test function | Layer / control | Assertion and expected outcome | Scope limit |
|---|---|---|---|
| `test_auth_required` | API authentication | Missing/wrong bearer returns 401 | Does not test SSO, expiry, MFA or rate limits |
| `test_header_cannot_change_membership` | Tenant identity | Valid Northstar token plus Cedar header still resolves Northstar | A specific spoofing path, not an exhaustive authorization audit |
| `test_ticket_roundtrip_and_tenant_isolation` | Business/API/DB | Create/read/update own ticket; other tenant cannot list/read/PATCH it | Does not prove every future resource is isolated |
| `test_invalid_ticket_rejected` (4 cases) | Input validation | Blank/oversized title, invalid severity and extra tenant field return 422 | No fuzzing/property suite; not every size boundary covered |
| `test_bad_status_and_id_rejected` | Input validation | Invalid status and non-UUID ID return 422 | Not a general injection/encoding test |
| `test_persistence_across_app_instances` | Application persistence | New application instance can read prior ticket | Not a PostgreSQL restart or backup restore |
| `test_runtime_role_rls_without_context` | Database authorization | Runtime not superuser/BYPASSRLS; no context sees no rows; Cedar context cannot read Northstar row or insert Northstar data | Does not simulate compromised app credentials choosing another valid context |
| `test_health_and_readiness` | Process/dependencies | Live/ready succeed; API/PostgreSQL/Redis status and timestamp present | Availability only; Redis business semantics not implemented |
| `test_readiness_failure_is_honest` | Failure reporting | Mocked DB ping false yields ready 503 while live stays 200 | A response-contract test, **not a real database outage injection**; Redis failure path not directly tested |
| `test_bootstrap_off_and_weak_tokens_fail` | Secure configuration | Disabled mode denies token; weak token rejected at configuration load | Distinct-token validation exists but no dedicated equal-token regression yet |
| `test_api_docs_match_routes` | Documentation contract | Every supported OpenAPI operation appears in API.md | One-way check; does not reject extra stale documentation rows |
| `test_interactive_docs_not_advertised_until_self_hosted` | Browser/API boundary | `/docs` and `/redoc` 404; OpenAPI JSON 200 | Does not assert live NGINX security headers |

## Frontend — jsdom behavior and client boundaries

Sources: [App.test.tsx](../frontend/src/App.test.tsx), [api.test.ts](../frontend/src/api.test.ts). These are React/jsdom tests. Mocked network failures are labeled below; they do not prove the real network path.

| Exact test name | What it verifies | Scope limit |
|---|---|---|
| `dialog closes with escape and returns focus` | Escape closes the dialog and restores opener focus | Not a full keyboard/screen-reader/accessibility audit |
| `demo is explicit and never claims completed exercises` | Demo label and no-verified-runs text | Does not verify all future dashboard widgets |
| `ticket search and creation work in demo` | In-memory fixture create and search/no-results state | Not real database persistence |
| `live errors do not silently become demo data` | Mocked fetch rejection produces error and removes fixture ticket | Not a physical network outage |
| `successful creation is acknowledged even if the following refresh fails` | Mock POST succeeds, refresh fails; creation acknowledged and stale readings removed | Does not implement server-side POST idempotency or retry safety after ambiguous transport failure |
| `bootstrap tokens cannot be sent to external origins` | Cross-origin constructor rejected | Initial destination validation, not an audit of every possible redirect or browser extension |
| `reject credential-bearing or ambiguous API URLs` | Userinfo/query/path-bearing URL rejected | Selected malformed URL examples |
| `Pages demo cannot send a bootstrap token to its hosting origin` | Public Pages origin cannot construct live bootstrap client | Does not create a private remote-access solution |

## Lifecycle and gateway safety

Source: [scripts/test_safety.py](../scripts/test_safety.py).

| Test | Assertion | Scope limit |
|---|---|---|
| `test_compose_project_cannot_be_overridden` | Mocked command includes explicit `--project-name project-resolve` despite hostile inherited project name | No real unrelated container is touched; not a complete environment-variable audit |
| `test_gateway_logs_exclude_request_query_and_referrer` | Config uses named safe access format and excludes specified sensitive variables | Static access-format check, not proof that error/dependency logs never contain sensitive data |

## Live verification — NGINX through database

Source: [scripts/smoke.py](../scripts/smoke.py). It reads token values from local `.env` without printing them, issues real HTTP requests through ingress, and retains the generated synthetic ticket.

| Check | Expected result |
|---|---|
| Readiness | HTTP 200 |
| Unauthenticated ticket list | HTTP 401 |
| Northstar ticket creation | HTTP 201 |
| Cedar reads Northstar ticket | HTTP 404 |
| Cedar updates Northstar ticket | HTTP 404 |
| Northstar updates ticket | `investigating` |
| Optional API restart and reread | Persisted status remains `investigating` |
| Final owner update | `resolved` |

This is the general operational acceptance check. It does not restart PostgreSQL, restore a backup, test browser login, validate an incident repair or award a competency. Retained smoke tickets are clearly synthetic.

## Evidence-backed manual checks

- [Operations H2/H3/H5/H7/H8](OPERATIONS.md): published ports, HTTP readiness/headers, NGINX syntax, non-root/read-only runtime, database role/policy metadata and Redis PING.
- Browser demo create/update was exercised; Pages-style base-path navigation/refresh and desktop/mobile layout were inspected. See [screenshots](screenshots/INDEX.md). These are recorded manual checks, not a committed end-to-end browser suite.
- Recovery plus smoke was run. Restart persistence is not disaster recovery.

## Next tests to build, by priority

These are **planned**, not included in the 25-case count.

| Priority / layer | Test to add | Passing evidence |
|---|---|---|
| P1 — identity | Equal bootstrap tokens; missing secret; unknown role/membership after Keycloak integration | Fail-closed behavior; no secret in response/log |
| P1 — monitoring | Real scoped Redis/database outage and return to service, only after dry-run adapter coverage | Readiness transitions healthy → degraded → healthy; live response remains truthful; recovery preserves data |
| P1 — audit/data | Mutation + audit atomic rollback; audit role denied UPDATE/DELETE; cross-tenant audit reads | Atomic outcomes and restricted role SQL assertions |
| P1 — ingress | HTTP header contract, 16 KiB body rejection, query-string leak probe and timeout behavior through NGINX | Expected status/headers; reviewed log evidence; include error log behavior |
| P1 — recovery | PostgreSQL restart persistence and isolated backup restore into another project-owned database | Row integrity and tenant policy checks after restore; documented RPO/RTO based on actual measurements |
| P1 — transaction safety | POST idempotency and timeout-after-commit ambiguity | Retried request produces one durable ticket/effect |
| P2 — containers | Automated effective port/user/read-only/no-socket assertions; bounded log rotation | Actual runtime configuration matches policy |
| P2 — browser | Committed real-browser live workflow, keyboard focus trap, narrow viewport, offline mode and hash back/refresh | Reproducible browser test run plus screenshots |
| P2 — supply chain | CI secret/dependency/image scans and lock/digest consistency check | Retained reports; explicit handling of findings; no unsupported “zero vulnerabilities” claim |
| With each future phase | SSO/SAML, webhook signatures/replay, telemetry correlation, fault recovery | Add the test and layer/security rows before marking the capability delivered |

For every new feature/fix: write the behavior test, observe its failure, implement the smallest correction, observe the pass, and run the full relevant suite. Save exact results with the commit and environment. An intentionally failed test during development is regression evidence, not an unresolved production incident.


## Organization configuration milestone

Current total: **52 automated cases/methods**: 28 backend, 12 frontend, 2 safety, 10 Linux. Live checks are separate. Backend additions in test_api.py:

| Test | Evidence and limit |
|---|---|
| `test_organization_requires_auth` | GET/PUT require bootstrap authentication |
| `test_organization_update_isolated_persistent_and_audited` | Spoofed header cannot select Cedar; exact audit-count increase; profile survives app instance replacement; configured default and explicit severity override |
| `test_organization_stale_write_conflicts_without_audit` | 409 on old version; unchanged profile and audit count; sequential stale-write test, not a concurrency load test |
| `test_organization_invalid_input` (8 cases) | Blank/oversized name, unsupported enums, extra tenant field, invalid/boolean/string version rejected |
| `test_organization_rls_and_privileges` | No context hides rows; Cedar cannot read/update Northstar; identity-column update denied |
| `test_organization_audit_failure_rolls_back` | Injected audit exception yields 503 and rolls back the real PostgreSQL update; not a physical DB outage |

Frontend additions: `organization demo save updates workspace and default ticket severity`; `live organization conflict keeps draft and does not claim saved`; `live organization save uses server version and updates workspace` (also disconnect clears success); `connecting live clears demo configuration success`. Live HTTP is mocked in these four tests. Recorded browser checks and real live migration/restart verification are in VERIFICATION.md.

Organization audit rollback is now tested. Ticket-specific audit rollback and audit UPDATE/DELETE privilege denial remain future tests in the earlier backlog. The numbering above supersedes older inventory counts without changing historical run evidence.

## Postman runner and acceptance

`scripts/test_postman.py` has 11 tests: local request/assertion inventory, external target/script guard, empty committed credentials, child environment filtering, safe command flags, aggregate-only reports, failure/missing-count rejection, side-effect-free dry run, exception cleanup, preservation of preexisting files and stale-summary invalidation. Run with the two existing safety tests using `python -m unittest discover -s scripts -p 'test_*.py'`.

The real collection has 14 named assertions covering the flows listed in [POSTMAN.md](POSTMAN.md); the independent intentional-failure probe verifies CLI nonzero behavior. These supplement prior backend/frontend/Linux suites, which were not rerun for this tooling-only milestone. No OIDC, TLS, load, webhook or penetration-test coverage is implied.

## TLS foundation

`scripts/test_tls.py` adds 13 tests: side-effect-free default; existing and partial material preservation; certificate SAN/chain/key checks; wrong hostname and mismatched key rejection; resolved-path containment; Compose scope/leaf mounts; occupied-port refusal; modern protocol/safe logging; remote Docker override filtering; Windows ACL version gate; replaced-directory cleanup preservation. They generate only disposable certificates under ignored artifacts. The combined scripts suite now has 26 tests (13 TLS, 11 Postman, 2 safety).

`python scripts/tls.py verify --run` separately validates real TLS, two HTTPS health endpoints and wrong-hostname/untrusted-CA rejection. Earlier runtime inspection checked mounts/ports, three private-path probes and disable/re-enable recovery. These are not browser trust, OIDC or learner exercise tests. Backend/frontend/Linux counts remain 28/12/10 from the recorded TLS baseline. See [verification](VERIFICATION.md).

## Keycloak foundation

`scripts/test_identity.py` has ten tests: no-side-effect default; complete/partial credential preservation; linked-path rejection; local Compose/filtered environment; private digest-pinned service; startup stop on backup failure; sanitized failed subprocess output; realm/client policy; inherited DB-role rejection; existing configuration drift rejection. Full scripts total 36 (10 identity + 13 TLS + 11 Postman + 2 safety).

Real operator checks separately prove database ownership/restricted flags, application dump/restore row counts, repeat realm/client provisioning, exact issuer, RS256 JWKS and identity restart persistence. Backend 28, frontend 12 and Linux 10 passed on this increment. No browser sign-in, JWT signature/claims, tenant membership, OIDC API cutover or identity-database restore is tested yet. [Executed results](VERIFICATION.md).


## Identity integration increment

Executed: 58 backend cases (JWT negatives/cache/rotation, membership isolation/revocation, role denials, support audit failure, explicit auth mode, claim-bypass regression, public auth-config, existing API contract); 18 frontend cases (PKCE session behavior, refresh/logout, stale discovery, role controls and existing workflows); 44 script cases (gateway/fixture/dry-run preservation and test credential isolation included); 10 Linux cases. Exact commands/results are in [verification](VERIFICATION.md).

Real checks: repeated synthetic provisioning without password rotation, both databases' backup/restore count checks, migrated/restarted API, rebuilt/restarted web, TLS positive/negative probes and allowlisted gateway checks. Mocked OIDC application tests are not real browser acceptance. Pending: trusted-browser login/logout/token expiry, real-token API/tenant/role checks, auth cutover/recovery and administrator retirement.


Transition increment adds nine script cases: dry-run isolation, trust/backup failure gates, ordered backup/recreation, no automatic fallback, explicit recovery independence, exclusive overlay/fixed redirect, identity-independent recovery proxy, and legacy recreation denial. Real checks include trust-negative refusal with unchanged API/web IDs and retained material hashes, both overlay configurations, OIDC NGINX syntax, disposable mode persistence, and recovery proxy validation while Keycloak was stopped then restarted. Successful OIDC transition and browser acceptance remain pending.


Latest OIDC acceptance: 55 scripts, 58 backend, 19 frontend, 10 Linux; exact results in VERIFICATION.md. Real trusted browser login (admin/member/support/instructor), POST logout and fresh-login requirement, role/forged-tenant denials, support audit persistence, membership revoke/restore, expired-token 401, cold-cache identity outage readiness 503 with liveness 200 and restored OIDC readiness all executed. Signing-key rotation and the remaining 2A gates remain pending.


Operator retirement: 65 script cases pass, including protected credential preservation/fresh setup, inactive-versus-active login selection, no fallback, service-only grant contract, kc-admin-api scope retry, read-only refusal, post-disable reconciliation and bootstrap environment clearing. Real setup/repeat, scoped access, old-credential rejection and post-retirement verify executed; exact results in VERIFICATION.md.

## Redirect negative layer

`scripts/test_identity_redirects.py`: five tests cover a mandatory valid login baseline, network-free dry run, refusal of successful/server-error/external redirect results, exact local PKCE-error callback checks, and all six request variants. `python scripts/identity_redirects.py --run` checks the deployed gateway and identity server using system trust.

## Retained key rotation

`scripts/test_key_rotation.py` has11 cases covering conflicting provider refusal, priority-only preservation, bounds, explicit reset, original-key presence, unowned fixture rejection, regeneration detection, network-free dry runs, supported config fields, missing/conflicting recovery metadata, and partial-prepare reconciliation with unrelated attribute preservation. Live browser/API old/new-token acceptance and reset are recorded separately; unit fakes do not prove Keycloak field normalization.

## OIDC smoke/Postman tooling

`scripts/test_oidc_tooling.py` has9 cases: consume/delete, malformed inputs, bootstrap refusal, verified-CA command, membership/identity assertions, dry-run containment, wrong-role preflight before writes, failed-preflight cleanup, and cleanup failure exit. Existing Postman tests cover reporting suppression/count filtering and temporary files. Real collection and restart smoke test browser-issued tokens.

Frontend topology regression checks HTTPS8443 labels and absence of the old8088 label. Live member create/denied update and support authorized update/audit complement the parameterized backend role tests; exact evidence is in VERIFICATION.md.

`scripts/test_fresh_setup.py`: new environments leave bootstrap disabled and generate adequate-length secrets; existing .env preserved byte-for-byte. Tests use disposable directories and never read live secrets.

## Onboarding server tests

backend/tests/test_onboarding.py produces9 cases: member/support denial, admin roundtrip and stale acceptance/tenant isolation/audit, failed Redis check, strict bodies/stale writes, direct DB RLS and non-null acceptance constraint, rollback on audit failure, current-version confirmation requirement, and anonymous/bootstrap denial. Existing docs-as-contract test covers all four endpoints. Full backend67 tests.

## Onboarding wizard coverage

frontend/src/OnboardingPanel.test.tsx has6 cases: demo separation, confirmation/acceptance/handoff progression, failed checks withholding handoff, loading not claiming confirmation, stale workspace response isolation, and pending requests not claiming failure. Full frontend26 tests. Live Northstar/Cedar flows, stale settings invalidation, API restart persistence, Redis failure/recovery and390px width check executed.

## SAML foundation

Script suite covers mutation-free default dry-run, stable setup/partial material refusal, newline credential refusal, signed exact SAML seed, explicit project overlay, and bounded exact metadata validation. Live checks cover initial/repeated start, retained secondary-database backup/restore, canonical metadata and restart persistence. Browser broker login, route denials and certificate mismatch/reset remain next-layer gates. App/frontend/Linux sources are unchanged by this foundation.

## SAML integration

Script cases cover signed exact broker contract, config drift refusal, exact federated-account link, certificate mismatch/reset and partial recovery refusal, fixed logout patch/preservation, every mutating command's default dry-run, and recovery restart on bootstrap failure. Live acceptance covers trusted gateway metadata/11 denials; regular OIDC while optional IdP stopped; actual Cedar SAML login and Northstar403; wrong trusted certificate causing invalid-signature400/no app token; reset/login; logout repair and temporary-client retirement. See VERIFICATION for exact executed results and remaining limits. No learner exercise credit.

## Dynamic tenant prerequisite

Actual PostgreSQL/API tests cover third-tenant ticket creation/profile/onboarding, Northstar denial, direct RLS isolation, unknown-ticket-tenant foreign-key rejection, invalid slugs and denied runtime organization insert. Full backend74 tests passed; exact output and retained migration evidence in VERIFICATION. No UI changed in this layer.

## Customer operator

Real PostgreSQL tests cover request validation, immutable provisioning identity, preservation of later profile edits, exactly-once creation audits, membership disable/restore audit/no-op, refusal to adopt unmanaged organizations, audit-failure rollback and runtime ledger denial. Script tests cover all default dry-runs, stable protected manifests, changed request/path refusal and identity-only partial-failure retry without password reset. Live Harbor login/onboarding/ticket/isolation/revoke/restore/repeat checks and existing-tenant logins are in VERIFICATION.

## Kubernetes tooling

Tests cover no-side-effect default dry-run, stable verified download, existing mismatch refusal, wrong-download checksum refusal, unknown path/tool rejection, inherited remote daemon/context/proxy filtering and execution refusal for unverified binaries. Actual checksum/version checks run for installed project-local kind/kubectl. Cluster readiness/isolation/persistence remain separate K0 gates.

## Kubernetes K0 cluster

Script regressions cover dry-run no contact, strict local kubeconfig and embedded credentials, denial of plugins/proxies/insecure TLS/foreign contexts, node/container/image/network/public-port mismatch, CA mismatch before API contact, and preservation/refusal when partial creation sees a replaced namespace identity. Actual cluster creation/readiness/namespace/loopback/resource/default-kubeconfig checks and owned restart/Compose noninterference are recorded in VERIFICATION. No K1 app deployment, NetworkPolicy, learner exercise or backup-restore claim.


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


## Phase3 API-key backend

Backend116passed: creation/one-time disclosure/hash-only persistence, metadata filtering, read/write scopes, idempotent concurrent creation (existing outbox tests), route restriction, tenant isolation, ambiguity rejection, expiry/revocation, administrator-only management, invalid inputs,20-active-key cap, replacement after revoke, tampered-secret rejection, RLS and immutable runtime columns. Script166testsOK. Real browser acceptance: issue201, four create201/one ticket, read200, route/tenant403, metadata-only list, revoke204 then401. See evidence/phase3-api-keys.json. UI, worker and Kubernetes parity remain pending.


API-key UI: frontend34passed including demo denial, create/one-time dismissal/revoke, safe creation failures, stale-workspace response suppression and204-empty-response handling. Actual trusted browser created a read-only1hour key, confirmed masked nonempty value and empty local/session storage, dismissed then revoked with no alerts. Desktop/mobile captures reviewed;390px document width390/no horizontal overflow.


Webhook protocol foundation:19 additional cases cover valid exact-byte signing, modified body/event/time/signature, stale/future timestamps, wrong secrets, duplicate/missing headers, malformed/extra payload fields, oversized/duplicate-key JSON, no-send planning and arbitrary target refusal. Backend135passed; no live webhook delivery claim.


Durable delivery storage:8 real PostgreSQL cases verify concurrent claims, discovery deduplication, durable acknowledgment, stale lease rejection/recovery, bounded backoff/dead letters, disabled subscriptions, concurrent receiver deduplication/changed-body conflicts, service-role access denial, fifth crashed attempt exhaustion, and tenant-scoped read-only metadata. Backend143passed; scripts166testsOK. Only ephemeral schema10 migrated; no live delivery asserted.


Receiver/transport/config: backend160passed. Tests cover real-DB receiver201/duplicate200/conflict409, invalid/duplicate signature401, oversized413, wrong media415, unknown tenant refusal without receipt access, no-send defaults without database/network calls, fixed-host requests/no redirect following or response-body reads, sanitized timeouts, missing-signing-capability refusal before claims, one-claim outcome persistence and invalid/oversized/wrong-role/external-database config refusal. No actual HTTP webhook network delivery yet.


## Current webhook runtime acceptance

Backend165passed/scripts172testsOK/frontend34passed. Actual private HTTP delivery2events/2receipts; duplicate200/no new receipt, wrong signature401, stale401. Receiver outage plus new ticket produced dead after5claims. Audited retry preserved event ID and delivered after receiver recovery. Both services restarted healthy;3deliveries/3receipts/0dead persisted; duplicate after restart did not increment receipts.31existing secret/certificate files unchanged. See evidence/phase3-webhooks.json and troubleshooting/webhook-runtime.md. This does not complete Postman, Kubernetes parity or learner incident gates.


Delivery status API/UI: backend167passed, frontend37passed. API tests cover admin access, tenant isolation, member denial, API-key denial and metadata-only response; docs-as-contract includes the endpoint. UI tests cover measured rendering, failed refresh clearing and late-workspace response suppression. Actual API200, enabledtrue,3delivered/3rows/other states0, forgedCedar403; desktop/mobile captures reviewed,390px no overflow.


Postman integrations:3new script cases first failed (missing collection/profile/count support); full scripts `Ran 175 tests in 1.878s` / `OK`. Actual pinnedCLI1.96.0 integration profile:16requests,16assertions,zero request/assertion/script errors. SQL4keys/4revoked/0active/4deliveries/4receipts. Backend167/frontend37/Linux10 remain prior runs.


## Kubernetes schema10 rollout

Scripts `Ran 184 tests in 2.311s` / `OK`: stable/partial secret refusal, exact migration history gate, original initializer ownership/success, resource allowlist/security, regular read-only file mounts, conditional image patch, unknown owner/UID/image/config refusal, omitted false readOnly default. Live: schema10; original application counts2/1/5/1/3 preserved; Keycloak restored counts2/6/14/6; core and private deployments ready; trusted9443 login200/integration200/forgedCedar403.26protected files unchanged. Delivery/subscription/retry tests have not yet run in Kubernetes.


## Kubernetes integration acceptance

Scripts189testsOK: dry-default/no cluster access, malformed scope/action rejection, read-only previews/status, atomic scoped audit/retry SQL and metadata parsing. Real PostgreSQL execution verified enable/repeat-no-change/disable/enable and retry with4audit transitions. Real browser/API scoped key lifecycle and idempotency passed; actual receiver signature/replay checks and five-failure outage/recovery passed; both services restarted ready,2deliveries/2receipts persisted. Saved handoff200; Compose readiness200. See evidence/kubernetes-integrations.json. This is implementation acceptance, not completion of learner incidents or the whole project.


## Structured host diagnostics

17new tests plus existing189: `Ran 206 tests in 6.121s` / `OK`. Covers dry/no-I/O, injection/unknown arguments, unsafe/failed DNS, IPv6-only refusal, TCPrefusal/timeout, CA versus TLS failure, real trusted/untrusted TLS, HTTP200/302/503, no credential headers/body exposure, malformed HTTP/timeouts, deadline sanitization and invalid worker JSON. Actual PowerShell/Git Bash four-run classifications match for retained gateways, but all exit1 because listeners are absent with Docker stopped. Real ephemeral fixture positives are separate from live deployment validation. Backend167/frontend37/Linux10 remain prior unchanged runs; not rerun with engine unavailable.


## December5 live diagnostic recovery

PID-reuse regression first failed with Recorded process still running; after executable check,8forward tests passed, including access-denied refusal. Native self-process executable lookup matched sys.executable. Full `Ran 208 tests in 7.652s` / `OK`. Both PowerShell and Git Bash pass four actual layers on both live gateways, exit0. Kubernetes1Ready node/16active pods, system-trusted9443ready. Schema10 and retained ticket/delivery/receipt counts verified separately;26protected files unchanged. No frontend/backend changes or fresh customer workflow claim.


## Isolated diagnostics verification

`scripts/test_isolated_diagnostics.py`:9tests covering no-I/O defaults, profile allowlists, unsafe DNS refusal, mode validation, real HTTP modes/liveness/reset, network ownership, worker timeout, manifest containment and runtime hardening drift. Test-first missing-module failure preceded implementation; the additional runtime-hardening regression failed before its fix. Full scripts suite: `Ran 217 tests in 9.672s` / `OK`.

Live evidence:17records, including baseline, four faults and each reset, closed TCP, missing DNS, four internal targets and both HTTPS gateways. Expected negative results are successful acceptance cases, not healthy probes. All26protectedfiles unchanged; target resethealthy. Backend167/frontend37/Linux10 are preceding runs, unchanged by this layer and not rerun. See evidence/isolated-diagnostics.json and troubleshooting/isolated-diagnostics.md.


## Kubernetes diagnostic RBAC

Seven new unit tests cover exact manifests, privileged drift, unknown UID refusal, no-I/O default, identity/resource/verb/namespace denial matching, fixed subresource/server-dry-run commands and transport-error failure. Initial missing module failed before implementation. Review regressions then failed1/error1 before correction. Final `Ran 224 tests in 8.411s` / `OK`; focused7testsOK. Backend/frontend/Linux remain the previously recorded runs.

Actual install and repeat retained all resource UIDs. Seven live cases passed:2allowed reads,3explicitForbidden requests,2no subresource authorization checks. Both gateways ready and26protectedfiles unchanged. Evidence: evidence/kubernetes-diagnostic-rbac.json. No independent learner exercise or full K2 completion credit.


## Namespace policy tests

Ten new tests cover exactquota/scope/drift, pinned namespace contract, existingpod security and alternate privilege paths, noIO preview, ownership/recreation refusal, server-warning refusal, precise policy denial matching and serverdryrun-only fixtures. Initial missing module failure; review regressions2failures/2errors before fixes; live fixture schema regression1failure before correction. Final `Ran 234 tests in 9.007s` / `OK`, focused10testsOK.

Live5admissioncases passed (oneaccepted/fourpolicyrejections),9existingpods audited, unchangedpod/quotaUIDs,26protectedfiles unchanged, bothgatewaysready. Backend167/frontend37/Linux10 remain preceding runs, not rerun for this infrastructure change. Actual evidence and troubleshooting record are linked from VERIFICATION.md.


## Request telemetry

Eight backendtests: independentregistry, counter/histogrambuckets,200concurrentupdates,500arbitraryinput labelcollapse, actual401/404/canary-safe logs/generatedIDs, generic500, successfulscrape exclusion, readiness503 and failedscrape telemetry. Two scriptchecks cover everynginxconfig and APIlogrotation. Initial missingmodule/gatewayrule tests failed before implementation. Review regressions caught omittedidentitygateway and failedscrape exclusion; fixed. Existingoutboxrollback test updated from raisedexception to generic500 while retaining realDBzero-ticket assertion; Kustomizecontract regenerated after failure.

Final backend `175 passed, 1 warning in 22.47s`; scripts `Ran 236 tests in 7.583s` / `OK`. Existing httpx/Starlette deprecationwarning unchanged. Frontend37/Linux10 priorruns (sourcesunchanged). ActualCompose rebuild/restart, sixcounterincrements(3/2/1),3public404s, Redisoutage503/reset200,42JSONrecords/6correlatedIDs/canariesabsent, boundedlogconfig,26protectedfiles unchanged,bothgatewaysready. See evidence/request-telemetry.json. Kubernetes telemetry rollout stillpending.


## Private monitoring — 2026-12-06

Script suite: `Ran 248 tests in 8.898s` / `OK` (12 monitoring tests). Covers dry default, stable/partial credentials, fixed request boundaries, runtime ownership/publication, OIDC preservation, scrape redirects and bounded history. Red regressions preceded fixes. Actual promtool config/rules check passed. Live tests: HTTPS health, anonymous401, provisioned dashboard and up1; API stop alert firing/reset clearing; monitoring restart preserving13 historical samples and2 credentials;26 original protected files unchanged, both gateways ready. Browser login/dashboard and screenshot reviewed. Backend175/frontend37/Linux10 are previous runs, not repeated for this infrastructure-only layer. Retention expiry/pressure and Kubernetes parity remain pending.


## OTel source instrumentation — 2026-12-06

`184 passed, 2 warnings in 20.73s` in rebuilt backend container, including real isolated-PostgreSQL child span under API request; no skips. Nine new cases cover safe SDK logs/spans, concurrent roots, ignored client trace/baggage, fixed destinations/redirects, disabled mode, environment injection, exporter failure and sanitized SDK diagnostics. Initial missing module and two raw-diagnostic regressions failed before fixes. Full scripts: `Ran 248 tests in 8.362s` / `OK`. Both existing gateways ready and26protectedfiles unchanged. No live OTLP delivery, worker/receiver propagation or retention claim; those remain Phase5 acceptance work.
