# Security controls and verification

This is the implemented local lab baseline, not a production certification or penetration-test report. Use only synthetic data. [OPERATIONS.md](OPERATIONS.md) gives inspection commands; [TEST_MATRIX.md](TEST_MATRIX.md) maps controls to actual tests and missing coverage. Executed evidence is in [VERIFICATION.md](VERIFICATION.md).

## Trust boundaries

The optional [Linux diagnostic container](LINUX_OPERATIONS.md) joins only the internal data network as UID 10002. It has no published ports, credentials, bind mounts or Docker socket; its root filesystem is read-only, all capabilities are dropped, no-new-privileges is set, and CPU/memory/PID/tmpfs limits apply. Its interactive shell can reach data-network services, including Redis which currently has no ACL; this is a trusted operator tool, not an untrusted-user sandbox. Fixed-target restrictions apply to the diagnostic script, not arbitrary interactive shell commands. Container isolation shares the Docker Linux kernel and is not VM isolation.

The browser reaches localhost NGINX, which proxies to FastAPI. FastAPI authenticates a bootstrap token, selects the server-side tenant, and sets transaction-local PostgreSQL tenant context. PostgreSQL enforces row policies for the restricted runtime role. Redis is an internal availability dependency. Host/Docker administrators and migration credentials are trusted; this lab does not defend against an administrator controlling its containers or secrets.

GitHub Pages is a future static demo delivery surface. Its demo data and UI are not a deployed backend or an authenticated remote-control channel. The client refuses bootstrap access from public origins. Publishing remains a separate action.

## Implemented controls and their limits

| Boundary | Implemented control / source | Verification | Residual risk |
|---|---|---|---|
| Host exposure | Only web publishes `127.0.0.1:8088`; data network is internal; [Compose](../compose.yaml) | Operations H2 runtime port inspection | HTTP has no TLS; local users/processes remain within reach. No host firewall changes or external egress allowlist |
| Service operations | Explicit Compose project name; fixed lifecycle targets; start checks occupied port; [lab.py](../scripts/lab.py) | Project-name regression and dry-run inspection | Dry-run previews actions, not proof all capabilities succeed. Docker access is privileged |
| Bootstrap authentication | Random setup secrets; minimum length and distinct tenant tokens; disabled unless configured; [config.py](../backend/resolve/config.py) | Missing/bad token and disabled/weak-token tests | Shared tenant credential, no individual identity, expiry, MFA or rotation workflow; Keycloak not implemented |
| Tenant boundary | Token determines tenant; client header cannot select membership; [main.py](../backend/resolve/app.py) | Spoofed-header and cross-tenant CRUD tests | Future resources need their own authorization tests |
| Database authorization | Non-owner runtime role; no superuser/BYPASSRLS; forced RLS; transaction-local tenant context; [migration](../backend/resolve/migrate.py) | Direct RLS enforcement tests plus H7 role/policy metadata | Compromised application credentials can select another tenant context; DBA bypass is outside this boundary |
| Data input | Typed fields, UUIDs, bounded values, forbidden extra fields | Invalid ticket/status/ID tests | Not comprehensive fuzzing or penetration testing; no general rate limiter |
| Audit | Ticket mutation and audit insert use one transaction; runtime audit access limited to SELECT/INSERT | Source review; dedicated atomicity/privilege regressions planned | Admin can alter audit records; no external immutable audit store or individual user attribution |
| Browser credential handling | Token stays in memory; API client permits same-origin loopback only; [api.ts](../frontend/src/api.ts) | Three credential-destination tests | Browser extensions, compromised scripts and redirect behavior are not comprehensively audited; no enterprise session controls |
| Browser response policy | CSP, nosniff, frame denial, no-referrer; API no-store; [NGINX](../infra/nginx.conf) | H3 live headers; interactive docs disabled test | CSP is defense in depth, not proof of no XSS. TLS/HSTS not configured |
| Resource boundaries | NGINX 16 KiB request-body cap and upstream timeouts; DB/Redis timeouts; container CPU/memory limits | Configuration inspection; effective ingress limit tests planned | No load benchmark, capacity guarantee or denial-of-service certification |
| Container privilege | API UID 10001; web nginx user and read-only root with tmpfs | H5 effective runtime inspection | API filesystem is writable; no blanket capability-drop policy. No Docker socket/privileged/host-network mount declared |
| Secret handling | Ignored `.env`; generated values never displayed by setup; build ignores exclude secrets; separate migration/runtime DB credentials | Prior candidate-file secret-value scan; ignored-path inspection | Secrets exist in local files/container environment and are visible to trusted administrators; no vault or automated file ACL management |
| Logs | API custom request metadata; NGINX safe access format omits query, referrer, headers and body | Static access-format regression | Error/dependency logs may contain sensitive details. No complete redaction audit or configured rotation/retention; review before sharing |
| Redis | No host port; internal network; bounded memory; used for PING only | H8 PING and Compose inspection | No Redis authentication/ACL, persistence or business cache behavior yet |
| Supply chain | Python hash locks, npm lockfile, image tags/digests; [dependency policy](DEPENDENCIES.md) | Container build/test evidence | Pins are reproducibility controls, not proof of vulnerability freedom. No automated scans, SBOM or CI yet |
| Recovery | Named PostgreSQL volume; scoped recovery preserves data | Recorded recovery and API restart smoke | No tested backup/restore procedure; volume retention is not a backup; no measured disaster-recovery RPO/RTO |

## Safe evidence handling

Never publish `.env`, bearer headers, full container inspection/environment output, database connection strings or unreviewed logs/screenshots. Report secret names only. Prefer the narrowly formatted inspection commands in the operations guide. Raw artifacts stay ignored until reviewed; screenshots follow the [portfolio evidence rules](PORTFOLIO.md).

If a credential is exposed, stop sharing the artifact, identify the affected secret by name, replace it locally and restart affected project services using scoped commands. Confirm the old credential fails and the new credential succeeds without printing either. This is an operator procedure, not an implemented automated rotation feature. A committed secret needs separate repository-history remediation; deleting the current file alone is insufficient.

## Security work still required

1. Implement Keycloak identities, roles and tenant membership, session validation and local TLS before describing this as enterprise authentication.
2. Add real ingress/security-header, audit privilege/rollback and scoped dependency-failure tests from the test matrix.
3. Implement backup/restore verification, bounded log retention and actionable monitoring with tested alert delivery.
4. Add dependency/image/secret scanning to CI, retain findings and document remediation. No vulnerability-free claim is supported today.
5. Before integrations or incident execution, implement webhook signature/replay checks, destination restrictions, project-service allowlists, dry-run capability checks and reliable recovery tests.

Public backend exposure requires a separate validated design and authorization. The current localhost bootstrap lab is not ready for Internet-facing deployment.


## Organization control extension

Migration 002 enables and forces RLS on organizations. The runtime role has SELECT and column-scoped UPDATE; tenant identity, UUID, INSERT and DELETE are not granted. GET/PUT membership comes exclusively from bootstrap authentication. Strict validation rejects unknown fields and invalid revisions; version comparison and increment occur in the update statement. The update and audit insert commit together. Tests verify cross-tenant denial, identity-column denial, stale-write nonmutation and audit-failure rollback.

All holders of a tenant bootstrap token can configure that tenant; individual administrator RBAC remains Phase 2. Audit records store action/resource identity without configuration payload or individual user attribution. There is no checksum enforcement for applied migration files. Reporting timezone does not alter authorization or token handling.

## Postman verification boundary

The [local runner](POSTMAN.md) gates CLI 1.96.0, fixes loopback targets, prevents redirects, disables run-event reporting/uploads explicitly, filters inherited cloud credentials/proxies/Node options and keeps token values out of argv. Transient ignored environment/raw-report files are cleaned and only aggregate evidence is retained. Tests verify cleanup, fail-closed counts and stale-summary invalidation. The collection is trusted executable repository code; string guards are not a security sandbox. No zero-egress audit, Windows owner-only ACL guarantee or cleanup of Postman user-profile logs is claimed. Forced termination can leave private artifacts requiring scoped manual cleanup. Bootstrap tokens remain local-only temporary authentication.

## TLS foundation controls

[TLS guide](TLS.md) documents loopback HTTPS, leaf-only read-only mounts, protected private material, no overwrite/partial-directory replacement, local Docker endpoint pinning, inherited override filtering and guarded cleanup. Script tests exercise these boundaries; actual handshakes reject wrong hostname and untrusted CA. Host trust remains unchanged; browser trust, renewal automation and enterprise identity remain pending. HTTP bootstrap and internal HTTP still exist. Parent directories must be trusted; filesystem checks are not an atomic sandbox against a malicious concurrent host actor. Windows ACL recovery and its failed attempts are retained in the [investigation](troubleshooting/tls-foundation.md).

## Keycloak foundation boundary

Private pinned Keycloak and ephemeral non-root operator use internal identity-data; no host ports or Docker socket. Database role has no superuser/create-db/create-role/replication/bypass-RLS flags; adoption rejects inherited memberships and wrong database ownership/password without rotation. New credentials use a protected ignored directory and existing .env is untouched. Realm/client enforce code-only public PKCE S256, exact redirects/origin/logout, 120-second tokens and refresh rotation. Existing configuration drift is rejected. No application JWT/membership enforcement is implied.

Administrative credentials remain in protected local storage and Keycloak bootstrap environment; the ephemeral operator also receives database administration access. Removal/rotation and identity backup/restore remain before full cutover. Internal HTTP and bootstrap API remain explicit gaps. Application restore evidence checks three table counts only; it is not complete recovery or policy validation. [Runbook](KEYCLOAK.md) lists remaining integration work.


## Identity integration controls and limits

Implemented fixed internal JWKS retrieval (no redirects/proxies, bounded bytes/keys/timeouts/cache and refresh cooldown), strict RS256/issuer/audience/azp/type/time claims, subject-scoped membership RLS, role checks and fail-closed support auditing. Claim fields cannot enable bootstrap behavior. API runtime cannot grant its own memberships; revoked assignments are read fresh. Browser adapter uses authorization code + S256 PKCE and memory-only tokens, clears tokens on logout/refresh failure, and rejects stale discovery/refresh state after workspace changes.

Gateway exposes only selected resolve realm OIDC/login endpoints and resources over HTTPS; admin/master/account/management routes and HTTP identity routes are denied. Forwarded origin is fixed. Keycloak CSP is retained; auth-location upstream error logging is disabled to avoid authorization-code leakage.

Live auth remains bootstrap. Trusted browser flow, real token acceptance and administrator retirement are not verified. A failing test printed credential-bearing Settings/replace context during this session. Existing secrets were preserved, not rotated. Settings repr is disabled; test services now override live credentials with fixed disposable test-only values. Subsequent backend output was captured and known values redacted. These measures cannot retract the earlier transcript and are not a general secret-leak guarantee. See the [investigation](troubleshooting/identity-integration.md).


Cutover now requires normal system TLS trust before mutations. Exclusive OIDC runtime configuration contains no bootstrap tokens; .env values remain intact. Nonsecret persisted mode intent blocks legacy recreation wrappers from silently downgrading authentication. Explicit bootstrap recovery mounts a proxy configuration with no identity dependency. Direct manual Compose remains an operator boundary. The Windows import is still pending; live cutover, browser acceptance and administrator retirement are not complete.


## Trusted OIDC acceptance checkpoint

CurrentUser CA trust and normal browser HTTPS passed; live mode is OIDC and retained bootstrap tokens are denied. Real role, forged-tenant, membership-revocation, support-audit and expiry checks passed (see VERIFICATION.md). Logout changed from GET to POST with fixed same-origin destination, local token clearing and temporary form cleanup.

During acceptance, a Playwright API-client TLS error printed a short-lived synthetic access token in its call trace. Reading a browser error log also exposed an ID-token hint from the earlier GET logout failure. Do not repeat or publish those values. The captured access token was subsequently rejected with 401 after expiry, tested sessions logged out, and POST logout removes the URL leakage path. Use browser fetch probes with sanitized aggregate output; Node Playwright APIRequestContext did not inherit Windows root trust. Raw logs/captures remain ignored. Existing long-lived passwords were preserved, not rotated. This does not retract prior transcript exposure.


## Operator retirement controls

The active operator uses a separate confidential client in resolve with client-credentials only, realm-admin and the required kc-admin-api scope. Master Admin API is denied; browser client has no admin scope. Fresh capabilities are verified before disabling bootstrap. Service auth failure never triggers password fallback after activation. Existing bootstrap account/credentials are retained but disabled, preserving recovery material. OIDC runtime clears bootstrap environment values. service.json is ignored/protected and mounted only in the ephemeral operator. PostgreSQL admin credentials remain an explicit privileged local-operator boundary. Reconciliation proves credential rejection and service access, not master enabled-state inspection.

## Redirect acceptance probe

The fixed-target negative probe connects only to localhost:8443 with system TLS verification. Four invalid callback variants must fail locally; missing/plain PKCE may return only an invalid_request redirect to the exact registered local callback, with matching state and no code. Responses are not followed or printed. This does not test all URI parser variants or authenticate a user.

The negative suite first requires the valid S256 request to display the login form, preventing a broken client or callback configuration from falsely satisfying all denials.

## Signing-key drill boundary

Only resolve-rotation-fixture-v1 is updated. Provider contract, parent realm, recovery identifiers, original key retention and post-update key IDs are checked. Existing key providers and TLS certificates are untouched. Realm attributes contain public recovery identifiers only; private keys remain inside Keycloak. API operator credentials retain authority to change realm attributes. Explicit prepare may adopt an exact resting fixture after partial creation; activation/reset require complete matching metadata. No automatic deletion or key revocation. Dynamic Admin API changes do not require service restart. Final metadata revision received self-review when independent reviewer exhausted usage; independent final review remains a limitation.

## Transient browser-to-tool credentials

OIDC acceptance uses actual browser PKCE tokens, saved briefly under protected ignored secrets/identity. The handoff is bounded, fixed-path, rejects linked paths and wrong/stale claims, is consumed once, and is removed on parser/preflight failure. This is not JWT signature validation; every live request is verified by the API. Browser download copy is deleted; an interrupted automation process can leave transient local material until explicit cleanup/expiry. Postman environment/raw report remain temporary and deleted, no token argv or console output. CA validation is enabled. Python references and process exit are not guaranteed memory zeroization. No long-lived credentials rotated. Tooling final review was local due independent reviewer usage exhaustion.

Live member/support mutation acceptance confirms server-side enforcement: member create201 but update403 with unchanged state; support update200 with reason and persisted support_engineer actor audit. Screenshot reviewed contains no credentials.

Fresh secret generation no longer implicitly enables bootstrap access. Random retained bootstrap tokens are inactive recovery material until an explicit recovery transition. Existing .env values are preserved, and OIDC runtime overlays continue excluding bootstrap tokens.

## Onboarding authorization and integrity

All four onboarding endpoints explicitly require an assigned OIDC customer_admin, narrowing the generic POST member rule. Anonymous, bootstrap, member and support access are denied. Tenant state uses forced RLS and a non-owner runtime role. Profile/acceptance mutations and actor audit commit atomically. Stored acceptance cannot be true with NULL version; stale organization versions make status false and handoff409. Client cannot submit acceptance/check booleans. Saved checks are historical measurements at checked_at, not ongoing health guarantees. No role grants, invitations, external checks or exercise credit.

## Onboarding client state

The wizard displays server-generated evidence only. Demo/unauthorized roles cannot run checks. Client responses are generation-guarded across workspace changes/unmount/reload. Loading cannot imply settings confirmation; pending operations show Waiting for server, not measured failure. Stale/rejected handoff clears the displayed acceptance. Server authorization remains decisive. Screenshots reviewed: synthetic organization settings and check results only.

## SAML foundation controls and limits

Secondary Keycloak reuses the pinned26.8.2 image with no bootstrap administrator, no published ports, a separate restricted database owner, and a read-only seed mount. Protected ignored secrets/federation holds new generated database/fixture passwords and import seed; never stage these files. Runtime credential validation requires64 lowercase hex characters, preventing environment-file newline injection. Existing material is preserved.

Metadata parsing is bounded to1MiB, rejects DTD/entity declarations, and requires exact issuer/POST SSO location and a signing certificate. This is configuration validation; cryptographic browser assertion verification belongs to the pending broker integration. Existing identity-data network peers and privileged Docker/database operators remain trust boundaries. Initial import skips existing realms and cannot reconcile later changes. No browser federation or certificate-mismatch acceptance is claimed by this foundation.

## SAML broker and recovery

Broker checks exact IdP/SP entity IDs, uses static public certificate trust, requires signed assertions and requests with RSA_SHA256, and disables remote metadata fetching/token storage/email trust. One passwordless prelinked account receives Cedar-only membership. Default Keycloak first-broker-login behavior does not grant application memberships; unknown-identity browser handling is not separately acceptance-tested. Gateway exposes only fixed local paths; SAML body limit64KiB, API16KiB, safe access-log fields, identity error logs disabled, lazy fixed Docker upstream. No request-derived proxy destination.

Certificate drill stores public recovery material in realm attributes; no private key replacement or signature-validation bypass. Reset refuses unrecognized drift. The SAML protocol is signed but assertions are not encrypted on the private upstream network; HTTPS protects browser transport, private network peers remain trusted.

Logout repair revises the initial no-admin foundation design for a one-time documented recovery operation: a temporary master service account exists only during the narrow repair, then is deleted and fresh authentication rejected. This removes only the account created for this repair, preserving preexisting identities/data. Recovery credential file remains protected/ignored. Crash after bootstrap can leave temporary privilege active; finish-repair is the explicit recovery path. No standing IdP admin or public admin route is introduced. Normal short-lived access tokens are not instantly revoked by browser logout; existing token lifetime controls still apply.

## Dynamic tenant storage

Migration005 removes only the original two-name constraint. Bounded slug validation and ticket-to-organization FK replace it; forced RLS and existing app privileges remain. Runtime credentials cannot create organizations/memberships, and request tenant headers still require active issuer/subject membership. A valid slug does not authorize access. No new live organization/account is created by this schema prerequisite.

## Audited customer operator

Local-only customer operator uses the existing scoped resolve realm service credential and privileged database credential through an ephemeral, read-only, no-port/no-socket container. PYTHONPATH=/app is fixed for the mounted entrypoint. Validated bounded tenant slug selects a protected local manifest; no arbitrary server/database or file destination is accepted. Passwords are stable64-hex values and are never returned by the command. Newly owned users carry a tenant-v1 fixture marker; other identities are refused rather than adopted/reset.

Operator provisioning ledger has forced RLS and no runtime grants. A transaction/advisory lock binds request fingerprint to issuer/subject and makes organization/membership/audit creation atomic. Identical retries preserve customer edits; disabled/mismatched memberships require explicit audited recovery. This operator is privileged lab administration, not delegated customer administration. All sample customer data is synthetic; no external invitation/sends. It currently provisions one administrator per customer, not an arbitrary user/role management console.

## Kubernetes tooling boundary

Project-local binaries are fixed by public URL/version/SHA256 in infra/kubernetes/versions.json; HTTPS verified downloads are bounded and hashes checked before execution. Existing mismatches stop without replacement. Docker/Kubernetes/kind/proxy environment overrides are filtered; only the fixed local named-pipe daemon and project kubeconfig are selected. Kind nodes will be privileged containers; no node has been created by the tooling layer. Official kind0.33.0 node pin is Kubernetes1.37.0; current patch1.37.3 node tag was unavailable. Record this patch gap for upgrade/release review; maintained minor does not mean fully patched.

## Kubernetes K0 ownership controls

Private kubeconfig is bounded and restricted to one exact context/cluster/user and loopback endpoint with embedded certificates/keys. Exec/auth-provider/token/file credential sources, proxy URLs, insecure TLS and foreign contexts are refused. Before API contact, validate exact node container ID/image, kind labels, dedicated network, loopback-only API and CA agreement. Recorded kube-system UID prevents replacement-cluster adoption; project namespace UID is also checked. Partial creation refuses changed recorded identity.

kind runs a privileged node container on the local Docker daemon; Docker administrators and the protected cluster-admin kubeconfig are trusted boundaries. No Compose volumes, app secrets or datasets are mounted into this K0 node. The namespace baseline Pod Security label is configured, not yet separately admission-tested. Default kind networking is not claimed to enforce NetworkPolicy. Kubernetes Secrets at-rest encryption is not configured. No deletion capability is exposed; backups and restore gates precede later destructive recovery.


### Separate local deployment origins

K1 prerequisite allows exactly localhost HTTPS8443 or9443, with one selected issuer per API instance. Same-key cross-issuer rejection is tested in both directions. Frontend login/logout are bound to the approved current origin; logout retains POST body handling. Compose is fixed8443; no identity client redirect or credential settings changed. This is issuer separation, not browser-cookie isolation: localhost ports share a cookie host. Live simultaneous deployment behavior remains a K1 acceptance requirement.


### Kubernetes seed material

Independent random256-bit passwords for database/admin/app/identity and six synthetic fixtures are kept in a protected0700 directory (Windows Python3.12.4+). Exclusive file writes, strict bundle/seed validation and link checks refuse replacement. The private realm seed contains plaintext passwords; no tracked manifests or output may embed it. The separate90-day3072-bit RSA leaf is signed by the existing CA, with no CA replacement or trust-store change. No CA key will be mounted in Kubernetes. Credential/leaf generation and preservation verified; cluster Secret storage/encryption and workload acceptance remain pending.


### Kubernetes workload controls and remaining gaps

Actual K1 resources use ClusterIP, non-root UIDs verified from existing pinned images, dropped capabilities, no privilege escalation, RuntimeDefault seccomp, requests/limits and no mounted service-account tokens. NGINX root is read-only with tmpfs-like memory emptyDir. Private realm/TLS/database Secrets are immutable and created from a protected temporary JSON file; no CA private key is mounted. API has only the app database URL; migration Job has separate administrator/identity credentials. PostgreSQL uses a separate PVC, with no hostPath or Compose volume. Owner resource UIDs are saved and checked; unknown resources refuse.

Loopback forwarding is127.0.0.1 only, uses the guarded kubeconfig/context, and verifies normal Windows CA trust. Cross-deployment token tests returned401 both ways. Localhost cookie hosts are shared across ports; simultaneous independent browser SSO sessions are not claimed. NetworkPolicy enforcement, least-privilege operator RBAC, encrypted Kubernetes Secret storage and HA remain unimplemented. No public backend publication. Recovery acceptance passed: both databases restored into disposable targets; five-workload restart preserved counts and PVC; trusted forward recovered. See K1 evidence.


### Kubernetes recovery boundary

Backup commands accept only resolve/keycloak sources and restore only into new generated resolve_k1_restore_<16hex> databases. PostgreSQL pod owner UID must match the recorded StatefulSet. Custom dumps contain private identity data and remain protected/ignored; counts and hashes only are published. Failed restore targets remain for inspection. Exact empty target from the Windows-copy failure was verified and removed; no source replacement. Forward recovery checks the recorded fixed command and never kills an existing PID; it archives private records only after process exit and a free-port check. Kustomize has no Secret payloads and is checked against the reviewed builder.


### Phase3 draft controls (not live)

Draft migration007 enforces tenant RLS for immutable outbox inserts and tenant/actor RLS for idempotency snapshots; runtime role receives SELECT/INSERT only. Request keys are hashed, bounded and excluded from logs; snapshots remain private database data. Events omit free-text ticket fields. Real-DB tests pass; live rollout and final constraint/actor-scope review remain pending at the user's stop. No webhook send path exists yet.


### Phase3 idempotency/outbox live controls

Migration008 closes SQL CHECK NULL acceptance with exact required JSON fields/types and coalesce(false). Real-DB malformed payload tests now reject; actor-scoped snapshots cannot be read by another same-tenant actor, and runtime DELETE is denied. API validates current membership for every retry; live forged tenant403 and conflicting body409 passed. Events contain no title/description. Source rows remain tenant-bound, no webhook send path exists, and idempotency retention limits remain future work.


## Scoped integration credentials

Compose schema9 stores only SHA256 digests of 256-bit random API credentials. Credential lookup uses an exact validated random UUID context on a fresh connection; forced RLS permits only that key or the selected tenant. Runtime may insert keys and update revoked_at only, not rewrite hashes/scopes/expiry or delete rows. OIDC customer administrators alone manage keys. Authentication rejects duplicate/mixed credentials, checks expiry/revocation per request and restricts keys to explicit ticket read/write routes. Tenant selection cannot override ownership. Writes require actor-scoped idempotency; audits identify the integration UUID. Listing never returns secrets or hashes; responses are no-store. User keys must remain private; no worker credentials or outgoing sends are added. Active keys20/tenant, lifetime5minutes–90days; no automatic retention cleanup or last-use tracking yet. Live acceptance credential was revoked. Kubernetes has not received this layer.


API-key UI keeps the once-only value in component memory and a masked input, never local/session storage. It blocks another creation while that value is present and clears it on dismissal, revoke, reload, navigation or workspace change. Stale responses from an earlier workspace cannot disclose the secret in a new one. This is not a secure-memory erasure guarantee; avoid browser extensions or credential-bearing screenshots. Reviewed captures contain only revoked metadata.


Webhook v1 foundation uses standard-library HMAC-SHA256 with constant-time comparison, exact-byte body binding,300second clock window and4096byte body bound. Required signature headers reject duplicates case-insensitively. Unknown payload fields and malformed IDs/timestamps are refused. The only accepted planned destination is the fixed private receiver URL; arbitrary targets, credentials, query strings and alternate paths are rejected even in dry-run. This protocol module has no network path or runtime secret generation. Durable replay deduplication and isolated worker/receiver credentials remain to implement.


Migration010 introduces NOLOGIN resolve_worker/resolve_receiver roles, no credentials. Both are non-superuser/non-BYPASSRLS/no-create-role/no-create-db/noinherit. Worker grants cover minimal outbox, subscriptions and queue state, not customer tickets, API-key hashes or identity data. Receiver grants cover immutable receipt inserts/reads only. Forced RLS explicitly permits these service roles across tenants for their narrow workload; resolve_app sees only tenant delivery metadata and cannot modify it or read receipt rows. This is a privileged local multi-tenant delivery worker, not tenant-isolated worker processes. No runtime deployment in this storage slice.


Receiver accepts up to4096 body bytes before verification, uses raw header pairs to preserve duplicate detection and refuses unknown signing tenants. It stores only event/tenant/body hash; invalid signatures401, conflicting replay409, storage errors503. Transport does not read or record response bodies and only returns bounded status/timeout/network_error outcomes. Config loader permits only the matching resolve_worker/resolve_receiver role at postgres:5432/resolve, hex256-bit database/signing credentials, distinct tenant keys and bounded non-symlink files. No config values appear in errors. These services are not running yet; HTTP tests use in-process clients and network transport is mocked.


## Current webhook runtime (supersedes foundation-only deployment notes)

Private services are now running in Compose schema10. Both are nonroot, read-only with bounded tmpfs/resources/pids, drop all capabilities, and publish no ports. Each receives only its own database role configuration plus the same per-tenant signing map; the API receives neither. Runtime secrets stay in protected ignored files, not environment/argv or logs. Internal HTTP is unencrypted; HMAC authenticates exact content/time/event, and receipts deduplicate it. Host/Docker administrators remain privileged. Dedicated service RLS deliberately spans tenants for minimal delivery/receipt records.

Operator actions require the private admin container, validate tenant/event scope, audit actual changes and never rotate an existing login's password on mismatch. Startup enables no subscriptions. Retention for queue/receipts is currently unbounded lab storage; no production throughput or HA claim. Worker health is process/config/database progress, not a claim every delivery succeeds. Northstar-only enablement and outage/retry/reset were verified; no external sends. Kubernetes parity remains pending.


GET/api/v1/integration is assigned OIDC customer-admin only and subject to tenant RLS. API keys cannot access it. It exposes enabled flag, aggregate states and latest50 event/status/attempt/result/timestamp records only; no payloads/credentials/receipt storage. UI drops old data after failed refresh and ignores responses from a previous workspace. Subscription changes and retries remain local operator actions.


The OIDC-only Postman integration profile refuses bootstrap before reading credentials or starting the CLI. Its local target/method inventory and empty committed credential variables are validated. Runtime variables may contain generated300second keys; both are revoked during a successful run. Raw reports/private environments and the browser handoff/download copy are removed; only count/error/hash metadata is retained. A forced interruption requires reviewing keys (expiry remains bounded). Live check found4total key rows,all revoked,zero active.


## Kubernetes schema10 rollout

The retained cluster now runs independent worker/receiver configurations in immutable Secrets. Role/signing secrets are separate from Compose and absent from API mounts. Private ClusterIP8090, nonroot/read-only containers, dropped capabilities and bounded memory/CPU/tmp are configured. Secret files mount via read-only subPath so the strict loader reads regular files. No subscription is enabled automatically. Image updates verify recorded UID/images, resource version, approved field ownership and unchanged configuration; no force-conflicts. Internal traffic remains unencrypted, NetworkPolicy enforcement and Secret encryption at rest remain gaps. Real Kubernetes delivery/recovery acceptance remains pending.


## Kubernetes delivery acceptance

The operator accepts fixed actions, bounded lowercase tenant slugs and canonical UUIDs only; arbitrary SQL/destinations are rejected. Read-only previews precede mutations; organization row locks serialize atomic subscription/retry/audit changes. It checks the completed migration UID and owned PostgreSQL pod. Credentials stay in existing protected configuration; no new admin credential mount. Northstar-only enablement, cross-tenant403, revoked-key401, invalid/stale-signature401 and duplicate-receipt prevention passed against real cluster services. One acceptance key remains revoked, zero active.26original protected files unchanged. NetworkPolicy/encryption-at-rest/HA/retention and fresh-cluster release gates remain open.


## Fixed host diagnostics

Only localhost8443/9443 and /health/ready are addressable; all DNS answers must be loopback and TCP pins127.0.0.1. Explicit projectCA verifies TLS hostname/chain/time; no bypass or trust-store changes. Workers exclude proxy/Python-path/key-log environment and run isolated Python with bounded lifetime. No shell execution, credentials, HTTP headers/body or raw exceptions in JSON; redirects refused. Unknown PowerShell arguments now fail before launch. Tests use ephemeral loopback listeners and temporary test certificates, not service disruption. No diagnosis of arbitrary hosts/ports and no automatic engine/service startup. This does not implement K2 NetworkPolicy/RBAC or prove OS/browser trust.


## Forward PID reuse recovery

After approved Docker startup, the saved forward PID belonged to unrelated Python. Recovery now checks the executable path via QueryFullProcessImageNameW using limited-query access. It never terminates that process; only stale project records are archived after checking the port is free. Unavailable identity remains a refusal; same-executable live process remains conservatively preserved. This check does not prove command-line identity for another kubectl process, and no kill capability was added. Namespace/CA/Service UID guards and tool checks remain.26protected files unchanged; data counts retained; all acceptance keys inactive.


## Isolated diagnostics containment

The fault target and fixture probe are confined to project-resolve_diagnostics (internal, no published ports); the separate one-shot internal probe joins only project-resolve_data. No injected fault targets the application services. All three containers use UID10003, read-only root, 16MiB tmpfs, dropped ALL capabilities, no-new-privileges, 64MiB memory, .25CPU and32PIDs. No secrets, volumes or host namespaces are supplied. Host operator validates project ownership and target hardening before control/probe actions. A review found missing runtime checks for capabilities/resources; those checks and negative regressions were added before live acceptance.

Fixed target profiles, private IPv4 validation, bounded workers and sanitized failures prevent arbitrary destinations or credential output. This does not authenticate internal DNS or encrypt internal HTTP; DB/cache TCP checks do not prove authorization. Docker administrators remain trusted. K2 RBAC/network-policy controls and observability remain separate work. Actual evidence records26protectedfiles unchanged and healthy reset; no exercise credit.


## K2 namespace diagnostic RBAC

Only diagnostic-reader ServiceAccount/Role/RoleBinding can be managed by the new operator. Exact authorization fields are validated on desired and current objects; wildcards, added rules/subjects, ClusterRole references, token automount and attached credentials are rejected. Existing namespace/cluster identity and resource UID ledger are required. The Role grants namespace metadata reads but no sensitive config/log APIs or mutations. Workload specs/events can still reveal operational configuration; keep literal secrets out of them. Administrator credentials remain necessary to run the verification impersonation and are never exported.

Actual7permission checks passed with service-account groups; server-dry-run prevents a mutation even if the patch unexpectedly becomes allowed. No persistent service-account token was issued. Impersonation proves authorization, not token authentication or network isolation. Namespace baseline Pod Security and existing container restrictions remain; quota/CNI/at-rest encryption and remaining K2 work are not claimed complete.


## Namespace admission controls

Project namespace now enforces/warns/audits Restricted Pod Security pinnedv1.37. The migration checks all regular/init/ephemeral containers, nonroot/seccomp/dropALL, no privilege escalation/hostnamespaces/hostports/unmaskedproc and only Restricted-compatible volume types; tokenautomount remainsfalse. Server warnings are refused, providing an additional authoritative admission audit. Existing pods are not retroactively evicted by Pod Security; actual verification confirms their current settings.

lab-budget limits aggregate requested/limited CPU/memory, pods, PVCs and storage. Current podUIDs and26protectedfiles unchanged. Real serverdryrun confirms expected security/quota admission denials. This is not evidence of network isolation, secret encryption at rest, runtime resource-exhaustion recovery or fullK2completion. No persistent test pods or tokens were created.


## Request telemetry controls

Private API metrics are unauthenticated inside project container networking and denied at all gateway configs. They contain only bounded service metadata, not customer identifiers. Container-network administrators remain trusted; this is not an authentication boundary against a compromised peer. Successful scrapes do not self-count; failedscrapes do. Separate per-app CollectorRegistry avoids global/test leakage; official client locks protect concurrent increments.

Logs select fields explicitly; clientrequestIDs, rawpaths/queries/headers/bodies and rawexception text never enter JSON requestevents. HTTP500 body is generic; DB503 behavior and tenant authorization preserved. API Docker logs bounded5MiB x3, but centralized logs/traces/retention still pending. Actual CANARY headers/query/path were absent from metrics and APIlogtail;42JSONrecords checked,6responseIDs correlated.26protectedfiles unchanged. No learnercredit or full observability claim.


## Monitoring controls and gaps

Prometheus is private on internal telemetry; only API, Prometheus and Grafana may attach. Grafana additionally joins project monitoring-edge for effective Docker localhost127.0.0.1:3001 publication and uses the existing TLS leaf, never the CA private key. Anonymous access/signup, analytics/update checks and plugin preinstallation are disabled. Credentials are stable private files; verification never generates replacements and checks owned running containers, exact image/network/effective port bindings before credential use. Fixed API paths reject redirects; bounded historical query windows only. Prometheus scrape redirects are disabled. No remote write or external alert delivery.

Both services run nonroot with dropped capabilities, read-only root, bounded temp/logs,512MiB memory and1CPU limits. Provisioned data sources/dashboard are fixed; each service has its own owned volume. Runtime guards do not attest every resource/security setting; manifest tests cover declared controls. Internal scrape traffic is HTTP. Grafana remains an operator administration surface.3d/1GiB retention is a block target, not a filesystem quota; time expiry and pressure drills remain unverified. No Kubernetes parity claim.


## Explicit OTel signal boundary

Per-application providers use explicit service resources and fixed HTTP fields: method, registered route, status and generated request ID. Incoming traceparent/baggage is ignored at API roots. Database spans record only system name, never SQL/parameters/connection strings. Exceptions set ERROR without message/events. Logs correlate through generated trace/span IDs; exported fields exclude credentials and customer payloads. Transport ignores environment headers/proxies/auth/cookies, refuses redirects and replaces exception/reason text before SDK diagnostic logging. Queue512/batch64,1s delay,2s export timeout,64KiB request limit; resources are configured limits, not yet an exercised deployment retention bound. No global provider replacement or automatic SQL/HTTP instrumentation. Runtime export stays disabled until the private collector deployment is verified.
