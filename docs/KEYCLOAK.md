> Current operation: TLS/OIDC browser integration, scoped service operator, bootstrap retirement, redirect/key-rotation and browser-token tooling are implemented. STATE.md is authoritative. Foundation and “next integration” passages below are historical stage notes, not current blockers; use the later integration/operator sections for current commands. Fresh lab setup leaves bootstrap disabled until explicit OIDC activation after trust verification.

# Private Keycloak foundation

Keycloak 26.8.2 runs on the internal identity-data network with no published ports. It owns a separate `keycloak` database through restricted `resolve_identity`; PostgreSQL also retains its application data network. Existing application secrets, TLS certificates and database rows are preserved. The application still uses bootstrap authentication: no JWT enforcement, memberships, synthetic user provisioning or frontend PKCE login is shipped by this increment.

## Operator workflow

```powershell
python scripts/identity.py setup --dry-run
python scripts/identity.py setup --run
python scripts/identity.py preflight --run
python scripts/identity.py start --dry-run
python scripts/identity.py start --run
python scripts/identity.py provision --dry-run
python scripts/identity.py provision --run
python scripts/identity.py verify --run
python scripts/tls.py verify --run
```

All actions default to dry-run. Setup creates only missing protected `secrets/identity/runtime.env`; existing complete credentials are preserved, partial/linked material refused. It does not modify `.env`. Secret names are KC_DB_PASSWORD, KC_BOOTSTRAP_ADMIN_USERNAME and KC_BOOTSTRAP_ADMIN_PASSWORD. Never display their values. Windows requires Python >=3.12.4 for protected creation; run as the Docker operator.

Preflight checks the existing TLS certificate/key pairs and Compose configuration without printing secrets. Start retains a protected custom-format application dump under ignored backups/identity-*, restores it into a fresh disposable database, compares ticket/organization/audit row counts, and removes only that drill database. Failure stops before topology mutation. This is a limited application restore check, not a complete disaster-recovery claim; no identity-database backup/restore drill is implemented yet.

Start creates the missing identity database/role through a temporary operator, attaches PostgreSQL to identity-data (a brief database interruption on first application), starts Keycloak and provisions the realm/client. The existing PostgreSQL volume is reused. Existing role privilege flags and inherited memberships must match the restricted contract; password is tested rather than rotated, and existing database ownership must match. Existing realm/client configuration is verified; drift stops instead of being silently overwritten. Partial provisioning can be retried; do not delete credentials or volumes.

Expected provision/verify result: status ok, realm_contract/client_pkce_contract/issuer_verified/jwks_rs256 true, auth_cutover false. The operator connects internally and validates the canonical issuer string; this does not prove the browser can reach that issuer. Realm access tokens last 120 seconds; refresh rotation rejects reuse. The public resolve-web client uses code flow with required S256 and exact localhost redirect/origin/logout values; direct password and implicit application grants are disabled. Admin bootstrap uses admin-cli on the private master realm; it is not a user-login testing shortcut.

## Recovery and boundaries

Always include all overlays for identity lifecycle. Base-only PostgreSQL recreation can detach identity-data; base-only web recreation can remove HTTPS. Never use --remove-orphans in response to base-configuration warnings; Keycloak is an intentional optional service.

```powershell
docker --host npipe:////./pipe/docker_engine compose --project-name project-resolve -f compose.yaml -f compose.tls.yaml -f compose.identity.yaml --dry-run restart keycloak
docker --host npipe:////./pipe/docker_engine compose --project-name project-resolve -f compose.yaml -f compose.tls.yaml -f compose.identity.yaml restart keycloak
python scripts/identity.py verify --run
```

Real Keycloak restart and subsequent verification passed. Realm readiness polling is bounded; provisioning can wait through startup 503 responses. Raw child output and tokens are withheld. No Docker healthcheck is configured for Keycloak yet; use explicit operator verification, not the container running state as readiness evidence. Startup currently uses the distribution's build-on-start path, not an optimized custom image.

The operator has no Docker socket/host ports and runs ephemerally with a read-only root and limited resources. It temporarily receives database administration and Keycloak operator credentials; ordinary API containers do not. Bootstrap administrator removal/rotation and an identity backup drill remain before full authentication cutover. Internal HTTP is a single-host lab boundary. No gateway realm/admin routing or host/browser trust was added.

## Next integration

Add allowlisted realm/resource HTTPS routing with master/admin denial; provision synthetic users without password rotation; implement JWT/JWKS validation and DB membership/role/audit enforcement; add frontend PKCE and explicit tested auth-mode cutover. Browser trust installation still needs specific approval. Follow the [approved design](superpowers/specs/2026-12-01-identity-design.md). Full Phase 2A remains incomplete.

[Verification](VERIFICATION.md), [recorded report](evidence/2026-12-02-keycloak.txt), [troubleshooting](troubleshooting/keycloak-foundation.md) and [security](SECURITY.md) record scope and remaining gaps.


## Application integration increment (2026-12-02)

The identity overlay now mounts an HTTPS-only allowlisted gateway and joins API/web to identity-data. `gateway` recreates web; `verify-gateway` checks discovery, fixed forwarded origin, login/CSP, eight denied routes and HTTP denial. Both require `--run`; default is dry-run. These probes explicitly trust the retained CA and do not prove Windows/browser trust.

`setup-users` creates protected ignored `secrets/identity/users.json` once. `users` backs up/restores the identity database before provisioning six fixed synthetic users and five database memberships. Existing fixture passwords and inactive membership state are preserved; conflicting users/roles are refused. The admin-only managed `resolve.fixture` profile attribute identifies owned fixtures; unrestricted unmanaged attributes stay disabled. Instructor has no tenant access. Never print the credentials file.

`migrate-api` backs up/restores application data, applies pending migrations and rebuilds/restarts API. Migration 003 adds subject-scoped memberships and actor/support audit. Gateway must be recreated after API replacement so NGINX refreshes its upstream address. Use all three Compose files; rebuild web to deploy frontend changes.

JWT and frontend PKCE integration are implemented and regression-tested. Production remains bootstrap. Explicit auth-mode cutover tooling, trusted browser sign-in/logout/expiry and real-token API acceptance, outage recovery, and bootstrap-administrator retirement remain acceptance work. Do not infer complete Phase 2A from a reachable login form.


## Guarded auth transition commands (2026-12-02)

`python scripts/auth_mode.py oidc --dry-run` describes the exclusive mode change without reading credentials or contacting services. `--run` first requires normal system TLS trust and the private realm contract, validates Compose, backs up/restores both databases, records the nonsecret selected mode, then recreates API followed by web. The OIDC overlay removes bootstrap credentials from the API runtime without editing .env and redirects HTTP to the fixed https://localhost:8443/ root. Verification checks mode/readiness, rejects both retained bootstrap tokens and tests an untrusted Host redirect. This is infrastructure verification, not completed browser acceptance.

Explicit recovery: `python scripts/auth_mode.py bootstrap --dry-run`, then `--run`. It retains credentials/data, uses the TLS-only proxy with no Keycloak upstream and does not require Keycloak login or OS trust. Both database backups still require PostgreSQL to be reachable. A failed OIDC transition never automatically switches to bootstrap; mode intent remains recorded even after a partial failure.

`secrets/identity/auth-mode.json` is a nonsecret, ignored mode record. While it selects oidc, legacy lab.py, tls.py and identity.py up/start/restart operations fail closed; use the mode-aware command for recreation. Do not delete the marker or manually run base-only Compose to bypass this guard. Direct Docker commands cannot be prevented by these wrappers. The mode command uses no-build, so build reviewed images explicitly with all four overlays before redeployment. Bootstrap recovery intentionally removes browser identity routes until the next OIDC transition.

Actual OIDC cutover remains blocked by the approved Windows trust dialog. Do not represent mocked control-flow tests or syntax checks as a successful real OIDC transition.


## Active OIDC deployment checkpoint

The Windows trust gate has passed and live OIDC is enabled. Run identity.py verify --run and verify-gateway --run; the latter now expects fixed-origin HTTP redirect in OIDC mode, HTTP denial only in the earlier identity/bootstrap gateway. Use auth_mode.py oidc for recreation and all four overlays for builds; base-only lifecycle commands are blocked by the mode marker. Existing CLI smoke/Postman bootstrap workflows are historical evidence, not OIDC acceptance.

Audience repair is explicit: identity.py audience --dry-run then --run. It backs up/restores identity data and only changes the recognized old audience mapper to a custom API audience. It does not rotate credentials or replace the client. First login may require synthetic profile fields; use .invalid addresses. Logout now sends a fixed-endpoint POST to keep the ID hint out of URLs. See VERIFICATION.md and troubleshooting/identity-integration.md for actual results and remaining 2A gates.


## Realm-scoped operator and retained bootstrap recovery material

`identity.py operator-setup --dry-run` then `--run` creates service.json once, backs up/restores identity data, provisions the fixed service-only client, verifies resolve administration/master denial, and activates service login. Repeat preserves its secret and refuses conflicting clients or roles. Active service authentication never falls back to bootstrap. `verify-operator --run` checks current access/capabilities.

`retire-bootstrap --dry-run` then `--run` verifies service administration before disabling the exact configured master bootstrap account, preserves its record/password and confirms credential rejection. OIDC overlay clears bootstrap environment values in Keycloak. Existing runtime.env is retained unchanged for recovery evidence; app API/web never receive the service secret.

If retirement succeeded remotely but saving local state failed, use explicit `reconcile-retirement --dry-run` then `--run`. It checks fresh service capabilities and rejected old credentials, then records retirement. It reports disabled_state_verified false because the scoped service cannot read master. It never resets credentials or re-enables an account. Loss of the service operator requires the official offline bootstrap-admin recovery procedure with backup and a new temporary account; destructive DB restore is not automatic. See troubleshooting/operator-retirement.md.
