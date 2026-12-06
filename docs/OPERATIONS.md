# Infrastructure checks and monitoring runbook

This is the operator's guide to **what to check, what the result proves, and what to do next** at each layer of Project Resolve. It describes the implemented core at commit `dd2e28a`; the target architecture includes services that are not deployed yet. Use [test coverage](TEST_MATRIX.md), [security controls](SECURITY.md), and [recorded verification](VERIFICATION.md) alongside this guide.

## Start here: three different kinds of evidence

The optional [Linux Operations layer](LINUX_OPERATIONS.md) adds a separate internal-data-network vantage, fixed-target Bash probes and a disposable permissions demonstration. It does not replace host ingress or customer workflow verification.

- **Health check:** can a process or dependency answer a narrow request now?
- **Functional verification:** can an authorized customer complete a real transaction, while another tenant is denied?
- **Monitoring:** collect signals over time and detect a change. Current monitoring is Docker health polling plus operator-requested checks/log inspection. There is no historical metrics store, alert delivery or unattended response yet.

The dashboard opens in demo mode. Its fixture counts and topology are not monitoring evidence. Connect the local lab to see actual service checks; readings update on connection/refresh and show a check timestamp. Do not present an old reading as current health.

## Layer-by-layer coverage

| Layer | Current check/signal | What a pass proves | Failure interpretation / next check | Security evidence |
|---|---|---|---|---|
| Windows / WSL2 / Docker engine | H1: engine reachability and WSL state; H2: container resource snapshot | Host virtualization/container platform is available at inspection time | If Docker is unreachable, application results are inconclusive; inspect Docker Desktop/WSL before app configuration | No host firewall/routing changes or public exposure are part of the project |
| Compose / process lifecycle | H2: project `ps`; migration exit status; restart counts when investigating | Required processes run; DB/cache/API have configured health checks | `running` alone does not prove readiness; inspect H3 and project logs | Explicit project name, scoped helper and fixed service targets |
| Network / ingress | H2 publication list and H3 HTTP requests from host loopback | Host → NGINX → API path responds; only intended port is published | Connection refused: check binding/process. Gateway failure: compare direct API probe H4 with H3 | Only 127.0.0.1:8088 published; internal data network; no host networking/socket mount |
| NGINX / browser boundary | H3 response headers, H5 config test, H6 gateway access logs | Syntax is accepted; HTTP route and response headers work | 502/504: inspect API health and upstream timings; syntax pass does not prove upstream connectivity | CSP, frame denial, nosniff, referrer policy, non-root/read-only web runtime |
| React / static deployment | Browser load, ticket controls, demo/live labels, Pages subpath refresh | Assets render and selected interactions work | Blank screen: inspect asset requests/console; do not infer backend failure from frontend alone | No bundled secrets; API client rejects public-origin/bootstrap and cross-origin use |
| FastAPI | H3 live/ready, H4 internal live probe, request logs | Live proves request handling; ready checks PostgreSQL table access and Redis PING | Live 200 + ready 503 means dependency readiness failed; inspect per-service result | Input validation, bearer requirement, tenant binding, no-store, sanitized API logger |
| Authentication / tenant context | Automated negative tests and functional smoke | Missing/wrong credentials denied; tenant headers cannot grant membership; cross-tenant objects denied | 401: credentials/bootstrap state. 404 with another tenant: expected denial, not necessarily missing data | Local bootstrap only; Keycloak/user-level RBAC is not implemented |
| PostgreSQL / schema / isolation | H7 pg_isready, migration version, role/RLS metadata; integration suite | Listener/schema metadata exist; test suite proves selected isolation/write paths | Healthy listener with failed transactions: inspect app errors, locks and permissions without exposing query contents | Non-owner runtime role, FORCE RLS, transaction-local tenant scope, separate migration credentials |
| Persistent storage | Named volume declaration; real smoke with API restart | A ticket survives API process restart | This does not test host failure, volume corruption or backup restore; do not delete volumes to troubleshoot | No volume deletion in normal recovery; no verified backup system yet |
| Redis | H8 PING and readiness dependency result | Redis responds to a command | PING does not prove cache correctness, queue delivery or persistence | No published port; internal data network. No Redis ACL/password is configured yet |
| Audit / evidence | Ticket mutation inserts audit row in the same DB transaction; H7 aggregate inspection | Mutation history can be inspected without dumping customer payloads | Audit record completeness/immutability needs dedicated tests; currently not independently assessed | Runtime role can insert/select but is not granted update/delete on audit table |
| Dependencies / build | Hash locks, npm lock, image digests, deterministic container builds | Selected artifacts resolve/build and tests pass together | A reproducible build is not a vulnerability/license audit | Pinning and secret-excluding Docker context; automated scanning remains open |
| Recovery | Scoped dry-run → recover → functional smoke | Tested process recovery preserves ticket data and restores a working route | Capture evidence first; if recovery fails, stop and investigate rather than prune/reseed | Scope regression prevents inherited project-name override |

## Read-only checks

Run from `D:\FDE\Project-Resolve`. Commands below assume the default port 8088; substitute the configured port if changed. Docker commands may require normal Docker Desktop access outside an agent sandbox. Never dump `.env`, full container environment, or rendered Compose configuration into evidence; use `config --quiet`.

### H1 — host and engine

```powershell
docker version --format '{{.Server.Version}}'
wsl --list --verbose
python scripts/lab.py preflight
```

Expected: engine version, intended distributions available, and `Compose configuration valid; project scope is project-resolve`. WSL state is an observation, not permission to restart unrelated distributions. Preflight validates Compose configuration; it does not run functional checks. The start helper separately checks its configured port before starting.

### H2 — processes, published ports and resource usage

```powershell
docker compose --project-name project-resolve ps --format '{{.Service}} {{.State}} {{.Health}} {{.Ports}}'
docker compose --project-name project-resolve ps --all migrate
docker stats --no-stream --format '{{.Name}} {{.MemUsage}} {{.CPUPerc}}' project-resolve-api-1 project-resolve-postgres-1 project-resolve-redis-1 project-resolve-web-1
```

Expected: API/PostgreSQL/Redis running healthy; web running with `127.0.0.1:8088->8080/tcp`; migration exited 0. The web service has **no dedicated Docker healthcheck**, so verify HTTP separately. `5432/tcp` or `6379/tcp` without a host mapping is not public publication. Memory/CPU output is one snapshot; retain repeated samples before calling something a trend.

Current configured health intervals: PostgreSQL and Redis every 3 seconds (3-second timeout, 20 retries); API every 10 seconds (9-second Docker timeout, 6 retries). These are probe settings, not measured outage-detection SLAs. `unless-stopped` is configured for core services; no separate remediation loop responds to unhealthy status.

### H3 — end-to-end HTTP and headers

```powershell
Invoke-RestMethod http://127.0.0.1:8088/health/live
Invoke-RestMethod http://127.0.0.1:8088/health/ready | ConvertTo-Json -Depth 5
$response = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8088/health/live
$response.StatusCode
$response.Headers['X-Request-ID']
$response.Headers['Cache-Control']
$response.Headers['Content-Security-Policy']
$response.Headers['X-Content-Type-Options']
$response.Headers['X-Frame-Options']
```

Expected: live `alive`, ready `ready`, three healthy entries, HTTP 200, an API request ID, `no-store`, same-origin CSP, `nosniff` and `DENY`. On readiness 503, PowerShell may throw; inspect the HTTP status and response body rather than treating the exception as a separate failure. These unauthenticated checks do not test authorization or ticket writes.

Alternative wrappers: [PowerShell readiness probe](../scripts/diagnose.ps1) and [Bash readiness probe](../scripts/diagnose.sh). Both target loopback, include capture time/vantage, and return failure on an unsuccessful request. Run Bash where its loopback reaches the published host port; a WSL namespace is not automatically the Windows host. Do not change host networking to make a probe pass.

### H4 — distinguish API failure from reverse-proxy failure

```powershell
docker compose --project-name project-resolve exec -T api python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/live',timeout=5).status)"
```

Internal 200 with failed H3 points to the ingress/network path. Both failing points first to API/process state. Do not publish port 8000 as a workaround; it is intentionally internal.

### H5 — proxy configuration and runtime restrictions

```powershell
docker compose --project-name project-resolve exec -T web nginx -t
docker compose --project-name project-resolve exec -T api id
docker inspect --format '{{.HostConfig.ReadonlyRootfs}} {{.Config.User}}' project-resolve-web-1
```

Expected: NGINX syntax/test successful; API UID 10001 (`resolve`); web output `true nginx`. The narrowly formatted inspect avoids exposing container environment secrets. Read-only root filesystem applies to web, not every container; web uses writable `/tmp` tmpfs.

### H6 — request/error evidence

```powershell
docker compose --project-name project-resolve logs --since 10m --tail 100 api web
```

API lines contain request ID, method, status and duration in milliseconds. Gateway access lines contain their own request ID, method, status and duration in seconds. Match the **API response's X-Request-ID** to API logs. NGINX and API currently generate different IDs; cross-layer ID propagation and distributed traces are not implemented. Use timestamps/status while investigating the gateway, and state that correlation is provisional.

The custom access/application formats omit query strings, request bodies and credentials. **Do not assume all logs are sanitized:** NGINX error logs, dependency errors and future diagnostic exports may contain request details. Review locally before publishing. No log rotation/retention policy is configured by the project yet; bounded `--tail` controls retrieval, not stored log growth.

### H7 — database availability, schema and security metadata

```powershell
docker compose --project-name project-resolve exec -T postgres pg_isready -U resolve_admin -d resolve
docker compose --project-name project-resolve exec -T postgres psql -U resolve_admin -d resolve -c "SELECT version FROM schema_migrations ORDER BY version;"
docker compose --project-name project-resolve exec -T postgres psql -U resolve_admin -d resolve -c "SELECT rolname,rolsuper,rolbypassrls FROM pg_roles WHERE rolname='resolve_app'; SELECT relname,relrowsecurity,relforcerowsecurity FROM pg_class WHERE relname IN ('tickets','audit_events');"
```

Expected: accepting connections, migration 1, runtime superuser/BYPASSRLS both false, RLS and FORCE RLS true for both tables. These privileged metadata checks are **not isolation tests**: the admin account bypasses normal application restrictions. Run the runtime-role tests in [TEST_MATRIX.md](TEST_MATRIX.md) to verify enforcement.

Optional read-only investigation queries (run against the same lab database; do not dump SQL text or customer payloads):

```powershell
docker compose --project-name project-resolve exec -T postgres psql -U resolve_admin -d resolve -c "SELECT state,wait_event_type,count(*) FROM pg_stat_activity WHERE datname=current_database() GROUP BY state,wait_event_type; SELECT action,count(*) FROM audit_events GROUP BY action;"
```

Interpret active waits and audit counts in context; these queries have no universal passing count. Any lock-removal action is separate and must target a proven lab-owned session. Never terminate arbitrary sessions.

### H8 — Redis availability

```powershell
docker compose --project-name project-resolve exec -T redis redis-cli ping
```

Expected: `PONG`. Redis currently participates in readiness, not ticket caching or a delivery queue. It has a 64 MB configured maxmemory with allkeys-lru and persistence disabled; durable records belong in PostgreSQL. The container limit is 128 MiB. Do not use `FLUSHALL` as a health check.

## General verification and recovery

| Level | Command | Side effects | Acceptance |
|---|---|---|---|
| Configuration | `python scripts/lab.py preflight` | Read-only validation | Exit 0; no secrets printed |
| Automated contracts | `python scripts/lab.py test` | Builds/starts project test services; writes isolated test DB; uses shared project Redis for PING | Backend and frontend suites pass; retain exact output |
| Lifecycle/log safety | `python -m unittest discover -s scripts -p test_safety.py` | Mocked commands/static config reads | Both tests pass |
| Live workflow | `python scripts/smoke.py` | Creates/updates/retains one synthetic ticket in live lab | 7 checks pass; not an exercise completion |
| Restart persistence | `python scripts/smoke.py --restart` | Same writes plus API restart | 8 checks pass, including post-restart read |
| Recovery | `python scripts/lab.py recover --dry-run`, then `python scripts/lab.py recover`, then smoke | Restarts project services; preserves volumes; migration applies only unapplied numbered files | Readiness and business flow pass; compare evidence before/after |

Capture logs before recovery when possible. A dry-run currently reports fixed scope and intended action; it is not a comprehensive capability or permission test. Test profile services can remain after the suite; stop the unused test DB with `docker compose --project-name project-resolve --profile test stop postgres-test`. Do not stop core Redis while the live lab is in use.

## Operator routine and escalation

At session start, run H1–H3. Before a demo, also check a real customer transaction and the correct demo/live label. After a change, run affected tests plus the full relevant suite; rebuild/restart changed services before live checks. During an issue, capture timestamp, vantage, layer, request ID, expected/actual output and hypothesis before making a repair.

Suggested investigation triggers, **not configured alerts**: readiness fails, restart count rises, latency differs materially from the observed baseline, resource use approaches its configured limit, unauthorized data is returned, or schema/policy metadata differs from the committed design. For suspected cross-tenant access, stop the affected demo and preserve evidence; do not broaden privileges. For host-wide issues, leave unrelated workloads alone and escalate to the operator.

Future monitoring acceptance: deploy Prometheus/Grafana/Loki/OTel and trace storage; prove one real failure appears in metrics/logs/traces; set retention and cardinality bounds; establish measured baselines; test alert delivery only after explicit authorization. SSO, webhooks and incident adapters must each gain checks, tests and security rows before being called operational.

## Portfolio explanation and evidence record

“I separate process health, dependency readiness and customer transactions. I first check the host and container boundary, then ingress and application behavior, then database/cache dependencies. I test tenant isolation both through HTTP and directly with the restricted database role. A passing PING is not proof of customer success, so I also run a persisted transaction across an API restart. I retain outputs and document where monitoring or security coverage is still incomplete.”

For each demonstration record: date/timezone, commit, environment/vantage, layer/check ID, exact command, exit code, sanitized output, interpretation, limitations and evidence path. Store raw output under ignored `artifacts/`; publish only reviewed extracts. Link screenshots only when they show the relevant state; a topology picture is not proof of network reachability.


## Organization configuration checks

Use the [configuration guide](ORGANIZATION_GUIDE.md) for the UI/API acceptance sequence and schema checks. Verify the token-bound profile, save with its last-read version, refresh, verify the default on a new ticket and check the other tenant remains unchanged. A 409 is a stale-write signal: preserve the draft, refresh and compare. Do not automatically retry against a newer version. A successful save is not enterprise onboarding completion.

During an API restart, NGINX can briefly return an HTML 502 page. Diagnostic clients must inspect HTTP status/content before assuming JSON and use bounded readiness retries. Save a recovery checkpoint before changing configuration for a smoke test; restore with optimistic version checking so a concurrent operator edit is not overwritten. Readiness now checks access to both tickets and organizations tables plus Redis; it still does not prove customer write/audit behavior.

## Local Postman acceptance

Follow [POSTMAN.md](POSTMAN.md): dry-run, capability check, then explicit run against the local lab. Expected: 14 requests and assertions, zero errors, exit 0. The run creates one synthetic ticket and one same-value configuration revision. A missing summary or nonzero exit is a failed verification; diagnose readiness/version/configuration before retrying. Do not share raw reports. Cleanup, conflict handling and credential controls are documented in that guide.

## Optional TLS gateway

Follow [TLS lifecycle and recovery](TLS.md). Run `python scripts/tls.py verify --run`; expected two healthy HTTPS endpoints and both negative trust/hostname checks rejected. Check tools and existing certificate access before changing services. Do not regenerate material. Base-only web recreation can remove the overlay; use TLS disable/enable with dry runs for scoped recovery. HTTP remains available during this milestone. Browser trust and OIDC remain pending.

## Private identity service

Use [Keycloak workflow](KEYCLOAK.md): default dry run, protected setup, preflight, application backup/restore drill, start, repeated provision and verify. Expected all realm/client/issuer/JWKS flags true with auth_cutover false. Keycloak container running status is not a healthcheck; use explicit operator verification. Include base/TLS/identity overlays for lifecycle to preserve network attachments. Do not remove the intentional Keycloak orphan reported by base-only test commands. Identity restart preserves its PostgreSQL database; credential/realm drift requires inspection, not reset. Report-server cleanup must verify the actual port has no listener.


## Identity application integration

Run `python scripts/identity.py preflight --run`, `verify --run` and `verify-gateway --run`; expect configuration validity, realm/client/issuer/JWKS flags and gateway flags true with eight denied routes. `python scripts/tls.py verify --run` must retain the saved CA fingerprint and reject wrong-host/untrusted-CA handshakes. Rebuild/restart API and then web using compose.yaml + compose.tls.yaml + compose.identity.yaml before live validation; never remove intentional identity containers as orphans.

Before `users` or `migrate-api`, inspect the matching `--dry-run`; `--run` retains a protected database dump, restores it to a disposable database, compares selected row counts and drops only that temporary database. This checks restore/count consistency, not a complete disaster-recovery procedure. Never delete persistent volumes, reset fixture passwords or roll migration 003 back destructively. Runtime credentials and retained backups remain ignored.

The public `/api/v1/auth-config` reports bootstrap on the deployed increment. OIDC-mode production cutover remains pending, so do not change auth flags manually as an unverified shortcut. Windows current-user CA import was approved but is waiting on the OS Security Warning; trust is not yet verified.


## Guarded auth transition commands (2026-12-02)

`python scripts/auth_mode.py oidc --dry-run` describes the exclusive mode change without reading credentials or contacting services. `--run` first requires normal system TLS trust and the private realm contract, validates Compose, backs up/restores both databases, records the nonsecret selected mode, then recreates API followed by web. The OIDC overlay removes bootstrap credentials from the API runtime without editing .env and redirects HTTP to the fixed https://localhost:8443/ root. Verification checks mode/readiness, rejects both retained bootstrap tokens and tests an untrusted Host redirect. This is infrastructure verification, not completed browser acceptance.

Explicit recovery: `python scripts/auth_mode.py bootstrap --dry-run`, then `--run`. It retains credentials/data, uses the TLS-only proxy with no Keycloak upstream and does not require Keycloak login or OS trust. Both database backups still require PostgreSQL to be reachable. A failed OIDC transition never automatically switches to bootstrap; mode intent remains recorded even after a partial failure.

`secrets/identity/auth-mode.json` is a nonsecret, ignored mode record. While it selects oidc, legacy lab.py, tls.py and identity.py up/start/restart operations fail closed; use the mode-aware command for recreation. Do not delete the marker or manually run base-only Compose to bypass this guard. Direct Docker commands cannot be prevented by these wrappers. The mode command uses no-build, so build reviewed images explicitly with all four overlays before redeployment. Bootstrap recovery intentionally removes browser identity routes until the next OIDC transition.

Actual OIDC cutover remains blocked by the approved Windows trust dialog. Do not represent mocked control-flow tests or syntax checks as a successful real OIDC transition.


## Active OIDC deployment checkpoint

The Windows trust gate has passed and live OIDC is enabled. Run identity.py verify --run and verify-gateway --run; the latter now expects fixed-origin HTTP redirect in OIDC mode, HTTP denial only in the earlier identity/bootstrap gateway. Use auth_mode.py oidc for recreation and all four overlays for builds; base-only lifecycle commands are blocked by the mode marker. Existing CLI smoke/Postman bootstrap workflows are historical evidence, not OIDC acceptance.

Audience repair is explicit: identity.py audience --dry-run then --run. It backs up/restores identity data and only changes the recognized old audience mapper to a custom API audience. It does not rotate credentials or replace the client. First login may require synthetic profile fields; use .invalid addresses. Logout now sends a fixed-endpoint POST to keep the ID hint out of URLs. See VERIFICATION.md and troubleshooting/identity-integration.md for actual results and remaining 2A gates.


Outage recovery follow-up: private identity/API recovery alone was insufficient. Public discovery returned502 after Keycloak stop/start; restarting web refreshed NGINX's static upstream resolution. Include gateway restart and public discovery/login checks after identity networking changes. This is a required recovery ordering step; dynamic upstream resolution is not implemented.


## Realm-scoped operator and retained bootstrap recovery material

`identity.py operator-setup --dry-run` then `--run` creates service.json once, backs up/restores identity data, provisions the fixed service-only client, verifies resolve administration/master denial, and activates service login. Repeat preserves its secret and refuses conflicting clients or roles. Active service authentication never falls back to bootstrap. `verify-operator --run` checks current access/capabilities.

`retire-bootstrap --dry-run` then `--run` verifies service administration before disabling the exact configured master bootstrap account, preserves its record/password and confirms credential rejection. OIDC overlay clears bootstrap environment values in Keycloak. Existing runtime.env is retained unchanged for recovery evidence; app API/web never receive the service secret.

If retirement succeeded remotely but saving local state failed, use explicit `reconcile-retirement --dry-run` then `--run`. It checks fresh service capabilities and rejected old credentials, then records retirement. It reports disabled_state_verified false because the scoped service cannot read master. It never resets credentials or re-enables an account. Loss of the service operator requires the official offline bootstrap-admin recovery procedure with backup and a new temporary account; destructive DB restore is not automatic. See troubleshooting/operator-retirement.md.

## OIDC redirect and PKCE negative checks

Run `python scripts/identity_redirects.py --dry-run`, then `python scripts/identity_redirects.py --run`. Six fixed local authorization requests must reject external/lookalike, HTTP and unregistered-path callbacks plus missing/plain PKCE. The client never follows redirects, sends credentials or changes identity configuration. It requires normal system CA trust. Output is aggregate only; failures withhold raw response details.

The negative suite first requires the valid S256 request to display the login form, preventing a broken client or callback configuration from falsely satisfying all denials.

## Retained signing-key drill

Use `python scripts/identity.py rotation-prepare --dry-run`, then `--run`; repeat for rotation-activate and rotation-reset. `rotation-status --run` is read-only. Each mutation backs up/restores the identity database first. Prepare retains one named RS256 fixture at priority -100 and recovery metadata in resolve realm attributes. Activate changes only fixture priority; reset restores priority -100 and requires the recorded original signer to be active. Never remove keys or clear recovery attributes to bypass checks. After interruption, run status and explicit reset; failed backup must be resolved before mutation. A second prepare can reconcile an exact resting fixture created before metadata save; partial metadata is refused.

Fresh browser tokens must overlap within120 seconds plus clock tolerance. Verify old/new API200 and both public keys, reset in recovery path, then verify baseline. See [investigation](troubleshooting/key-rotation.md). Existing inactive fixture remains available for signature verification; this is not a compromised-key revocation procedure.

## OIDC operational tooling

Follow [Postman/OIDC handoff instructions](POSTMAN.md). Use default dry-run first; real smoke requires --oidc --run (plus --restart for persistence). One browser handoff serves one consumer and is removed. The API remains authoritative for token validity and membership. Existing bootstrap commands refuse OIDC mode. After interrupted browser capture, remove only the transient tool-tokens.json, never users.json/service.json/runtime.env.

Topology now labels the canonical HTTPS8443 ingress. HTTP8088 remains only the fixed-root redirect in OIDC mode. Validate real readiness separately from diagram labels.

Fresh `lab.py setup` now writes RESOLVE_BOOTSTRAP_ENABLED=false. Existing environments remain byte-for-byte unchanged. Foundation startup does not grant customer access; complete identity/TLS and explicit trust-checked OIDC transition. Recovery remains an explicit separate mode.

## Onboarding server layer

OIDC customer administrators use GET /api/v1/onboarding, PUT /api/v1/onboarding/profile with current organization version, POST /api/v1/onboarding/accept with confirmed version, then GET /api/v1/onboarding/handoff. Acceptance records actual API/DB/Redis/identity checks plus authenticated assigned administrator and current profile confirmation. A settings update invalidates acceptance by version comparison; rerun confirmation/checks. Failed dependency checks persist failed evidence when DB remains reachable; DB outage returns503 without a fabricated saved result. Migration004 adds forced-RLS onboarding_state; apply only after backup/restore, then rebuild/restart API. Wizard UI follows separately.

## Customer onboarding wizard

Sign in as the assigned administrator, select Onboarding, review profile/timezone/severity, Confirm settings, Run acceptance checks, then View handoff. Confirming settings increments the organization version and audits it even if values are unchanged. A later Organization save requires fresh confirmation and checks. Reload onboarding refreshes saved evidence. Member/support/bootstrap/demo views offer no acceptance controls. Saved checks have a timestamp; they are not continuous health. Service cards have an independent refresh timestamp. New-customer provisioning is still operator-mediated and outside this wizard.

## Private SAML IdP foundation

Run `python scripts/federation.py setup --dry-run`, then `setup --run`; repeat for `seed`, `preflight`, `start` and `verify`. Default is dry-run. Setup preserves existing protected material, refusing partial or malformed files. Seed requires the active resolve service operator and copies only the public SP signing certificate. Existing seed differences are refused; startup import skips existing realms. Never delete the realm/database to update configuration.

The optional federation service shares private identity-data networking, uses its own keycloak_federation database and restricted resolve_federation login, and publishes no ports. Start backs up/restores an existing secondary database before starting. Keep secrets/federation and the retained PostgreSQL volume together for recovery; backup dumps are private runtime data. Foundation verify checks canonical internal metadata, not browser federation. Gateway and broker integration follow separately.

## SAML broker, certificate drill and logout recovery

After foundation setup, run federation.py broker --dry-run then --run. It backs up retained keycloak/resolve databases, configures the fixed signed broker, prelinks a passwordless synthetic account and grants only Cedar customer_member. Repeated provisioning refuses drift. Normal app authentication remains OIDC; choose Cedar enterprise SAML on the Keycloak sign-in page. Gateway check: federation.py verify-gateway --run (normal system TLS trust,11 denied paths).

Use drill-prepare, drill-mismatch, drill-status and drill-reset through federation.py; default dry-run, add --run explicitly. Preparation records good/bad public certificates in resolve realm attributes. Mutations back up keycloak first; only the broker's signingCertificate changes. Always reset after the negative check, including interrupted runs. Reset works from durable metadata without requiring the IdP online; changed/partial configuration is refused. Existing app sessions can bypass a fresh SAML exchange, so validate mismatch in a fresh localhost browser session.

The initial foundation seed omitted the POST logout return endpoint. Fresh seeds include it. Existing retained IdPs use `python scripts/federation.py repair-logout --dry-run`, then --run: backup secondary DB, stop only federation, documented temporary bootstrap-admin service, restart in finally, narrow Admin API client repair, delete temporary client, reject its fresh authentication, preserve original seed and amend only the endpoint. It requires Compose run --env-from-file and the existing pinned image; no direct Keycloak table edits or realm overwrite. Recovery material stays private in secrets/federation/recovery.env. If bootstrap succeeded but API repair was interrupted, use finish-repair --dry-run/--run; if temporary client was already deleted but local seed amendment failed, rerun repair-logout. Inspect aggregate status and never expose raw authentication output.

## Operator tenant storage

Migration005 permits2–48-character lowercase tenant slugs and enforces ticket ownership by organization foreign key. It preserves existing rows/RLS/grants. Only the privileged operator may insert organizations; HTTP signup remains absent. Before retained migration, verify backup/restore, preview Compose migration with `--dry-run run -d --rm --no-deps --build migrate`, execute attached without -d, restart API/web and verify OIDC readiness. Compose rejects attached run dry-runs even with stdin disabled. New-customer provisioner follows separately.

## Provisioning a synthetic customer

Use `python scripts/customers.py setup harbor --name "Harbor Logistics" --dry-run`, then --run. Setup creates a protected ignored secrets/provisioning/harbor/manifest.json with stable request, derived harbor-admin username and random password. Repeating identical setup preserves bytes; changed or partial material is refused. Never print/copy credentials into commands or Git. The retained Harbor fixture already exists; use its manifest rather than generating another password.

Run `python scripts/customers.py provision harbor --dry-run`, then --run. Required: migration006, rebuilt project-resolve-api image, active scoped identity operator and private project services. The wrapper backs up resolve/keycloak, creates only a missing owned identity, and atomically inserts organization, administrator membership, protected provisioning ledger and two audits. Retry after an identity-only partial failure reuses the identity/password. Matching ledger retry preserves later customer profile edits and adds no audits. Drift, unmanaged existing organizations/identities or disabled memberships are refused; no silent role/state repair.

`customers.py disable harbor --dry-run/--run` and `enable harbor --dry-run/--run` change only that managed administrator membership, with a resolve backup and one audit per actual transition. Repeating the same state is a no-op. They do not disable/delete the Keycloak account or rewrite its password. Existing tokens lose tenant access on the next request while disabled. Preserve manifest, ledger and identity DB together for recovery; do not delete an existing user to resolve mismatches. Customer signup/email invitations remain absent.

## Kubernetes local tools

Run `python scripts/kube_tools.py --dry-run`, then --run to install the fixed Windows amd64 kind/kubectl binaries under ignored artifacts/kubernetes/bin. SHA256 is checked before writing or executing; existing mismatched binaries are preserved/refused. `kube_tools.py verify --run` checks hashes and actual executable versions. No global PATH or default kubeconfig change; this tooling command creates no cluster. Kubernetes lifecycle/ownership guards are the next K0 slice.

## Kubernetes K0 lifecycle

After project-local tool verification, use `python scripts/kube.py create --dry-run`, then --run. The fixed kind config creates project-resolve on its dedicated project-resolve-kubernetes Docker network, with API127.0.0.1:16443. Startup checks the port, unknown resources and source config. Private kubeconfig/ownership state live under secrets/kubernetes; never edit/delete them to bypass ownership checks. No default kubeconfig/context change.

`kube.py verify --run` checks container ID/image/labels/network/ports, embedded CA against the owned node, recorded kube-system/project namespace identities, Ready nodes/pods and node resource caps. Every API call uses fixed kubeconfig/context/namespace/request timeout. `kube.py restart --dry-run/--run` restarts only the verified owned node, then waits for identity/readiness. This interrupts that local cluster but retains node data; it is not a backup/restore drill.

There is no delete/reset/arbitrary kubectl command. Failed creation retains resources and private creation intent. Repeat create can resume a recorded node and refuses changed CA/UID; missing ownership metadata or unknown partial resources require inspection rather than automatic adoption/cleanup. The project namespace has baseline Pod Security labels; policy-enforcing CNI and application deployment remain later gates. Node container cap8GiB/4CPU/pids4096 is not a claim of production scheduling guarantees or host HA.


### Deployment origin (K1 prerequisite)

Compose explicitly selects RESOLVE_PUBLIC_ORIGIN=https://localhost:8443. The only other accepted setting is https://localhost:9443 for the planned Kubernetes deployment. No trailing slash or HTTP aliases are accepted. Restart API/web after changing deployment configuration; verify readiness and browser login. The public origin determines the exact token issuer, not the internal JWKS destination. Current Compose rebuild/restart and Northstar login passed; Kubernetes application startup remains pending.


### Kubernetes application material

Run `python scripts/kube_seed.py setup` and `python scripts/kube_tls.py generate` for default dry-runs; add `--run` for protected local generation. Repeat verifies/preserves existing material. Bundle/realm live under ignored secrets/kubernetes/application; leaf lives under ignored certs/kubernetes. Never delete partial material to bypass refusal. Preserve these alongside the later Kubernetes database backups. `python scripts/kube_tls.py verify --run` checks chain, hostname/IP, expiry and key match. Seed JSON contains plaintext fixture passwords and must remain private; it is an initial fixture, not a backup of the running realm. Current cluster workload deployment remains pending.


### Guarded Kubernetes application deployment

`python scripts/kube_app.py deploy` is a no-side-effect preview; add `--run` for the ordered build/load/create/wait path. Cluster CA/node/namespace identity and recorded resource UIDs must match. Unknown resources/tags refuse adoption. Never remove deployment.json or alter resource UIDs to bypass these checks. State/operation JSON is private under secrets/kubernetes/application. Immutable existing Secrets must match; no password rotation. Initializer applies numbered migrations and five memberships without reactivating changed assignments; completed initialize-v1 Job is preserved on repeat. Later schema changes need an explicit new versioned Job.

`python scripts/kube_forward.py start` previews loopback127.0.0.1:9443 to private web8443; `--run` starts a hidden owned kubectl process after a port/ownership check. `python scripts/kube_forward.py verify --run` verifies system-trusted readiness. Existing forward records are preserved/refused by start; use `recover --run` after pod replacement; it probes/waits for stale-process exit and archives records before restarting. It never kills an existing process. No NodePort or external load balancer. Application source images have content tags and saved image IDs; retries verify/reuse them. Pinned infrastructure images are pulled through crictl inside the guarded node to avoid Docker multi-platform archive import failures.

Initial rollout and trusted Northstar/Cedar role/isolation/onboarding checks passed. Backup/restore and workload restart persistence passed; see the K1 recovery evidence in VERIFICATION.md. Compose8443 remains available.


### Kubernetes backups and repeatable resources

`python scripts/kube_backup.py resolve` and `python scripts/kube_backup.py keycloak` preview backups; add `--run` to create protected custom archives under backups/kubernetes and restore into generated disposable databases. Only the owned StatefulSet pod is accepted. Source database is never a restore target. Count mismatch or restore failure retains archive and disposable target for inspection. Success drops only its newly created disposable target. The Windows copy source is repository-relative. Real restore/count verification passed for both sources. This is count-based restore verification, not an independent full application test against the restored database.

`python scripts/kube_forward.py recover --run` verifies/reuses a healthy existing listener or recovers one whose process exited. It never terminates an existing PID; a still-running failed process requires diagnosis. Actual web replacement/recovery passed. Services and database PVC are retained.

Kustomize base: infra/kubernetes/base; local overlay: infra/kubernetes/overlays/local. Root kustomization.yaml points to the overlay. Base workloads.json is generated from kube_resources.manifests(k1-base images), initializer and initialization_code; the test suite asserts exact source agreement. Update the generated public file when these sources change. The runner renders via pinned kubectl, selects recorded image tags and keeps runtime Secrets separate. Use the guarded runner for mutation; the standalone overlay intentionally contains unavailable k1-local placeholder tags. No automatic prune/delete/force-conflict operations.


### Paused Phase3 migration

Migration007 and idempotency/outbox code are saved but not deployed. Only the disposable test database has schema7. Do not deploy a new Kubernetes API image with the completed schema6 initializer; kube_app currently refuses this mismatch. On an explicitly resumed session, review changes and back up Compose resolve before its live migration; then rebuild/restart API and verify real retry/conflict/isolation. No worker is started and no events are sent by this draft.


### Phase3 idempotency/outbox rollout completed

Compose now runs007/008 after backup/restore and scoped API/web restart. Use a unique Idempotency-Key for a logical ticket request; retry unchanged bodies under the same authenticated principal/tenant, and expect409 for changed content. Duplicate success returns the original201 snapshot; compare JSON values rather than serialized field order. Current live count verification proves one event/snapshot/creation audit for the retained fixture. No send worker exists yet. Kubernetes intentionally stays on schema6; do not bypass its versioned migration gate.


## API keys (Compose schema9)

An assigned OIDC customer administrator can create/list/revoke tenant keys through the API contract. Capture the creation response privately: the key is shown only once. Use X-Resolve-API-Key only for scoped ticket reads/creation; supply Idempotency-Key on writes. Never put keys in URLs, source, screenshots, request logs or browser storage. Revocation returns204 and subsequent authentication401; expired keys also401. At most20 active unexpired keys per tenant; revoke unused keys before replacement. Metadata listing is bounded100; revoked rows/audits persist. Keys belong to the organization independently of creator membership. API-key management UI is pending. Kubernetes remains schema6. See api-key-authorization troubleshooting and phase3-api-keys evidence.


The Compose Integrations tab now provides administrator key creation, metadata and revocation. Choose a descriptive name, read or read/create scope and1hour/1day/30day/90day expiry. The new credential is masked and selectable for private copying; Dismiss credential, navigation, workspace changes or reload removes it from view. It cannot be retrieved later. A network interruption can leave a created key whose secret was not received: reload metadata and revoke that unused key before replacement. Revocation is immediate; the screen reloads server metadata. Webhook delivery remains explicitly inactive.


Webhook protocol foundation is source/test only: resolve.webhook_protocol.delivery_plan validates the fixed project receiver target and minimal event, returning dry_run=true/network_send=false and aggregate metadata. It cannot send requests. No receiver/worker is running yet. Signature verification checks exact body, event UUID, timestamp and bounded parsing; test using the backend ephemeral suite.


Delivery storage foundation is tested only in the disposable database (migration010), not live Compose/Kubernetes. No subscription is seeded or enabled automatically. Discovery includes existing tenant backlog once explicitly enabled; inspect counts before opting in. Leases expire after30seconds, failed attempts retry after2^attempt seconds, maximum5 claims; crash on the fifth attempt becomes dead on the next poll. Completion with a stale lease is ignored. Receipts acknowledge exact duplicates and refuse changed body hashes. Worker and receiver remain unstarted; credentials and manual recovery controls are pending.


Receiver/transport source is now tested: receiver POST/events enforces JSON type/body bounds, signature/tenant checks and durable receipt deduplication; health/live and health/ready are private service endpoints. Transport sends only when run=True, to the fixed receiver, with5second timeout, no proxy discovery and no redirects; only200/201 acknowledges success. Default send/run_once performs no network call or database mutation. Worker checks every enabled tenant has valid signing configuration before discovery/claim. Runtime wiring/configuration generation and service startup remain pending.


## Current private webhook runtime (supersedes foundation-only notes above)

Compose schema10 runs webhook-worker and webhook-receiver on the internal data network with no host ports. Northstar is explicitly enabled in the retained lab; new setups enable no subscriptions. Signing/database configuration lives under ignored secrets/webhooks, is generated once and is not mounted into the API. Commands default to no mutation; --run performs the scoped action after an operator preview.

```powershell
python scripts/webhooks.py setup --dry-run
python scripts/webhooks.py start --dry-run
python scripts/webhooks.py start --run
python scripts/webhooks.py status --tenant northstar --run
python scripts/webhooks.py enable --tenant northstar --dry-run
python scripts/webhooks.py enable --tenant northstar --run
python scripts/webhooks.py disable --tenant northstar --run
python scripts/webhooks.py retry --tenant northstar --event-id <event-uuid> --dry-run
python scripts/webhooks.py retry --tenant northstar --event-id <event-uuid> --run
```

Enable includes retained tenant outbox backlog. Disable prevents new claims; an in-flight request may finish. Retry resets only a dead event's attempt counter while preserving identity/receipt and appending an operator audit. Missing/non-dead events are unchanged. Worker heartbeat must be healthy and fresh within15seconds; receiver readiness checks receipt storage. Five failed/abandoned claims produce a dead letter; backoff2/4/8/16seconds precedes attempts2–5. Failed transport records only status/timeout/network_error; no response bodies. Receiver201 means new receipt,200 means identical duplicate,401 invalid signature/time/tenant,409 changed replay,413 oversized,415 media type,503 storage outage.

Use the explicit project/overlays via scripts.webhooks.compose for scoped stop/restart. Recovery uses up -d --no-deps --no-build --wait webhook-receiver. Compose dry-run health waiting can fail against an intentionally stopped container; inspect the scoped preview and actual health separately (see troubleshooting/webhook-runtime.md). Never remove orphan federation containers. A changed tenant roster or partial secret files is refused; adding signing tenants requires explicit reconciliation work, never deleting/regenerating retained files.


Assigned OIDC administrators can now view measured subscription/delivery metadata in Integrations → Follow each delivery, or GET/api/v1/integration. Refresh deliveries queries current tenant state, clears old results on failure and shows a timestamp. Counts cover retained delivery rows; the list shows latest50. Acknowledgment records receiver acceptance, not current availability. Attempt count is for the current retry cycle (manual dead-letter retry resets it); operator audit retains the retry action. Raw receipts/signing keys/payloads remain inaccessible.


Postman integration acceptance is available through postman_check.py --integrations --oidc --run after the existing protected browser handoff. Start with --dry-run and --check-tools. It creates one synthetic ticket and two300second scoped keys, revokes both, and emits only aggregate16request/assertion results. Interrupted runs may leave a key until TTL; review/revoke unused keys. Final retained verification counts:4key rows/all4revoked/0active and4delivered/4receipts. See POSTMAN.md and phase3-postman evidence.


## Retained Kubernetes schema10 upgrade

Run `python scripts/kube_integrations.py deploy --dry-run`, then `--run`. This accepts only owned successful K1 schema6 or10, backs up/restores both databases, preserves initialize-v1, creates immutable independent webhook configs/Secrets and migrate-v10, and rolls API/web plus private workers. Existing credentials are never rotated. No subscriptions are automatically enabled. After gateway pod replacement use `python scripts/kube_forward.py recover --dry-run` then `--run`; verify trusted9443. Interrupted archival can leave an archived process record and original log: verify the recorded process is exited and port free, retain/archive the matching log, then use start. Never kill unknown processes or discard private files. Fresh schema10 cluster bootstrap and scoped subscription operator are still pending; original kube_app schema6 gate remains intentional.


## Kubernetes scoped webhook controls

Use `python scripts/kube_webhooks.py status|enable|disable --tenant northstar --dry-run`, then replace --dry-run with --run. Retry uses `python scripts/kube_webhooks.py retry --tenant northstar --event-id <event-uuid> --dry-run`, then --run. Default only validates scope; execution verifies owned completed migrate-v10/schema10 and prints a read-only database preview before the atomic change. Enabled flag and delivery counts are measured. Retry eligible describes current dead-letter eligibility; after successful reset it becomes false. Changes audit exactly once; repeats do not add audits. Commands use the owned PostgreSQL pod local admin socket, without copying credentials into API/worker or argv. Northstar is now enabled; Cedar remains unconfigured.

Actual receiver scale1→0→1 used saved deployment UID guards, server previews and current-replicas preconditions. Both webhook workloads were restarted through UID/resourceVersion-conditional pod-template annotation patches and rollout waits. kubectl rollout restart does not support --dry-run; do not use that flag. Two deliveries/receipts persisted, duplicate replay remains200. See investigation and evidence for retained event IDs.


## Current structured gateway diagnostics

[DIAGNOSTICS.md](DIAGNOSTICS.md) supersedes the old arbitrary-port HTTP wrappers. PowerShell: `pwsh -NoProfile -File scripts/diagnose.ps1 -Target compose -Run`; Bash: `bash scripts/diagnose.sh --target compose --run`; use kubernetes for9443. Omit execution flags for a no-I/O preview. Four ordered JSON checks, explicit projectCA,20second overall worker deadline; no body/credentials/redirects. Exit0 pass or preview,1 failure,2 invalid input. December4actual: both shells DNS pass/TCPrefused; Docker stopped. Starting the shared engine needs approval beyond project-only actions; preserve all data and perform scoped recovery after approval. No current positive live health claim.


## December5 runtime recovery

Mando approved starting the shared Docker Desktop engine; retained containers auto-started. Allow identity warmup: actual gateway readiness moved503→200 without recreation. `python scripts/kube.py verify --run` verified owned node/namespace/resources. `python scripts/kube_forward.py recover --dry-run` then `--run` recovered9443. Recovery now reads the saved PID executable with Windows limited-query access: a different executable proves PID reuse, so it preserves that process, checks port availability, archives stale records and starts a new owned forward. Same executable still running or inaccessible identity remains refused/preserved. This does not grant authority to stop unrelated processes. Both diagnostic wrappers pass all four checks for both targets. See evidence/diagnostics-recovery.json.


## Isolated diagnostic targets (December 5)

Use `python scripts/isolated_diagnostics.py start --dry-run` to preview; `start --run` builds the existing pinned Python image and starts only the private diagnostic target. It publishes no host ports and joins only the owned internal diagnostics network. Existing app services are not recreated.

Run `python scripts/isolated_diagnostics.py probe --target fixture --run` for DNS/TCP/HTTP200. Set an isolated fault with `python scripts/isolated_diagnostics.py mode --mode unavailable --run`; probe again for exit1/http_unhealthy. Other modes: redirect (redirect_refused), malformed (http_protocol_error), slow (timeout). Always finish with `python scripts/isolated_diagnostics.py reset --run`, then probe for exit0/ok true. `status --run` reports mode. Reset writes only the target's temporary mode file; no application data is modified.

Probe targets `closed` and `missing` demonstrate connection_refused and resolution_failed. Targets `api`, `postgres`, `redis`, `receiver` launch a one-shot probe on the owned data network. API/receiver require readiness HTTP200; PostgreSQL/Redis only establish TCP acceptance, not authenticated queries. All actions default to preview without Docker/network access unless --run is supplied.

If ownership/hardening checks refuse an operation, inspect the project target configuration; do not bypass the guards or run broad cleanup. The operator requires the expected project labels, internal network, no unrelated attachments, nonroot/read-only target, no ports/mounts/capabilities, fixed resource limits and temporary storage. DNS uses fixed names/private IPv4 answers and pins the selected address; HTTP redirects and response bodies are not consumed. Socket timeout3s, worker20s, Compose probe45s. Private probes do not provide TLS assurance.

Actual fault/reset/internal/gateway checks are in [isolated evidence](evidence/isolated-diagnostics.json). This is diagnostic infrastructure acceptance, not a completed learner exercise.


## Kubernetes diagnostic reader

`python scripts/kube_rbac.py install --dry-run` previews the three fixed namespaced resources; `install --run` creates/reapplies them after cluster/namespace/UID checks and server dry-run. Unknown resources are never adopted. `python scripts/kube_rbac.py verify --run` checks exact recorded RBAC and runs seven fixed authorization cases. Default invocation without --run performs no cluster access.

Expected: project pod/service reads succeed; secret list, default-namespace pod list and server-dry-run API deployment patch return explicit Forbidden for the matching identity, verb, resource and namespace. Exec and port-forward SelfSubjectAccessReview checks return no using --subresource. Generic connection/permission errors fail acceptance. The operator returns only aggregate results, not objects or raw error text.

diagnostic-reader has get/list/watch on pods/services/events, deployments/replicasets/statefulsets, jobs and endpointslices in project-resolve only. It has no logs/configmaps/secrets/exec/portforward or write grants. Token automount is disabled; no tokens are created and no workloads are changed. Verification uses existing administrator impersonation with the real service-account groups, not a token login. RBAC drift or replaced objects stops repeat operations; inspect and resolve ownership before retrying, never bypass the ledger. No restart is necessary for these authorization objects.

Live install/reapply/seven checks passed; see [RBAC evidence](evidence/kubernetes-diagnostic-rbac.json). This does not complete K2: quotas, further Pod Security controls, enforcing CNI and operational fault/recovery cases remain.


## Namespace quota and Restricted Pod Security

`python scripts/kube_policy.py install --dry-run` previews; `install --run` audits existing pod security, applies owned lab-budget quota and upgrades only the recorded namespace to Restricted v1.37 enforce/warn/audit. Fresh namespace creation uses the same policy. Existing namespace updates use UID/resourceVersion-conditional JSON Patch; unknown objects and missing recorded namespaces are refused. Server warnings stop the update. No workload restarts are needed for admission controls.

Quota: requests.cpu3/limits.cpu12; requests.memory6Gi/limits.memory6Gi;20pods,2PVCs,10Gi requested storage. These are admission bounds, not reservations or measured runtime throttling. Existing containers already specify requests/limits; no default resources are injected. Future services require measured capacity planning within this budget.

`python scripts/kube_policy.py verify --run` checks exact labels/quota/UID and existing pod hardening, then server-dry-runs five fixed Pod creations: compliant allowed; privileged/root, hostNetwork, missingseccomp and4CPUrequest rejected by the corresponding policy. No fixtures are persisted, images pulled or pods scheduled. Generic transport/RBAC/schema errors fail acceptance. If an existing pod fails audit or namespace admission emits warnings, inspect its configuration; never bypass guards or remove the quota to hide an issue. See evidence/kubernetes-namespace-policy.json. CNI enforcement and operational fault/rollback cases remain separate work.


## API request telemetry foundation

GET /internal/metrics on the private API8000 listener returns Prometheus text. Publicgateway /internal, /internal/metrics and query variants return404. All four NGINX configurations explicitly deny the prefix; Kustomize source is synchronized. Retained Kubernetes has not yet received telemetry images/config; its existing readiness remainsverified. Do not claim cluster telemetry parity.

To inspect Compose metrics locally, use the fixed project/engine and existing OIDC+webhook overlays: `webhooks.command('exec','-T','api','python','-c',...)` with a fixed urllib GET to http://127.0.0.1:8000/internal/metrics; the acceptance helper parses output with prometheus_client.parser inside the API. Keep raw logs/captures private. Metrics are process-local; compare counters against processstart timestamp and use rate/increase after a Prometheus server is added. Response latency ends at headers, not streaming-body completion.

API Docker logs rotate at5MiB x3files. JSON events use generated requestID for correlation; no request credentials/queries/rawpaths/tenant IDs. Unknown methods/routes collapse to fixedsentinels. Unexpectedexceptions returngeneric500 and emit measuredfailure without rawexceptions. DBfailures retain503. A real Redis stop produced503, metric/log evidence and recovery200; no application rows changed.

Recovery lesson: validate the recovery command before injection. Docker Compose dry-run with --wait can report stopped/dead dependency state instead of simulating health; do not let a preview inside finally prevent actual authorized restoration. The acceptance rerun moved preview before stop, and finally always starts only projectRedis. No broad cleanup/orphan removal. postgres-test was stopped after fullsuite. Prometheus/Grafana/Loki/OTel/Tempo and alert/correlation/retention checks remain next work.


## Private monitoring

Run `python scripts/monitoring.py start --dry-run` then `python scripts/monitoring.py start --run`. Requires the existing OIDC deployment and project certificates. The operator preserves credentials, checks ownership and port3001, validates Prometheus config, starts only owned services and refreshes the web upstream. Verify with `python scripts/monitoring.py verify --run` (dry default otherwise). Expected JSON: grafana_https_ready true, anonymous_dashboard_status401, provisioned_dashboard true, api_scrape_up1.

Open https://localhost:3001, sign in as `resolve-operator` using the local protected `secrets/monitoring/admin-password` file; never paste it into reports. Open Project Resolve / Project Resolve — API Operations. Prometheus has no published port. The dashboard covers scrape health, request rates, server errors and response-header p95. No data on the error panel means no matching samples, not a proven zero error rate. ResolveAPIDown fires after15s of failed scrapes; ResolveAPIErrors evaluates observed server errors. Alerts are local only. Existing API/web lifecycle recreation must include compose.monitoring.yaml to retain telemetry membership; use this operator for monitoring-aware recreation.

API outage/reset and restart/history preservation were actually tested; see evidence/metrics-stack.json. Prometheus retains3d/1GiB block target; WAL/compaction overhead is additional, not a hard disk quota. Do not delete volumes to resolve startup errors. Missing credentials with existing data are refused; restore the matching protected files. Kubernetes telemetry and retention expiry/pressure drills remain pending.


## Explicit application tracing foundation

Source supports `RESOLVE_TELEMETRY_ENABLED=true` for API instrumentation, disabled by default. Do not enable it as a substitute for installing/verifying the private collector: fixed destinations are http://otel-collector:4318/v1/traces and /v1/logs, with no public listener or arbitrary endpoint setting. Application lifespan shuts down its own providers. Export errors are generic; queues are bounded and collector failure does not fail requests in tested SDK scenarios. Current deployed API has not been rebuilt for this source layer. Real collector/Loki/Tempo deployment, worker/receiver propagation, proxy correlation and retention drills are the next gate. Source tests use actual SDK exporters and a real isolated PostgreSQL database; they do not demonstrate stored live traces.
