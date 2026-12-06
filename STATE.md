# Project Resolve — authoritative session state

## Restart Point

**Full-auto authorization - 2026-12-02:** Continue project implementation, testing, documentation and sequential feature-branch commits/pushes. Preserve secrets, certificates, volumes and application data. Project AGENTS.md owns durable safety rules.

Coordination: **Working through observability (2026-12-06).** Metrics d5d21d5 pushed/remote verified. Explicit API/database OTel instrumentation now passes184backend/248script tests; disabled by default and not yet deployed. Preserve existing data, secrets and certificates.

**Next:** Save/push verified source instrumentation; deploy private collector/Loki/Tempo with real export/query/error/restart/retention evidence, then durable worker/receiver and proxy correlation. Existing monitoring operator must preserve its API environment/network guards during explicit rollout. Kubernetes telemetry parity, remaining K2 CNI/operational faults, incident simulator, customer scenarios and release gates remain. Create the PDF user/functions guide only after final verification. Goal active; no full completion claim.


Live auth is **oidc**. Approved CurrentUser CA import completed; normal system trust and HTTPS browser navigation pass. Canonical origin https://localhost:8443; HTTP8088 redirects to that fixed root. Existing .env, certificates, identity passwords, database volumes and app rows preserved. Original six fixture identities remain with completed synthetic profiles; additional federated Cedar and operator-provisioned Harbor identities are documented below. Support audit records were added intentionally. Cedar membership revoke/restore check restored its original active state.

Latest suites: scripts `Ran 248 tests in 8.362s` / `OK`; backend `184 passed, 2 warnings in 20.73s`; frontend `Tests 37 passed (37)`; Linux `Ran 10 tests in 0.708s` / `OK`. Prior database baseline is schema10 in ephemeral test/Compose/Kubernetes; Compose and Kubernetes are now ready; ephemeral postgres-test remains stopped. Read [verification](docs/VERIFICATION.md), [investigation](docs/troubleshooting/identity-integration.md) and [screenshot index](docs/screenshots/INDEX.md). No learner exercise completion claimed.

Actual trusted browser acceptance: correct Northstar-admin/Cedar-member assignments; member write and forged-tenant403; unchanged organization version; support reason400/valid read200 with audit, unassigned/create403; instructor no membership/customer403; revoked member403 then restored200; expired captured access token401. POST logout/no query returned to root and next login required credentials. Storage had one stale callback entry from an interrupted flow, no JWT matches, empty session storage. Raw Playwright artifacts are private/ignored.

Keycloak outage with API cold-cache restart yielded live200/ready503; restoring Keycloak/API restored OIDC readiness. Gateway discovery then returned502 because NGINX retained its upstream address across the identity stop/start. Restart web after identity networking changes and verify public gateway, not just private operator/API readiness. Include all four Compose overlays (base, TLS, identity, OIDC) for builds. Use auth_mode.py for recreation; legacy wrappers block recreation while OIDC is selected. Nonsecret mode intent is in ignored secrets/identity/auth-mode.json. Never delete it to bypass safeguards.

Kubernetes K1 application/identity deployment is verified; remaining roadmap integrations/diagnostics/observability/simulator/delivery and K2-K4 continue from the Restart Point above. Clean-checkout/fresh-setup release validation remains. No cloud/models/Pi actions authorized.

MCP aside: Hugging Face tools verified authenticated as Armandogom83; the original CLI attempt timed out but the active connector succeeded. Claude Firecrawl project config was added at user request; interactive login attempts were blocked by terminal availability, no successful Firecrawl authentication claim. No model/inference/jobs/paid calls made.

## 2026-12-02 Kubernetes K0

Tooling07a1ec8 and K0 94d36f1 pushed/remote hashes verified. Dedicated kind project-resolve created, private project kubeconfig/ownership, dedicated network and loopback API16443. Node1/pods9 Ready;8GiB/4CPU/pids4096 cap checked. Default kubeconfig unchanged. Owned restart preserved node/image/CA/namespace identities; Compose OIDC stayed ready. Current guards reject external credential plugins/contexts/endpoints and replaced CA/UID, including partial-creation regression. Full scripts `Ran 125 tests in 2.298s` / `OK`. Reviewed actual verification-report capture and aggregate evidence committed with layer. No K1 workloads/NetworkPolicy/exercise claim.

Private secrets/kubernetes contains administrator kubeconfig and ownership ledger; never print or commit. No delete/reset command; partial failures preserve resources. Node is privileged and behind current patch (official kind1.37.0 image vs current1.37.3; tag unavailable). Next: K1 design with explicit deployment origin, separate dataset and same application; remaining roadmap3-8/K2-K4 still pending.

## 2026-12-02 Kubernetes tooling

Operator dbc744c pushed/remote verified. Official checksums fetched; project-local kind0.33.0/kubectl1.37.3 downloaded, checksums/executable versions verified. No cluster or default-context/global-PATH/host-network changes. kindest/node1.37.3 absent in registry; official kind release-tested1.37.0 digest selected with explicit patch-gap limitation. Final scripts `Ran 117 tests in 2.103s` / `OK`. Next: strict kubeconfig/container/CA/UID ownership guards and dedicated loopback kind cluster. K0 is not complete.

## 2026-12-02 audited customer provisioning

Storage a67d5cd and operator dbc744c pushed/remote hashes verified. Added protected stable manifests, scoped identity creation with partial-failure retry, migration006 protected provisioning ledger, atomic organization/membership/two-audit creation, idempotent retry preserving customer edits, and audited disable/enable. Backend85/scripts111 pass; local review only. Operator entrypoint import-path failure reproduced before mutation and fixed with PYTHONPATH=/app.

Harbor Logistics/harbor-admin created intentionally, one synthetic ticket retained. Real login/onboarding/handoff/ticket201 and Northstar/Cedar403 passed; membership disable403/restore200 with audits. Repeat creates no duplicate records/audits/passwords. Ledger1/active membership1/operator audits4/current acceptance true. Original Northstar/Cedar logins remain200. Reviewed screenshot and full evidence in VERIFICATION; no learner exercise credit. Next: Kubernetes K0/K1 and remaining roadmap3-8; full project/release is not complete.

## 2026-12-02 dynamic tenant storage

Migration005 replaces original two-name checks with bounded slug/FK constraints while preserving RLS and runtime grants. Test-first red2failures then full backend `74 passed, 1 warning in 8.26s`. Backup/restore passed; live migration5 and API/web restart passed; OIDC ready. Existing organizations/tickets/audits/memberships counts unchanged2/10/42/6. No new live customer/account. Compose attached dry-run limitation diagnosed; detached preview succeeded. See operator-provisioning investigation/spec/plan. Next: protected stable operator manifest, idempotent audited provisioning and live new-customer acceptance, then Kubernetes/remaining roadmap.

## 2026-12-02 SAML broker integration

Foundation d3870da and integration2f39602 pushed/remote hashes verified. Signed enterprise-saml broker and passwordless prelinked Cedar-only fixture pass real browser login and cross-tenant403. Gateway11 denials pass; ordinary OIDC works with optional IdP stopped. Wrong public certificate causes real400 invalid-signature/no token; reset/login passes. Good baseline restored.

Logout exposed missing seed POST logout endpoint. Documented offline temporary service-admin recovery repaired only fixed IdP client endpoint, removed temporary client (SQL count0), rejected fresh recovery auth, retained credentials/keys/realm and preserved original seed privately. First unsupported Compose flag failure restored IdP and created no client; fixed/tested. Final IdP restart, seed/broker repeat, metadata and OIDC readiness pass. Actual logout POST/no-query returned root and next SAML login required password. Scripts `Ran 107 tests in 1.514s` / `OK`; app/frontend/Linux unchanged. Three reviewed screenshots; no exercise credit or independent review claim. See docs/troubleshooting/saml-foundation.md. Remaining: new-organization operator provisioning, Kubernetes, roadmap3-8 and clean-checkout release gates.

## 2026-12-02 private SAML foundation

Onboarding wizard d23a47b pushed/remote verified. Added private secondary Keycloak with independent database/role, no bootstrap admin or host ports, protected stable credentials/seed and bounded canonical metadata checks. Initial/repeat start passed; retained DB backup/restore counts match. Scoped restart preserved signing certificate and all fixture files. App table privileges returned f|f. Full scripts `Ran 98 tests in 1.805s` / `OK`. Existing passwords, certificates and data preserved; secondary DB/user are intentional additions. Local review only. See docs/troubleshooting/saml-foundation.md and verification. Next: signed broker/gateway, actual browser federation and mismatch/reset; then remaining operator provisioning, Kubernetes and roadmap.

## 2026-12-02 onboarding wizard

Server65c14f8 pushed/remote verified. Wizard supports pre-provisioned administrator profile confirmation, actual acceptance and saved handoff. Final frontend `Tests 26 passed (26)` after loading/pending-status regressions fixed. Both Northstar/Cedar UI flows passed; changed settings invalidate acceptance; state survives API restart; actual Redis stop produced saved failure/no handoff, recovery restored acceptance. Current accepted state2/2; audit accepted6/failed2/profile_confirmed4. Three reviewed screenshots,390px no-overflow check. Redis restored. Backend67/scripts92/Linux10 latest baseline. No exercise credit or independent review claim. Next: SAML federation fixture, remaining operator provisioning/recovery, Kubernetes and remaining roadmap layers.

## 2026-12-02 onboarding server layer

Fresh setup17e57db pushed/remote verified. Added migration004 forced-RLS onboarding state and four OIDC customer-admin endpoints, strict versioned profile confirmation, real seven-check acceptance, stale invalidation and handoff with no exercise credit. Red missing-endpoint tests then SQL NULL-constraint regression fixed. Final backend `67 passed, 1 warning in 7.40s`. Backed up/restored retained DB, migrated/restarted API/web, OIDC ready. Real Northstar server acceptance/handoff passed; same settings values retained, new version/audit/state intentional. See docs/troubleshooting/onboarding-integrity.md. No UI screenshot yet; next wizard and Cedar acceptance. Onboarding spec/plan under docs/superpowers; no additional design approval needed under full-auto.

## 2026-12-02 fresh-setup safety

Identity acceptance milestone61e0524 pushed/remote verified. New lab setup now leaves bootstrap disabled; existing .env is preserved. Red2tests/1failure then full scripts `Ran 92 tests in 1.298s` / `OK`. README and Keycloak stage notes clarified; no runtime credentials or services changed. Clean-checkout install remains a release gate, not claimed tested. Next: authenticated admin onboarding for pre-provisioned tenants (2B), SAML (2C), remaining roadmap/Kubernetes.

## 2026-12-02 final existing-stack identity acceptance

Tooling af0be7e pushed/remote verified. Member create201/update403 with unchanged state, support update200 and exactly1 persisted actor audit confirmed. Corrected topology to HTTPS8443 with failing/passing frontend regression; rebuilt/recreated web and captured reviewed live screenshot. Fresh backend58 tests (one warning,5.18s), frontend20, Linux10(0.708s), latest unchanged scripts90. All existing-stack 2A functional checks are now represented; do not claim clean-checkout/fresh-setup or fullPhase2 completion. Next: fresh-setup OIDC alignment, onboarding/SAML and remaining roadmap/Kubernetes. Independent reviewer remains unavailable; local review disclosed.

## 2026-12-02 OIDC tooling session

Rotation milestone cfbfad4 pushed/remote verified. Adapted smoke/Postman to explicit OIDC, real browser PKCE handoff, trusted HTTPS, membership/health assertions and no bootstrap fallback. Handoff consumed/deleted; preflight/cleanup regressions fixed. Postman14 requests/14 assertions/zero errors; smoke9 checks including API restart persistence. Final scripts `Ran 90 tests in 1.539s` / `OK`. Existing secrets/certs/data retained; synthetic tickets and same-value configuration audit revision intentionally added. Local final review after independent reviewer usage exhaustion. Read docs/POSTMAN.md; default smoke is now dry-run. Next: remaining role writes, topology label, full2A acceptance, onboarding/SAML then remaining roadmap/Kubernetes.

## 2026-12-02 signing-key rotation session

Prepared one retained low-priority signing fixture, activated it twice, reset to original signer after each. Original keys/certificates/secrets/data preserved. Custom key-provider fields were stripped; moved recovery metadata to supported realm attributes, covered normalization and interrupted prepare in tests. See docs/troubleshooting/key-rotation.md. Valid live overlap proved changed signing key, both public keys published, old/new API200 before and after reset. Early expired-token attempt was discarded. Full scripts `Ran 81 tests in 1.698s` / `OK`. Independent initial review clear; final metadata revision self-reviewed after reviewer usage limit. No final independent review claim. Remaining next: OIDC tooling and role mutation acceptance, onboarding/SAML, Kubernetes and remaining roadmap.

## 2026-12-02 redirect negative session

Added fixed localhost/system-trust read-only probe with default dry-run and sanitized output. Four redirect variants and two PKCE variants rejected by live Keycloak. Initial missing-module failure, then four focused tests passed; full script suite `Ran 69 tests in 1.464s` / `OK`. Operator milestone 8e68615 confirmed pushed. Remaining next: signing-key rotation, OIDC tooling and role mutations, onboarding/SAML and the remaining roadmap/Kubernetes layers.

## 2026-12-02 operator retirement session

User expanded full-auto instruction: continue every project layer to completion, save/verify/commit/push each layer sequentially. Do not stop after a layer merely to ask to continue.

New protected secrets/identity/service.json holds stable resolve-operator secret plus active/retired state. Operator authenticates with client credentials in resolve realm and has realm-management realm-admin plus required kc-admin-api scope; master API denied. Active service login never falls back. Real setup/repeat/access passed, then bootstrap master account was disabled while preserving account/password; old credentials rejected. Explicit reconcile-retirement handles interrupted local state save without re-enabling/resetting; it cannot inspect master enabled state and reports that limit. PostgreSQL/Docker operator remains privileged.

Script suite `Ran 65 tests in 1.546s` / `OK`. Fresh review's capability-gate and partial-failure findings reproduced then fixed. Empty bootstrap environment overrides caused a project-local Keycloak restart loop; null/unset override plus inherited-variable filtering fixed configuration, and Keycloak was recreated. Final live checks passed: realm/client contract, scoped service capabilities, rejected bootstrap credentials, eight gateway denials/canonical issuer/login/CSP, OIDC readiness and absent bootstrap runtime variables. Source/app tests unchanged from prior baseline. See docs/troubleshooting/operator-retirement.md and docs/VERIFICATION.md.

## 2026-12-02 trusted OIDC acceptance session

Initial browser login reached VERIFY_PROFILE, then API401. Token claim inspection showed aud account without resolve-api. Replaced the mapper's nonexistent included-client audience with custom API audience, using an explicit narrow backup-backed migration. Tests failed before implementation; Keycloak normalization default reproduced in a second regression and was preserved. Repair and repeat contract checks passed; Keycloak restarted before live token validation. Fresh review found no consequential issue.

Default GET logout put ID hints in URLs; changed to fixed-endpoint POST after clearing local credentials. Red1/18 then green19 frontend cases. Rebuilt/restarted web; live POST/no-query/logout/relogin check passed. Separate fresh review found no consequential issue. Gateway verifier now distinguishes bootstrap HTTP denial from OIDC fixed-origin redirect, with red/green test coverage.

A Node Playwright API probe's TLS error exposed a short-lived synthetic access token; later raw browser-log inspection exposed an earlier ID-token hint. Values must never be repeated or published. Captured access token later returned401 after expiry; sessions were logged out. Switched probes to browser fetch with aggregate output and corrected logout URL leakage. Existing long-lived secrets remain unchanged. These fixes do not retract transcript exposure. See SECURITY.md and troubleshooting.

## 2026-12-02 guarded transition session

Added auth_mode.py and exclusive OIDC/bootstrap overlays without modifying .env. Nine new script cases; latest full script suite `Ran 53 tests in 1.570s` / `OK`. Prior backend/frontend/Linux 58/18/10 results remain the baseline; these unchanged suites were not rerun. Exact command evidence is in docs/VERIFICATION.md.

Independent review found identity-dependent bootstrap proxy and silent downgrade through legacy wrappers. Both regressions failed before fixes. Bootstrap recovery now uses TLS-only NGINX; selected mode is persisted under ignored secrets/identity/auth-mode.json before recreation, and legacy up/start/restart calls refuse while oidc is selected. Direct manual Compose remains an operator boundary. No mode marker was written to the real environment because the trust gate refused first.

Real OIDC trust-negative attempt preserved API/web IDs and retained material hashes. Both overlay configurations and OIDC NGINX syntax passed. Disposable mode persistence passed. Bootstrap proxy validated while Keycloak was stopped; Keycloak restarted and private realm/gateway/TLS checks passed. Live mode remains bootstrap and ready. Normal trust still fails; pending Windows dialog unchanged. No new screenshot because no visible UI change or authenticated OIDC evidence exists.

## 2026-12-02 identity integration session

Implemented and reviewed HTTPS-only gateway; bounded fixed-JWKS RS256 validation; database memberships/RLS/actor and support audit; explicit exclusive auth modes; public auth-config; role-aware frontend PKCE session handling. Fresh read-only review caught a claim-based bootstrap bypass and logout/stale-response issues; regressions failed before corrections and final suites passed. Managed Keycloak fixture marker was required because unmanaged attributes are disabled; a narrow repair of this session's newly-created fixture preserved its password. Repeat provisioning succeeded.

Mando approved public CA import into CurrentUser Root; Windows Security Warning still awaits completion. CA-file-based probes pass, but this is not normal browser-trust evidence. Application stays bootstrap until trusted end-to-end acceptance.

A red test traceback displayed credential-bearing Settings/dataclasses.replace values. Existing secrets were not rotated under the preservation instruction. Settings repr is now hidden; test services use isolated disposable test credentials; subsequent backend output was captured/redacted. This does not retract earlier transcript exposure. No credential values or raw captures are committed. Detailed diagnosis and limits are in the investigation.

Delivery: 4582f9f pushed after exact 42-file staged review/credential scan and outgoing commit scan; remote full hash matched. All 128 changed-document local Markdown links and git diff --check passed.

Updated operations, security, dependency, API, test and evidence docs. Browser fallback captured the real rebuilt HTTP deployment in explicitly labeled demo mode; no login screenshot invented. Codex remote control was started earlier at user request. Current goal is not complete Phase 2A.

## 2026-12-02 Keycloak foundation session

Implemented protected non-replacing setup, dry-run/preflight/start/provision/verify wrapper, private digest-pinned service and ephemeral operator. Application dump/restore counts verified before topology change. Realm/client policy and restart/repeat behavior verified; no auth cutover. Added required operations/security/test/dependency/evidence documentation and reviewed screenshot. Fresh review found inherited-role adoption; regression failed then passed after membership rejection, real DB provisioning revalidated without password rotation. Detailed [investigation](docs/troubleshooting/keycloak-foundation.md) includes transient startup 503 and report-server recovery/remaining uncertainty. Git delivery: 9d1f475 pushed to origin/feature/phase1-core and remote full hash matched; final handoff is documentation-only.

## 2026-12-02 TLS closure session

Finished TLS guide, operations/test/security/dependency/verification documentation and reviewed screenshot. Reproduced script suite and live TLS with unchanged CA fingerprint. Fresh independent review found no critical or important findings; prior review's three fixes and actual red/green evidence remain in [TLS troubleshooting](docs/troubleshooting/tls-foundation.md). No existing secret, certificate or database content changed. No training exercise completion claimed. Git delivery: a7ea570 pushed to origin/feature/phase1-core; remote full hash matched.

## Historical restart notes

Coordination: **Kubernetes requirement incorporated**. Read docs/KUBERNETES_TRACK.md for proposed K0-K4 and ten troubleshooting scenarios. Recommended sequence: first Compose identity slice, then dedicated kind cluster and application parity. Identity design review remains pending below. No Kubernetes cluster or tool was installed.

Coordination: **Phase 2 identity design ready for user review**. Read docs/superpowers/specs/2026-12-01-identity-design.md. Independent builder review found no important unanswered questions. Next: obtain design approval (or explicit instruction to proceed without further design questions), then write the implementation plan and execute 2A with test-first verification. No application, container, credential or host-trust changes in this design milestone.

Coordination: **local Postman verification complete and pushed**. Read docs/POSTMAN.md. Actual CLI 1.96.0 run: 14 requests / 14 assertions passed; negative control returned exit 1 as expected. Script suite: 13 tests OK. Next application milestone remains Phase 2 Keycloak/OIDC, roles, onboarding and local TLS design.

Prior milestone: **organization configuration verified and pushed**. Guide: docs/ORGANIZATION_GUIDE.md. Added tenant profiles, version conflicts, audited saves and dashboard settings. Current suite: 28 backend + 12 frontend + 2 safety + 10 Linux = 52. Next milestone: Phase 2 Keycloak/OIDC roles, onboarding and local TLS design; no public signup or enterprise identity implemented yet.

Prior milestone: **Linux Operations layer verified and pushed**. Guide: docs/LINUX_OPERATIONS.md. Plan: docs/superpowers/plans/2026-12-01-linux-operations.md. Full Linux VM, systemd/SSH and packet capture remain future work. Continue remaining Phase 1 application scope after this milestone; retain Linux tests in verification.

2026-12-01 push cadence: Mando requested one step at a time with a few seconds between pushes and sensitive-information checks first. Persisted a minimum five-second interval and sequential verification in AGENTS.md. Existing milestones were already pushed; this change records the workflow preference only.

Workflow documentation validation: `PASS: configured secrets and selected credential signatures absent from candidate files and local commit history; .env excluded`. `git diff --check` passed. No application behavior changed; no application tests rerun. Scan coverage is limited to known local secrets and selected credential signatures, with manual review of the two documentation changes before push.

2026-12-01 Git workflow: Mando authorized pushing each verified layer as we build. Remote inspection succeeded and advertised no refs. Pushed core commit dd2e28a and documentation milestone 4bce844 to origin/feature/phase1-core at ArmandoSNHU/project-resolve; upstream tracking configured. Push dry-run and real push both succeeded. Before push: 73 local documentation links verified; configured secret-value scan passed for current files and local commit history; .env excluded. No behavioral tests rerun for documentation-only changes. Historical no-push notes below describe earlier decisions; AGENTS.md contains the current authorization.

2026-12-01 requirement update: Mando requested ongoing documentation of troubleshooting during the build. Persisted in AGENTS.md completion standard: record investigations and evidence as failures occur, including failed hypotheses, root cause, fix and regression verification; retain unresolved findings honestly. Apply this on the next implementation step.

Prior milestone: **operations, verification and security documentation complete**. Read docs/OPERATIONS.md, docs/TEST_MATRIX.md and docs/SECURITY.md alongside the verification record. Keep these current as each layer is implemented. No application behavior changed.

Screenshot requirement: use computer use yourself to capture verified visible milestones throughout development, following docs/PORTFOLIO.md. Mando explicitly authorized project-scoped navigation/viewing and screenshot capture; no repeat permission request is needed. Reviewed captures are indexed in docs/screenshots/INDEX.md. Windows computer-use node_repl was unavailable; Playwright was the disclosed fallback.

Latest requirement: build toward a high-tech dashboard launchable from GitHub Pages. See the dashboard sections in PROJECT_SPEC.md and docs/ARCHITECTURE.md and the cross-phase roadmap requirement. Preserve private lab defaults; Pages deployment and public backend exposure are not authorized.

Historical core milestone: **Phase 1 core slice verified**. User said Continue after the architecture and dashboard/screenshot requirements. Plan: docs/PHASE1_PLAN.md. Prior documentation-only observations below are historical.

Read `AGENTS.md`, then this file, README.md, docs/VERIFICATION.md and docs/PHASE1_PLAN.md. React/FastAPI/PostgreSQL/Redis/NGINX are running locally on loopback port 8088. Dependency lockfiles, API docs, tests and screenshots exist. No CI, enterprise SSO or executed training exercises exist.

1. Check `git status` on feature/phase1-core and preserve changes. Incremental milestone pushes are authorized; Pages deployment/public backend exposure remain unauthorized.
2. Reproduce `python scripts/lab.py test` (28 backend, 12 frontend tests) and `python -m unittest discover -s scripts -p test_safety.py` (2 tests) before changing behavior. Container tests are authoritative; host Node is too old for the pinned jsdom support range.
3. Next: design and implement Phase 2 Keycloak/OIDC, roles, onboarding and local TLS. Organization configuration is now delivered for the two pre-provisioned tenants; individual accounts and enterprise onboarding are not. Bootstrap remains temporary and local-only. Include the Linux suite in relevant verification.
4. For the running lab use `python scripts/lab.py recover` or project-scoped rebuild; `start` deliberately refuses an occupied port. All Compose calls must pass `--project-name project-resolve`.
5. Screenshot current verified milestones; keep raw captures ignored and reviewed copies with metadata. No training completions may be fabricated from demo tickets or smoke checks.


## 2026-12-01 - Organization configuration delivery

- Delivered migration 002 with pre-provisioned profiles, FORCE RLS, column-scoped runtime privileges, numbered migration ledger, GET/PUT configuration, version conflicts, transactional audit and organization default ticket severity. Existing tickets preserved; migration replay verified.
- Dashboard Organization view supports demo and live saves, conflict feedback and retained drafts. Decorative navigation glyphs hidden from assistive technology; stale success notices cleared on mode changes; mobile navigation wraps without horizontal overflow.
- TDD: backend `13 failed, 15 passed, 1 warning in 1.86s` before implementation; UI `3 failed | 8 passed (11)`. Review regression then reproduced `2 failed | 10 passed (12)` before notice fix. Final backend `28 passed, 1 warning in 2.25s`; frontend `Tests 12 passed (12)`; safety `Ran 2 tests in 0.003s` / `OK`; Linux `Ran 10 tests in 0.659s` / `OK`. Total 52 automated cases/methods. Final mobile CSS passed build, frontend suite and live browser assertions.
- Live: `11 organization live checks passed`; `7 live smoke checks passed`. Configuration survived migration replay and API restart; Cedar remained unchanged. Restored original editable settings using version guards; audit/version history retained. Two configuration smoke tickets plus core smoke ticket retained, no exercise credit.
- First live acceptance harness failed on transient non-JSON proxy response during restart. Recovered the original settings only after matching known version/values, then reran with saved checkpoint and bounded readiness handling. Troubleshooting documented in docs/troubleshooting/organization-configuration.md alongside accessibility, notice and mobile/stale-asset findings.
- Independent read-only review found no blocking tenant/transaction issue. Both recommendations addressed: mode-switch notice regression and exact audit-count assertion.
- Captured and reviewed desktop/mobile demo screenshots after rebuild and explicit browser reload. Windows node_repl unavailable; Playwright fallback disclosed. Published copies contain no credentials. HTTP acceptance evidence is separate from demo screenshots.
- Customer guide, Postman GET/PUT requests, API/architecture/operations/security/test docs updated. No new dependencies, public exposure, host network changes or external sends. Postman collection execution is not claimed. Test DB stopped; core remains healthy on loopback.
- Git delivery: milestone `7a0566d` pushed to origin/feature/phase1-core and remote ref verified. Exact staged scan passed for 28 intended files. Waited five seconds after the milestone push before handoff work.
- Documentation/security verification: `109 local documentation links verified; AGENTS.md within 150 lines`; `Postman JSON valid; token placeholder empty`; `Candidate secret scan PASS; .env excluded; screenshots visually reviewed`; `git diff --check` passed.
- Restart: verify Git state and this milestone push, then proceed to Phase 2 design. Preserve local .env and existing lab data; do not rerun smoke without noting its synthetic writes and restart effects.

## 2026-12-01 - Linux Operations delivery

- Added the optional tools profile and non-root Debian diagnostic image. Internal data network only; no ports, credentials or host mounts; read-only root, noexec temporary filesystem, zero capabilities and resource limits.
- Added dry-run/capability probes, seven fixed-target DNS/TCP/HTTP checks, disposable Unix permission denial/repair and ten Linux test methods. Direct package versions pinned after official Debian index inspection; transitive apt packages are not snapshot-locked.
- Test-first: `Ran 10 tests in 0.059s` / `FAILED (failures=14)` before implementation. First implemented run exposed noexec PATH fall-through; documented the actual diagnosis and fix in docs/troubleshooting/linux-layer.md. Final: `Ran 10 tests in 0.602s` / `OK`; ShellCheck exit 0.
- Full regression: `15 passed, 1 warning in 1.43s`; `Tests 8 passed (8)`; safety `Ran 2 tests in 0.004s` / `OK`; `7 live smoke checks passed`. Total 35 automated cases/methods, plus separate live checks. Smoke retained a synthetic ticket; no training completion was created.
- Live Linux probe: `checks=7 failures=0`; actual permission denial and mode-600 repair passed. Effective UID, zero capabilities, no-new-privileges, read-only root, absent socket/credentials and Compose network/port/mount restrictions verified.
- Reviewed screenshot and text report retained in docs/screenshots and docs/evidence. Screenshot is browser-rendered recorded command output, not a terminal or live dashboard; node_repl unavailable, Playwright fallback disclosed. Test database and temporary report server stopped; no tools containers left running. Core services healthy.
- Git delivery: Linux milestone `164dd9b` pushed to origin/feature/phase1-core and confirmed by remote ref. A five-second pause followed that push before the handoff update. Exact staged-content scan passed for 24 intended files; no configured secrets or selected credential signatures found.
- Pre-push verification: `94 local documentation links verified; AGENTS.md within 150 lines`; `Candidate secret scan PASS; .env excluded; screenshot manually reviewed`; `git diff --check` passed.
- Restart: read the Linux guide and troubleshooting record; rerun Linux tests alongside core tests for relevant changes. Learner completions remain unassigned. No host firewall/network changes, VM provisioning or public deployment.

## 2026-12-01 - Layer checks, verification and security documentation

- Added an operator runbook covering host/engine, containers, network, ingress, frontend, API, authentication, database, storage, Redis, audit, dependencies and recovery. Commands explain expected results, failure interpretation and side effects.
- Added a matrix mapping every current test definition to its assertions and limitations, plus prioritized future tests. Added a security inventory with source/evidence links and residual risks.
- Linked the guides from README and added their ongoing maintenance requirement to AGENTS.md. Fresh read-only runtime evidence is in docs/VERIFICATION.md; services were not restarted or changed.
- Runtime checks: API/PostgreSQL/Redis healthy; web localhost-only; readiness ready; HTTP 200 and selected security headers; PostgreSQL accepting connections; Redis PONG; restricted database role and forced RLS metadata; schema version 1; API UID 10001; web read-only root/user nginx; NGINX syntax/test successful.
- Exact documentation validation: `73 local documentation links verified; AGENTS.md within 150 lines` and `22 test definitions matched to documentation (backend parameterization produces 25 cases total)`. `git diff --check` passed.
- No application suite rerun for documentation-only changes. Earlier 15 backend + 8 frontend + 2 safety results remain historical evidence. No incident completions or metrics invented. No screenshot added because no visible UI changed. Saved locally; not committed or pushed.
- Restart: continue remaining Phase 1 scope above, reproduce behavioral suites before implementation, and keep layer checks/test/security documentation aligned with changes.

## 2026-12-01 â€” Phase 1 core implementation

### Delivered and verified

- Branch feature/phase1-core. Implemented a React operations console with demo/live separation, search/create/update tickets, topology, training roadmap, responsive layout, accessible dialogs, and hash routing for Pages.
- Real FastAPI ticket persistence with two server-token-bound synthetic tenants, PostgreSQL non-owner RLS role, transaction-local tenant context and audit writes. Redis/database readiness is measured; no invented operational metrics.
- Hash-locked Python dependencies, npm lockfile, official patch+digest image pins, Compose project isolation, loopback-only web publication, random local secret setup, dry-run lifecycle helper, non-destructive recovery, Postman collection and readiness probes.
- `python scripts/lab.py test`: backend `15 passed, 1 warning in 1.31s`; frontend `Tests 8 passed (8)`. Safety suite: `Ran 2 tests` / `OK`. Live smoke after API restart and again after recovery: `8 live smoke checks passed (including API restart persistence)`.
- Browser demo ticket creation/update succeeded; Pages subpath build/direct navigation/refresh succeeded. Two screenshots captured, reviewed and copied to docs/screenshots with source hashes and UTC times. Screenshot assets reflect rebuilt/reloaded code.
- Read-only review found four issues: Compose environment scope override, stale mutation refresh, Swagger CSP mismatch and query-bearing gateway logs. Added failing regressions and fixed all four. Added a separate failing/passing guard test preventing Pages-hosted bootstrap credential transmission.
- Test database stopped; core project services remain running. Temporary static preview on 8099 stopped. No unrelated containers or host network settings changed. `.env` exists locally, is ignored, and its values were never printed.

### Decisions and limitations

- Ruling: continue in the explicitly requested project folder on a feature branch, preserving the initial uncommitted handoff instead of creating a sibling worktree. Risk: changes are not isolated from another agent editing this same folder; no other editor was observed.
- Ruling: use local tenant-bound bootstrap secrets until Phase 2, never a client-selected unauthenticated tenant. Risk: bootstrap has no enterprise user identity/rotation UI, so it must remain private and temporary.
- Ruling: Windows computer use cannot run without node_repl. Took screenshots myself with available browser tooling and labeled the fallback; exact requested Windows capture method remains unverified.
- Ruling: temporarily disabled interactive Swagger/ReDoc rather than weaken CSP; OpenAPI JSON and Postman collection provide the contract. Risk: less convenient API exploration until local docs assets are added.
- Deferred minor: static preview favicon 404. Dependency caveat: one Starlette httpx deprecation warning; host Node is below test-tool support range. Core container tests pass. Later-phase stack/security/license audits remain open.
- Entire Phase 1 is not complete: customer organization/configuration APIs remain. Later phases include Keycloak, TLS, workers/webhooks, telemetry, diagnostics/fault adapters, CI and portfolio case studies.

Detailed evidence: docs/VERIFICATION.md. Capture inventory: docs/screenshots/INDEX.md. No GitHub push or Pages publication performed.

Final document check: `39 local documentation links verified; AGENTS.md within 150 lines`. Secret-value scan of all nonignored candidate files returned `Secret-value scan: PASS`; `.env`, artifacts, browser logs and attachment output are ignored. Final Docker inspection: API/PostgreSQL/Redis running healthy; web running with only `127.0.0.1:8088->8080/tcp` published. Memory snapshot: API 47.52 MiB, PostgreSQL 42.18 MiB, Redis 5.793 MiB, web 6.324 MiB (not a load benchmark). Local milestone commit subject: `Build tenant-isolated lab and dashboard; verify 25 tests and 8 live checks`. Confirm the commit in git log before starting new changes.

## 2026-12-01 â€” resumed Phase 0 documentation

### Dashboard direction added

Computer-use authorization follow-up: Mando instructed the agent to take screenshots itself using computer use. Persisted project-scoped navigation/viewing/capture authorization in AGENTS.md and portfolio guidance. Read the computer-use SKILL.md; no application capture is available yet. Verification returned exactly `3 screenshot authorization checks passed`.

Screenshot follow-up: user requested screenshots throughout development. Added milestone capture requirements to AGENTS.md, ROADMAP.md and docs/PORTFOLIO.md, including ignored raw captures, reviewed portfolio copies, timestamps/build provenance, demo/live labels, responsive views and incident before/during/after evidence. No images captured or browser control performed in this documentation update. Verification returned exactly `6 screenshot documentation checks passed`.

User requested a future high-tech dashboard launchable from GitHub Pages and asked that it guide development now. Recorded static React deployment, project subpath handling, typed/configurable API access, explicitly labeled demo/live modes, private-backend connectivity constraints and release acceptance checks. No dashboard code or publication was performed. Verification: `5 dashboard requirement checks passed` (required coverage in specification, architecture, roadmap, changelog and this state file).

### Deliverables

- Created README, roadmap, skills matrix, changelog, `.gitignore` and `.env.example`; expanded project spec and architecture pointers.
- Added `docs/ARCHITECTURE.md` with Mermaid topology, service/port table, tenant/RLS boundaries, OIDC/SAML direction, outbox/webhook design, diagnostics, telemetry, resource budgets and scoped recovery.
- Added dependency-selection gate and customer discovery, proposal, implementation, troubleshooting, RCA and demo templates.
- Designed twenty exercises in `docs/EXERCISES.md`, with separate actual-fault/repair/validation/hint specifications in `docs/INSTRUCTOR.md`. All are planned, none executed. Every exercise maps to the skills matrix.
- Design recommends a modular FastAPI service plus worker, real Compose dependencies, and Tempo as a local trace store. No model runtime, GPU or cloud service is needed.

### Environment follow-up

Approved read-only host query returned exactly:

```json
{"Caption":"Microsoft Windows 11 Pro","TotalVisibleMemorySize":66926944,"FreePhysicalMemory":33565204}
{"Name":"D","Used":2060131516416,"Free":1940636807168}
```

Memory values are KiB (about 63.8 GiB total, 32.0 GiB free); disk values are bytes (about 1.76 TiB free). These are snapshots, not capacity guarantees. Docker-specific allocation and actual stack usage remain unmeasured. This supersedes the earlier unknown RAM/disk observation below. Recheck before startup. Proposal scan returned no `status: new` matches; project `RTK.md` was absent.

### Verification

- PowerShell document validation returned exactly `60 documentation checks passed`: required files nonempty, AGENTS within 150 lines, R01â€“R20 present in order in all three catalogs, relative Markdown links resolve, Markdown has no trailing whitespace, example secret fields empty, and Restart Point present.
- `git check-ignore --no-index` reported `.env`, `.env.local`, `secrets/example.key`, `artifacts/probe.json`, and `node_modules/example.js` ignored.
- `.env.example` ignore probe exited 1 as expected; wrapper printed `Example environment file is not ignored`.
- Git warns that the sandbox cannot read the global ignore file; project ignore checks still produced the results above.
- No application suite exists; no application tests or performance measurements were run. No services were started or modified. Exact dependency pins are not selected or validated yet.
- Read-only builder review found no material blocker to implementation planning. It identified missing Keycloak-to-database network membership; corrected with an explicit internal `identity-data` network joining Keycloak and PostgreSQL.
- All fourteen project files are saved locally. No commit or push was made. Application implementation and the final Phase 0 design-approval gate remain open.

## 2026-12-01 â€” inspection and interrupted setup

### User intent and decisions

- Full requirements are captured in `PROJECT_SPEC.md`.
- User supplied `github.com/ArmandoSNHU/project-resolve`. No remote was configured when `git remote -v` ran; it returned no output. No push was requested or performed.
- Proposed by the assistant, not finalized: modular FastAPI application with a separate worker and isolated Compose services; tentative localhost ingress ports 8088/8443.
- Initial task was interrupted by requests to start Codex remote control; latest request was to create this save point.

### Repository inspection

- Initially only `.git` existed. No project instructions, source, state, or coordination board existed.
- `git status --short --branch` returned `## No commits yet on master` before this save point.
- Read `D:\AGENTS.md` as required. No `RTK.md` was found at the explicitly checked paths: `D:\RTK.md`, `D:\FDE\RTK.md`, project root, and `C:\Users\sshuser\.codex\RTK.md`. Its rules remain unavailable.
- Proposal check under `D:\ARCHIMEDES\proposals` returned no file names or `status: new` matches. No proposal was modified. Keep work inside this project.

### Observed environment

| Check | Observed output/result |
|---|---|
| PowerShell | `5.1.26100.9818` |
| Git | `git version 2.53.0.windows.2` |
| Python | `Python 3.13.13` |
| Node | `v24.14.1` |
| npm | `11.11.0` |
| Docker CLI | `Docker version 29.4.3, build 055a478` |
| Compose | `Docker Compose version v5.1.3` |
| WSL | Ubuntu-24.04 and docker-desktop running, both version 2 |
| Proposed ports | No listeners returned for 8088, 8443, 3001, 9091, 5173 at inspection time |
| Port conflict | `127.0.0.1:8000` was listening |
| RAM/disk | Unknown; initial sandbox access failed, elevated mixed-format output omitted numerical fields |

Docker/WSL/CIM queries initially hit sandbox permission errors. An approved read-only elevated retry confirmed the daemon and WSL status. Installed tool versions are observations, not selected project dependency pins.

Unrelated containers observed, never changed: `openshorts-frontend` up with host port 5175; `openshorts-backend` healthy with host port 8010; `openshorts-renderer` restarting. Do not troubleshoot or modify them as part of this project.

### Codex remote-control attempt

- Installed CLI: `codex-cli 0.163.0`; help confirms experimental `remote-control start|stop|pair`.
- PowerShell blocked `codex.ps1` under execution policy. Use `codex.cmd`; no policy changes were made.
- Elevated start returned: `Error: start the Windows daemon from a non-elevated terminal; shared clients must not inherit administrator privileges`.
- Sandbox start used the sandbox user's profile, spawned a daemon, then returned: `Error: Remote control is enabled on Aurora but the connection is errored.`
- Cleanup with `codex.cmd remote-control stop` returned `Remote control stopped.`
- User was advised to run the following in their own normal, non-administrator PowerShell window. Successful pairing/connection has NOT been verified:

```powershell
Set-Location D:\FDE\Project-Resolve
codex.cmd remote-control start
```

### Verification and handoff

No application tests exist and none were run. No services for Project Resolve were started. No dependencies or models were downloaded for the project. No commits or pushes were made. This save point contains instructions, captured requirements, and state only; Phase 0 remains incomplete.

Save-point verification returned exactly `5 save-point checks passed`: three required files exist and are nonempty, STATE.md has a Restart Point, and AGENTS.md is within 150 lines. Git status lists all three as untracked. `git diff --check` returned no errors, but does not inspect untracked files. Git emitted a warning that the sandbox could not read the user's global ignore file. Files are saved on disk; there is no Git commit yet.

## 2026-12-01 - Postman verification layer

- User-installed CLI 1.96.0 verified. Added default-dry-run wrapper, fixed local collection, temporary credentials, explicit reporting/upload suppression and aggregate-only output; no app/container changes.
- Initial missing-module red test, then 9 passing tests. Cleanup regression red: `Ran 11 tests in 0.012s` / `FAILED (failures=2)`. Corrected stale summary and preexisting-file cleanup. Full script verification: `Ran 13 tests in 0.016s` / `OK`.
- Authenticated run: 14 requests / 14 assertions, errors 0, exit 0. Separate intentionally false liveness assertion: 1 failed assertion, exit 1. One synthetic ticket and same-value organization version/audit revision retained. No exercise completion.
- Reviewed count-only screenshot captured using disclosed Playwright fallback; temporary server stopped. Full evidence, security limitations and report-schema/cleanup/port-check troubleshooting documented in docs/POSTMAN.md and docs/troubleshooting/postman-cli.md.
- Restart: check Git delivery status, then continue Phase 2 design. Preserve existing services, .env and data. Prior application/Linux test counts remain historical, not rerun for this tooling change.

- Git delivery: Postman milestone `e4c92cb` pushed to origin/feature/phase1-core; remote full hash matched. Exact staged scan passed for 16 intended files; configured secrets and selected credential signatures absent. `.env` excluded, 124 local documentation links valid, `git diff --check` passed. Final script rerun: `Ran 13 tests in 0.013s` / `OK`. More than five seconds elapsed before handoff push.

## 2026-12-01 - Phase 2 identity design

- Inspected current bootstrap dependency, tenant-scoped storage, frontend client, Compose, proxy, architecture and roadmap. Clean Git baseline a421125. Archimedes proposals path was absent; no external files changed.
- Prepared a concrete proposed 2A TLS/Keycloak/PKCE/membership/role design, including support reason/audit, denied role operations, key cache failure behavior, revocation limits, dry-run provisioning, bootstrap cutover and recovery. 2B onboarding and 2C federation remain separate required milestones.
- Official documentation currently lists Keycloak 26.8.2, keycloak-js 26.2.5 and PostgreSQL 18.x support. These are proposed versions only; image digest and JWT dependency lock selection remain implementation work.
- Independent builder check: "Nothing important left." Pending user design approval, required by the applied brainstorming skill. No product code, dependencies, container configuration, TLS material or host trust changed. No new runtime screenshot or application test results claimed for documentation-only work.
- Verification: `126 local documentation links verified`; `git diff --check` passed. Exact staged-content scan passed for four intended documentation files; configured secret values and selected credential signatures absent. Prior Postman/application test results remain historical.
- Restart: review the design with Mando, then implementation plan for 2A. Existing explicit authorization covers project work and incremental pushes; host/browser trust installation still needs its own approval when ready.

## 2026-12-01 - Kubernetes requirement incorporation

- User requested Kubernetes to demonstrate build and operational skills. Added scope to PROJECT_SPEC, roadmap, architecture, README, changelog and competency matrix, with a dedicated K0-K4 track and ten planned troubleshooting scenarios.
- Read-only inspection: Docker 29.4.3; Docker memory 33562927104 bytes; Windows visible/free memory 66926944/31209496 KiB; bundled kubectl v1.34.1. kind/k3d/minikube/Helm not on PATH. Sandbox first denied Docker/CIM access; authorized read-only retry succeeded. No kubeconfig/context enumeration or cluster operations.
- Official sources show kind 0.33.0 and maintained Kubernetes minors 1.37/1.36/1.35. Choose and pin compatible local tools/node/CNI versions during implementation; bundled kubectl is not a suitable client for 1.37. No packages/images downloaded.
- Kubernetes remains planned. No test, screenshot, incident completion or cluster operational claims added. Existing services, host settings and identity design preserved. Next: review the pending identity design with Kubernetes deployment compatibility in mind, then implement and verify incremental layers.

- Documentation verification: `131 local documentation links verified`; `git diff --check` passed; exact staged scan passed for eight documentation files with no configured secrets or selected credential signatures. No behavioral tests rerun for this scope-only milestone.

## 2026-12-02 save-point verification

Final script rerun: `Ran 26 tests in 1.514s` / `OK`. Save-point file/plan/source, ignored credentials, restart contract and stopped report listener checked. Work remains local and uncommitted; next session must finish documentation/capture/security scan before pushing TLS.

Review correction: generic identity errors could falsely pass negatives. Added a valid authorization/login-form baseline before all six negative requests. Regression `FAILED (failures=1, errors=1)` before fix; final full suite `Ran 70 tests in 1.611s` / `OK`. No deferred review findings.


## 2026-12-02 — K1 origin prerequisite

The API selects exactly one approved public origin through RESOLVE_PUBLIC_ORIGIN (Compose fixed to https://localhost:8443; Kubernetes planned https://localhost:9443). Both issuer validators reject the other deployment's tokens, including a regression using the same signing key. Internal JWKS remains the fixed private Keycloak service. Browser PKCE login and POST logout use the selected approved browser origin; arbitrary origins cannot initialize identity. No new public endpoint or credential changes.

Red evidence: backend `2 failed, 85 passed, 1 warning in 8.54s`; frontend initially TS2554, then topology `1 failed | 27 passed (28)`. Green: backend `87 passed, 1 warning in 8.47s`; frontend `Tests 29 passed (29)` across four files; scripts `Ran 125 tests in 1.815s` / `OK`. Existing Starlette/httpx warning remains. Compose API/web dry-run, build, recreation and web restart passed; OIDC ready true. Trusted browser Northstar admin login /me200, correct single membership, no alerts, local/session storage0. K1 workloads and live9443 acceptance are still pending. Local code review only; independent reviewer unavailable.

Restart: continue K1 plan step2 protected credentials/realm seed/manifests/ownership tests, then actual9443 deployment and acceptance. Preserve both existing Compose and K0.


## 2026-12-02 — Kubernetes protected seed and leaf

Added default-dry-run kube_seed.py and kube_tls.py. Separate bundle contains three database passwords and six synthetic-user passwords; fixed UUID subjects, complete synthetic profiles, exact9443 PKCE client,120-second access tokens, no standing realm admin. Exclusive creation and strict validation preserve existing/partial/changed material. Separate3072-bit RSA localhost leaf uses the retained CA with random serial; no CA private key copy or host trust changes. Actual setup repeated unchanged; leaf generation and repeat verification passed, all Compose certificate file hashes unchanged. New paths are Git-ignored. No cluster application resources or9443 listener created in this layer.

Red: missing seed module, then six-test partial-file case failed; corrected explicit refusal. TLS tests failed with missing module. Final `Ran 134 tests in 2.040s` / `OK`; nine new tests cover dry-run, credential uniqueness/stability, seed contract, changed/partial/link refusal and TLS partial preservation. Actual OpenSSL chain/hostname/IP/key checks passed. Existing backend/frontend results remain from the preceding origin milestone; no application behavior changed here. Local review only. Startup import semantics verified against https://www.keycloak.org/server/importExport (existing realms skipped); actual Kubernetes import is pending.

Origin prerequisite5d6f626 pushed and remote full hash verified. Restart: implement guarded manifests and deployment; protected seed and leaf exist and must be preserved. Continue K1 plan step2; no app pods yet.

## 2026-12-02 — K1 deployment in progress

Protected seed/leaf milestone7da70f5 pushed, remote full hash matched. Workload/initializer/ownership runner tests `Ran 149 tests in 2.365s` / `OK`. Twelve manifests accepted in owned-cluster server-side dry-run. First real ordered deployment launched; do not assume complete. Preserve secrets/kubernetes/application/deployment.json resource IDs, private operation material and all PVCs. Unknown existing resources deliberately refuse adoption. Resume by inspecting scoped aggregate pod/job status and finishing actual readiness/9443 acceptance. No port-forward started yet.


## 2026-12-02 — K1 running workloads (recovery gate pending)

Guarded runner created17 owned resources: three immutable Secrets, two ConfigMaps, five ClusterIP Services, one PVC, one PostgreSQL StatefulSet, four Deployments and one initialization Job. All five workloads Ready; initialization succeeded. Actual database aggregate schema6/memberships5/organizations2. Fixed loopback port-forward started; system-trusted https://localhost:9443 readiness passed. No host routing/firewall/default context changed.

Browser: Northstar admin /me200, own tickets200, Cedar403; profile confirmation200, acceptance200/all7checks true, synthetic persistence ticket201. Cedar member /me200, own tickets200, Northstar403, admin onboarding403. Both logins had no alerts and local/session storage0. Kubernetes token at Compose401, Compose token at Kubernetes401; fresh original Compose Northstar login200/correct membership. Normal logout was exercised between Kubernetes users. Ports share the localhost cookie host; tested sequential switching, not independent simultaneous SSO sessions.

Tests: `Ran 155 tests in 2.193s` / `OK`. Backend87/frontend29 remain preceding origin verification, unchanged application source. Twelve manifests accepted by server dry-run before actual creation; runner also dry-runs each create/apply. Image import and repeated-build failures/fixes recorded in docs/troubleshooting/kubernetes-deployment.md. Reviewed actual onboarding screenshot in screenshot index. No exercise completion. Local review only.

K1 remains incomplete pending database backup/restore and pod-restart persistence, forward lifecycle recovery, final evidence/docs. Kubernetes network enforcement/RBAC/telemetry/operator/SAML parity remain later gates; do not infer these from Ready pods.

Restart: both deployments are running (Compose8443/Kubernetes9443). Continue K1 backup/restore, pod restart persistence, forward lifecycle recovery; do not rerun initial setup or replace any material. Current helper scripts and protected deployment.json own17 resource UIDs. Current forward record owns the listener process.


## 2026-12-02 — K1 recovery and Kustomize acceptance

K1 application deployment gate verified. Kustomize base/local overlay renders14 public resources; three immutable private Secrets are generated separately. Runner uses the overlay with recorded content-tagged images and performs server dry-run before mutations. Repeated actual deployment returned workloads_ready=true/resources17 and retained both database count vectors. Source/base agreement test prevents template drift. Root kustomization.yaml is a local-overlay facade; do not apply placeholder image tags directly.

Both database backups restored into new disposable databases with matching counts; archives retained privately. Resolve counts organizations2/tickets1/memberships5/onboarding1/audits3; Keycloak realms2/users6/clients14/credentials6. Successful disposable databases removed. First failed-copy target was verified empty and removed separately. All five workloads restarted and became Ready; PVC UID and both count vectors unchanged. Fresh Northstar login200, retained ticket200/count1, saved handoff200/version2/seven checks/exercise_credit=false.

Actual second web restart tested the revised forward recovery; trusted9443 readiness passed. Live listener inspection returned only127.0.0.1:9443; Compose OIDC ready true. Forward recovery probes a live recorded process, waits for stale kubectl exit, preserves old records/logs and starts a new fixed listener. It refuses to kill a still-running unresponsive process.

Final suite `Ran 165 tests in 1.787s` / `OK`. Backend87/frontend29/Linux10 remain preceding verified runs; their source unchanged by infrastructure packaging/recovery. No invented reruns. Actual aggregate evidence: docs/evidence/kubernetes-k1.json. Reviewed post-restart screenshot: screenshot index. Investigation includes multi-platform import, nondeterministic build index, Windows copy path, stale forward and Kustomize cycle/JSON stream issues. Local review only.

Limits: onehost/onenode; node1.37.0 patch gap; no enforced NetworkPolicy/Secret at-rest encryption; no clean-cluster reproduction; K2-K4 pending. Optional SAML/customer operator cluster extension remains later identity parity work. No learner exercises or production/HA claims. Next: Phase3 API keys, durable outbox, signed local webhooks/retries/dead letters; evolve K2-K4 alongside diagnostics/telemetry/delivery.

Restart: K1 complete within its scoped gate; Compose8443 and Kubernetes9443 live. Preserve private seed/leaf/kubeconfig/deployment ownership, current forward record and backups. Workload milestone0bac5ca pushed/remote hash matched. Finish recovery delivery if pending, then Phase3 design/implementation under existing full-auto authorization.

## 2026-12-02 — Phase3 start

K1 recovery55351e5 pushed; full remote hash matched. New scoped design/plan at docs/superpowers/{specs,plans}/2026-12-02-integrations.md. Next measurable slice is real-DB atomic ticket idempotency/outbox; no Phase3 implementation yet. Existing full-auto authorization applies; no repeated process/design confirmation needed.


## 2026-12-02 — explicit save and stop

Mando requested “Save and stop” and “Create save point.” Implementation is paused; no further live migration or rollout performed. Phase3 draft source includes migration007, optional bounded Idempotency-Key on ticket POST, tenant/principal-scoped hashed keys, original-response snapshots, advisory transaction serialization, atomic ticket/audit/outbox insertion, minimal event payload and forced RLS. Eleven new real-DB tests cover retries/conflicts/concurrency/rollback/scope/header validation/payload/RLS. Existing disposable tenant cleanup now removes owned child rows before tickets. Kubernetes deploy has a schema6 gate to prevent deploying newer API code against its unchanged database.

Red: `11 failed, 87 passed, 1 warning in 9.78s`; after implementation `1 failed, 97 passed, 1 warning in 9.92s` (old disposable-test cleanup hit the new event FK). Final after cleanup correction: `98 passed, 1 warning in 9.68s`. Script suite `Ran 166 tests in 1.981s` / `OK`. Frontend29/Linux10 are prior runs, not rerun for this backend draft. K1 live/recovery evidence remains in docs/VERIFICATION.md.

Not done: final review, live schema7 migration/acceptance, Phase3 screenshot/commit milestone, API keys, webhook worker/receiver and delivery. No external sends or new model services. Existing secrets/certificates/data unchanged; generated K1 material and backups remain private. Both live installations and the owned9443 forward are left running. Do not interpret this checkpoint as completed Phase3 or permission to continue after the explicit stop.


## 2026-12-02 — Phase3 idempotency/outbox live acceptance

Baseline98passed reproduced. Constraint regression2failed/100passed; migration008 fixes missing/null event fields. Final backend `102 passed, 1 warning in 12.42s`; scripts `Ran 166 tests in 2.022s` / `OK`. Existing warning unchanged. Actor-scoped snapshot reads and runtime deletion refusal verified. Frontend29/Linux10 remain prior runs, source unchanged.

Pre-migration Compose backup/restore counts matched. Existing counts3organizations/11tickets/49audits/7memberships preserved through007/008. API rebuilt/recreated, web restarted, OIDC ready true. Actual six concurrent POSTs201/one ticket; conflict409/unassigned403. API/web restart followed by same-key retry201/equal fields; six more retries201/one ID/equal fields. SQL schema8/events1/idempotency1/creationaudit1. One new synthetic ticket/audit/event/snapshot retained. Evidence phase3-idempotency.json and reviewed screenshot indexed. Kubernetes remains schema6/healthy9443; migration gate refuses newer API deployment. No API keys/webhook worker/receiver or exercise credit yet.

Resumed at explicit user Continue. No longer paused. Investigation: docs/troubleshooting/idempotency-outbox.md.


## 2026-12-02 scoped API-key backend

Migration009 and OIDC-admin key management/authentication implemented. Final backend `116 passed, 1 warning in 15.41s`; scripts `Ran 166 tests in 1.948s` / `OK`. Live backup/restore passed and preexisting row counts unchanged through migration/restart. Trusted login200; issue201, four concurrent writes201/one ticket, read200, forbidden route/tenant403, metadata excludes credentials, revoke204 then401. One revoked fixture key and synthetic ticket retained. See phase3-api-keys evidence and investigation. No UI/worker/Kubernetes parity yet. Next: save/push backend milestone, API-key management UI, then signed durable local delivery.


## 2026-12-02 API-key management UI

Frontend34passed after test-first empty204 parsing fix. Rebuilt/recreated web, OIDC ready; actual Northstar create/dismiss/revoke passed, empty browser storage, no alerts. Both synthetic fixture keys revoked. Reviewed desktop/mobile captures indexed,390px no overflow. Backend milestone92e01c0 remote verified. Next signed local delivery/worker and remaining Phase3/Kubernetes parity.


## 2026-12-02 webhook protocol foundation

API-key UI763ff7a remote verified. No-send webhook protocol implemented test-first, backend `135 passed, 1 warning in 13.91s`. Exact-byte HMAC/timestamp/event binding, bounded strict payload/header parsing and fixed private destination; no network implementation/runtime secret/data changes. Next: durable delivery queue/leases/retries/receipts with isolated roles, then private runtime setup and actual signed delivery/reset acceptance.


## 2026-12-02 durable delivery storage foundation

Protocol0231007 pushed/remote verified. Migration010/DeliveryStore/ReceiptStore tested against ephemeral PostgreSQL: `143 passed, 1 warning in 16.22s`; scripts `Ran 166 tests in 3.062s` / `OK`. Concurrent claims/receipts, leases, bounded attempts, dead letters and role/RLS checks pass. Source/test only: live Compose schema9/Kubernetes6 unchanged; no worker/receiver/signing credentials/live sends. Next: receiver HTTP validation and worker no-send/transport capability, protected runtime setup, backup-backed migration010, real signed delivery/retry/dead-letter/reset acceptance.


## 2026-12-02 receiver/transport/config foundation

Storage d408f42 pushed/remote verified. Receiver signed-request/durable receipt boundary, opt-in fixed transport and strict runtime config loader pass `160 passed, 1 warning in 17.74s`. Raw-header fix after1failed/152passed documented in verification. Network calls are mocked in transport tests; receiver uses in-process HTTP plus real ephemeral DB. Live Compose9/Kubernetes6 unchanged. Next protected config generation, scoped role setup, runtime entrypoints/Compose dry-run/start, backup/migration010 and actual local delivery/retry/reset validation.


## Webhook runtime work in progress

Runtime source/tests pass backend163/scripts171. Starting private services with all subscriptions disabled after backup/restore and migration010; acceptance not yet claimed. Existing secret/certificate file hashes privately recorded for preservation check.


## 2026-12-02 live private webhook runtime

Foundation cfc511c remote verified. Runtime/config/operator layer final backend165/scripts172/frontend34. Protected stable credentials, backup/restore, migration010, no-port private services.31existingsecret/certfiles unchanged. Explicit Northstar enable delivered2; duplicate200/no receipt increase, tampered/stale401. Receiver outage:new ticket201 then dead5/network_error. Recovery retry sameevent delivered, auditedonce. Restartpersisted3deliveries/3receipts/0dead, workershealthy; duplicatedeliveryafterrestart unchangedreceipts. See phase3-webhooks evidence/investigation. Northstar remains enabled; Cedar/Harbor disabled/unsubscribed. Private HTTP is unencrypted; receipts/queue retention currently unbounded. No learner credit. Next UI delivery status/Postman, KubePhase3parity, diagnostics/K2 and remainingroadmap.


## 2026-12-02 tenant delivery status

Runtime c315b93 pushed/remote verified. New admin-only tenant metadata endpoint and live delivery view: backend `167 passed, 1 warning in 19.66s`; frontend37passed. Rebuilt/recreated API/web, OIDC ready; trusted API200/3acknowledged/0otherstates and forgedtenant403. Reviewed desktop/mobile captures. Source/Compose schema10; Kubernetes6 still gated. Next Postman integrations acceptance and Kubeversionedmigration/parity, then remainingroadmap.


## 2026-12-02 Postman integration acceptance

Delivery dashboard2b26427 remote verified. OIDC-only16request integration profile implemented test-first; scripts175testsOK. Actual pinnedCLI1.96.0:16requests/16assertions/zero errors. Both temporary keys revoked; aggregateSQL4keys/4revoked/0active/4delivered/4receipts. Browserhandoff and extra download copy removed; no rawreports committed. See phase3-postman evidence. Compose integration acceptance now includes actual signing/replay/retry/reset/UI/Postman; Kubernetes remains schema6 and needs versioned migration/parity before applying current images. Next KubePhase3parity, diagnostics/K2, observability/K3, simulator, customer scenarios and release/K4.


## Kubernetes integration upgrade underway

Postman e0066cf pushed/remote verified. Explicit upgrade module tests182passed/scriptsOK, source-only checks passed. Starting backup-backed retained-cluster schema6→10 upgrade via migrate-v10; completed initialize-v1 preserved. No live upgrade success claimed yet. Protected existing file hashes privately recorded before work. Next verify migration/data counts, newprivateworkloads,9443recovery and actual browser/delivery acceptance.


## 2026-12-02 Kubernetes schema10 rollout

Versioned migrate-v10 completed; original initialize-v1 unchanged. Both database backups restored into disposable targets with matching counts. API/web and private webhook services ready; trusted9443 OIDC Northstar login200, integration metadata200/disabled/zero deliveries and correct X-Resolve-Tenant Cedar403. All26 protected files unchanged. Scripts184testsOK; backend167/frontend37 prior runs. Image field ownership and omitted default mount field regressions fixed; see troubleshooting/kubernetes-integrations.md. Port-forward archive recovery retained old files. No subscriptions enabled or delivery acceptance claimed. Next: scoped Kubernetes operator and real API-key/delivery/recovery checks; then roadmap4–8/K2–K4.


## 2026-12-02 Kubernetes integration acceptance

Scoped dry-default webhook operator added;5new tests first failed on missing module, then full scripts `Ran 208 tests in 7.652s` / `OK`. Actual Northstar enable/repeat-no-change/disable/enable and dead-only retry audit4changes. APIkey201/ticket201/replay201same/conflict409/tenant403/route403/revoke204/revoked401. Signed delivery, duplicate200/wrong401/stale401; receiver outage reached dead5/network_error, same-event retry delivered; both workloads restarted ready and receipts remained2. Final3tickets/1revokedkey/0active/2events/2delivered/2receipts/0dead. Saved onboarding handoff200; Compose trustedreadiness200;26protected files unchanged. Reviewed actual9443 screenshot. See evidence/kubernetes-integrations.json; no learner exercise credit. Next Phase4/K2; fresh Kubernetes bootstrap and remaining release gates still pending.


## 2026-12-04 structured diagnostic foundation

Shared fixed-target Python DNS/TCP/TLS/HTTP engine with PowerShell/Bash launchers, dry default, explicit projectCA, no redirect/body/credentials,3second sockets/20second worker deadline. Test-first engine/wrapper and review regression fixes; full `Ran 206 tests in 6.121s` / `OK`. Real isolated loopback TLS/HTTP fixtures pass; both shells report matching DNS pass/TCPrefused for retained8443/9443. Docker pipe absent/service stopped; no container or host changes. Asked permission to start shared Docker Desktop (can restart unrelated containers); no reply received yet.26protectedfiles unchanged. Browser capture unavailable; no new screenshot. See DIAGNOSTICS.md, evidence/diagnostics-host.json and troubleshooting/diagnostics-foundation.md. Positive live checks and isolated fault targets/K2 remain pending; no learner credit.


## 2026-12-05 approved Docker startup and live diagnostics

Docker Desktop startup explicitly approved and completed. Retained Compose services auto-recovered; initial readiness503 became200 as identity warmed up. Owned Kubernetes verify:1Ready node/16Ready active pods, namespace/CA/limits preserved. Saved forwarding PID had been reused by unrelated Python executable; no termination. Added Windows image lookup and conservative stale-record recovery, red regression then `Ran 208 tests in 7.652s` / `OK`; native self-process executable lookup also passed. Archived old forwarding record/log and started owned loopback9443 forward; system-trusted readiness true.

Both PowerShell/Git Bash targets now exit0 with DNS resolved/TCPconnected/TLSverified/HTTPready. Actual evidence diagnostics-recovery.json and reviewed report screenshot saved. Compose15tickets/4keys/0active/4deliveries/4receipts/0dead; Kubernetes3tickets/1key/0active/2deliveries/2receipts/0dead; bothschema10.26protected files unchanged. No fresh login/customer transaction or learner exercise claim. Next isolated diagnostic targets and K2; full project remains incomplete.


## 2026-12-05 isolated faults and internal probes

Added private bounded HTTP target with local-exec modes, fixture/internal one-shot probes and dry-default guarded operator. Test-first implementation and review correction; full scripts `Ran 217 tests in 9.672s` / `OK`. Actual17records cover baseline/fourfaults/fourresets/closedTCP/missingDNS/fourinternalprobes/twogateways. Finalresethealthy;26protectedfiles unchanged. No application fault injection or learner credit. Runtime guard review/fix documented in troubleshooting/isolated-diagnostics.md. Next save/push layer, then K2 scoped diagnostic RBAC; observability, real exercises/customer scenarios and release gates remain.


## 2026-12-05 K2 diagnostic authorization

Isolated diagnostics ecfbeea pushed and remote verified. Added exact namespace-only diagnostic-reader SA/Role/Binding, tokenautomountfalse, no persistent tokens/workload changes. Test-first plus fresh review corrections; full scripts `Ran 224 tests in 8.411s` / `OK`. Actual install/repeatUIDpreservation and7authorization casespassed. Bothgatewaysready;26protectedfiles unchanged. See evidence/kubernetes-diagnostic-rbac.json and troubleshooting/diagnostic-rbac.md. No learnercredit/fullK2claim. Next save/push, then remaining K2 controls/faults and roadmap5–8/K3–K4.


## 2026-12-06 namespace quota and Restricted admission

User reaffirmed work through project completion and actual testing without routine approval stops. Baseline224tests reproduced; gatewaysready. Exactlab-budgetquota and Restrictedv1.37 namespace policy installed; no pod rollout. Fresh review corrections and realfixture schemafailure fixed test-first. Final `Ran 234 tests in 9.007s` / `OK`;5liveadmissionchecks pass;9existingpods audited/preservedUIDs,quotaUIDpreserved,26protectedfiles unchanged,bothgatewaysready. See evidence/kubernetes-namespace-policy.json and troubleshooting/namespace-policy.md. No fullK2/learnercredit. Next continue K2 operational/CNI plus observability and remaining roadmap; goalactive.


## 2026-12-06 request telemetry foundation

Per-app officialPrometheusclient, boundedlabels/latencyhistograms/starttimestamp and safestructuredrequestlogs. Allfour gatewayconfigs deny/internal;APIlogrotation5MiB/3files. Unexpectedexceptions generic500; DB503/rollbackbehavior verified. Finalbackend `175 passed, 1 warning in 22.47s`; scripts `Ran 236 tests in 7.583s` / `OK`. Frontend37/Linux10priorruns. ComposeAPI/web rebuilt/restarted; actualcounterdeltas3/2/1,3public404s,Redisoutage503/metric/log/reset200,42JSONrecords/6IDs/canariesabsent. Recoverypreviewsequencingfailure fixed and actualrerunpassed; see troubleshooting/request-telemetry.md.26protectedfiles unchanged,bothgatewaysready;postgres-teststopped. Kubernetes retainspriorAPIbuild, telemetryparitypending. Nextcentralmonitoringstack thenremainingroadmap. No learner/fullprojectcredit.

Officialrelease research saved privately in artifacts/telemetry-release-research.json: Prometheus latest3.16.0 (officialdownload also lists LTS3.13.6), Grafana13.3.2, Loki3.7.11, Tempo3.1.1, collector0.166.0. These are researchonly, not installed/tested selections; verify compatibleconfig and immutableimage digests beforeuse. Grafana OSS uses grafana/grafana (grafana-oss repository no longer updated from12.4).


## 2026-12-06 private metrics stack

Pinned Prometheus3.16.0/Grafana13.3.2, private scrape network, localhost HTTPS dashboard, stable protected credentials and provisioned four-panel dashboard. Test-first and fresh review corrections; final scripts `Ran 248 tests in 8.898s` / `OK`. Actual promtool configuration/rules passed. Anonymous dashboard401, authenticated dashboard/query passed; actual API stop fired ResolveAPIDown, recovery cleared it. Restart retained13 history samples including up0/1 and both credentials.26 original protected files unchanged; both gateways ready. Reviewed actual Grafana capture. Internal-only network prevented Docker publication; dedicated project monitoring-edge network fixed this without host network changes. See troubleshooting/metrics-stack.md. Retention configured3d/1GiB, expiry/pressure drill not completed; no learner credit. Next remaining observability and roadmap, then final verified PDF guide.


## 2026-12-06 explicit OTel source layer

SDK/exporter1.46.1 exact hash locks, per-app providers, fresh API root/context-safe DB child spans and correlated safe logs. Fixed opt-in collector transport, bounded batching, no SQL/payload/exception data or client trace context. Test-first missing module and span-kind regressions; fresh review exposed raw exporter diagnostic echo, fixed after2redtests. Final full backend `184 passed, 2 warnings in 20.73s` including actual isolatedDB parentage; scripts `Ran 248 tests in 8.362s` / `OK`.26protectedfiles unchanged, bothgatewaysready, postgres-teststopped. Existing live services not rebuilt for this source slice; exporter disabled default. No screenshot/UI change or learner credit. See troubleshooting/otel-instrumentation.md. Next private collector/Loki/Tempo deployment and full request correlation, then remaining roadmap/finalPDF.
