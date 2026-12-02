# Phase 2 identity and onboarding design

Status: proceeding following Mando's instruction to continue the project after design review. This is a design, not implemented authentication or test evidence. Design choices below are architect recommendations within the existing roadmap, not newly approved user decisions.

## Purpose and existing behavior

Replace shared tenant bootstrap tokens with individual enterprise identities and demonstrable access controls. The portfolio should show login, permission denial, tenant isolation, safe onboarding, authentication troubleshooting and recovery using real local services.

Today `backend/resolve/app.py` maps two opaque tokens directly to tenant IDs. Every token holder can change organization settings. `store.py` sets transaction-local RLS context; the database runtime role is restricted and non-owning. React keeps its bootstrap token in memory and refuses hosted live requests. NGINX exposes loopback HTTP 8088. Organization saves have version checks and transactional audit, but no individual actor. Preserve existing organizations, tickets and configuration history.

## Approaches and recommendation

1. **One realm, browser authorization code + PKCE, application memberships (recommended).** Matches the approved architecture and gives clear identity-versus-authorization troubleshooting boundaries. Membership changes take effect at the API without waiting for token refresh.
2. **Realm per tenant.** Stronger identity configuration separation but requires issuer routing, duplicated realm setup and more complex support access. Defer until an exercise needs it.
3. **Backend session/cookie login.** Reduces browser bearer exposure, but adds server sessions and CSRF handling and changes the existing PKCE architecture. Keep it as a future comparison exercise.

Use option 1. Build in three separately verified milestones: 2A identity/TLS/roles; 2B onboarding; 2C SAML federation fixture. Do not label the whole phase complete after 2A.

## 2A: local infrastructure and identity

```mermaid
flowchart LR
  B[Local browser] -->|HTTPS localhost:8443| N[NGINX]
  N -->|/auth realms and resources| K[Keycloak resolve realm]
  N -->|/api| A[FastAPI]
  A -->|fixed internal JWKS endpoint| K
  A -->|subject membership lookup then tenant RLS| D[Application database]
  K --> I[Separate Keycloak database and user]
```

Use the existing Postgres server with a separate `keycloak` database/user and an internal identity-data network. Keycloak gets no application DB credentials. Application runtime gets no Keycloak administrator credentials or membership-write privileges. No host ports for Keycloak, databases or management/health endpoints. Reserve/check 127.0.0.1:8443 before HTTPS startup; existing HTTP becomes a fixed-origin redirect after cutover. Never reflect arbitrary Host headers into redirects.

Canonical browser origin is `https://localhost:8443`, issuer `https://localhost:8443/auth/realms/resolve`. No host-file/DNS changes. API validates that exact issuer but fetches keys from fixed internal `http://keycloak:8080/auth/realms/resolve/protocol/openid-connect/certs`. It must never resolve browser localhost inside its container or fetch a token-supplied jku/x5u URL. Internal HTTP is an explicit single-host lab boundary, not end-to-end TLS.

NGINX terminates TLS, overwrites forwarded headers and proxies only required realm/resource endpoints. Admin routes and management port 9000 are not proxied. Identity administration uses a project-scoped local operator script via an ephemeral Compose tools service with dry-run/preflight, no published port and no Docker socket. Do not expose the master realm on the browser proxy. Apply frontend CSP only to application responses; preserve/test Keycloak's login-page policy instead of applying the current restrictive frontend CSP to login HTML.

Generate a project-only CA and server certificate with localhost DNS and 127.0.0.1 IP SANs; private material stays in ignored certs/. API probes use the CA file, never insecure verification flags. Host/browser trust installation requires separate explicit approval under docs/ARCHITECTURE.md. Prepare certificate generation and CA-file tests first; ask only when actual trust installation is necessary for interactive browser validation. Do not call a browser certificate bypass a successful TLS test. Until trusted browser validation passes, 2A remains incomplete.

Official download page inspected December 1 local lists **Keycloak 26.8.2** and separately released **keycloak-js 26.2.5**. Official DB documentation supports PostgreSQL 18.x, matching the existing major. These are proposed exact versions, not locally tested. Implementation must resolve the image digest, verify package metadata/support, pin all new dependencies and regenerate lockfiles before builds. Use an actively maintained Python JWT library with cryptography support; select its exact version from official package/release metadata during implementation. Do not hand-roll JWT cryptography or upgrade unrelated dependencies.

Public browser client `resolve-web`, API audience `resolve-api`, authorization code only, mandatory PKCE S256; exact redirect and logout URI `https://localhost:8443/`, exact web origin. Disable implicit/direct-password grants and self-registration. Use explicit sign-in with full redirect; disable silent iframe login to keep CSP and third-party-cookie behavior predictable. Adapter initializes before dashboard navigation. Access/refresh tokens remain in memory, never local/session storage, URLs, logs or screenshots. Refresh before requests; refresh failure clears credentials and shows sign-in required. Demo mode remains offline and visibly labeled; hosted Pages cannot initiate live sign-in.

## Authorization contract

Validate RS256 signature, exact issuer, audience resolve-api, authorized client resolve-web, required nonempty sub, exp/iat/nbf types and time bounds with at most 30 seconds clock tolerance. Require access-token type; reject ID tokens, unsigned/HS256 tokens, wrong realm/audience/client, malformed and expired tokens. Access token lifetime 120 seconds; refresh rotation enabled with reuse rejected. Do not enable password grants for automated testing; exercise real browser PKCE to acquire transient test tokens.

JWKS cache: at most five minutes, bounded keys/response size and two-second fetch timeout; one refresh on unknown kid with a 30-second cooldown to prevent fetch storms. Valid cached known keys can serve requests only within cache TTL and token expiry. Expired/missing cache plus unavailable identity service returns sanitized 503, not bootstrap fallback. Unknown key after successful refresh returns 401. Liveness stays process-only; readiness reports identity validation availability distinctly. Tests must cover cold start, rotation, outage and recovery.

Store active memberships by immutable `(issuer, subject, tenant_id)` with one role per tenant, not username/email or editable Keycloak attributes. Every authenticated request checks active DB membership; profile claims never grant access. `GET /api/v1/me` returns identity display data and that subject's permitted tenants/roles without exposing other memberships. Tenant-scoped calls use `X-Resolve-Tenant` as requested context: missing is accepted only with exactly one membership; otherwise return 400 requiring selection. Unknown/unassigned/disabled membership returns 403 before tenant data access. Invalid identity returns 401. Cross-tenant object IDs still return 404. Membership reads use subject-scoped RLS/limited queries; no unrestricted runtime listing or updates of memberships. Application compromise can choose DB context, an existing documented boundary.

| Role within selected tenant | Read tickets/profile | Create tickets | Update ticket status | Save organization |
|---|---|---|---|---|
| customer_member | Yes | Yes | No | No |
| customer_admin | Yes | Yes | Yes | Yes |
| support_engineer | With assigned membership and reason | No | With reason | No |
| instructor | No automatic customer access | No | No | No |

Instructor capability is independent of tenant membership and does not grant API data access. Future instructor endpoints remain outside the learner bundle. Support requests require a reason (10-240 characters, no control characters); record actor, assigned tenant, request ID, action and reason in a protected audit transaction before releasing data. Failure to record support access denies the operation. Do not log support reasons or response bodies in ordinary request logs. Synthetic reasons only in training. No role grants cross-tenant wildcard access. Reason requirement applies to tenant access, not the self-membership discovery endpoint.

Extend mutation audits with issuer/subject and role; preserve old records as legacy bootstrap actors without fabricating users. UI hides disallowed controls, but API tests prove authorization independently. Revoking membership blocks the next API request. Keycloak disabling/logout prevents refresh; an already-issued valid access token may remain usable for its remaining 120-second lifetime plus clock tolerance. Document that limit and test expiry; do not claim instantaneous global revocation. Local logout clears dashboard state/tokens and performs Keycloak logout using an exact redirect.

## Provisioning, transition and recovery

Provision synthetic Northstar and Cedar members/admins, a Northstar-only support user and an instructor-only identity. Generate passwords locally, never commit fixed credentials; provision through the scoped operator path and record only names/IDs. Provisioner is idempotent, reconciles stable synthetic users without rotating passwords or replacing realms by default, and has an explicit dry-run. Roles/memberships are operator-managed in 2A; no customer role-promotion endpoint. Retry after partial provisioning must complete only missing steps and retain existing data.

Auth modes are explicitly exclusive: bootstrap or oidc. Default new setup uses oidc once this layer ships; reject ambiguous/both-enabled configuration. Existing .env is not silently rewritten: migration command shows mode/key-name changes and preserves values, then explicitly switches to OIDC after preflight. A failed OIDC request never falls back to bootstrap. Bootstrap may remain an explicit local recovery/test profile until all tools migrate, and is visibly labeled in API/UI. Tests prove bootstrap secrets are rejected in oidc mode.

Adapt smoke and Postman workflows to HTTPS/CA trust and transient browser-obtained OIDC credentials. Do not leave the old bootstrap Postman runner represented as current OIDC evidence. Pure unit tests may mint tokens with ephemeral test keys; acceptance must use actual Keycloak-issued tokens. Reuse count-only report filtering, never retain token-bearing raw files.

Recovery preserves application and identity volumes, restarts only named project services and validates issuer/readiness/login after restart. Provide a protected project-local backup before migration, plus a restore drill against a disposable project-owned test database before claiming recoverability. No down -v, broad Docker cleanup, unrelated containers, firewall changes or public exposure. Key rotation, identity outage and certificate expiry checks use project fixtures only and restore baseline.

## 2B and 2C boundaries

2B adds an authenticated customer-admin onboarding wizard for pre-provisioned organizations: confirm profile/timezone/severity, verify identity/tenant access, persist checklist status, run acceptance checks and generate a handoff summary. Progress is backed by server records; acceptance status comes from real checks, never UI clicks alone. New customer organization/user provisioning remains operator-mediated with dry-run and an idempotent reconciliation path; no public signup, invitations or email sends. Membership administration and recovery are documented and audited. Later detailed design will define the wizard's endpoint/state contract before implementation.

2C adds a second isolated local identity provider as a SAML federation fixture and tests identity brokering/certificate mismatch/recovery. This does not enter 2A completion claims; its exact fixture and mapping receive their own focused design. Phase 7 expands it into customer implementation exercises. Existing requirements are preserved, not dropped.

## Required verification and portfolio evidence for 2A

Reproduce prior backend/frontend/safety baseline before behavior changes; record actual commands and counts. Write failing tests for token validation, membership enforcement, role matrix, support-audit failure, bootstrap rejection and stale caches before implementation. Keep ephemeral DB tests separate from retained lab data.

Verify actual browser login/logout for both organizations, expired-token denial, rejected role mutations with unchanged database state, forged tenant context, disabled membership, unassigned support denial, support reason/audit success, Keycloak outage recovery, issuer consistency and exact redirect restrictions. Verify certificates with the project CA, plus untrusted-CA and wrong-host negative controls. Verify no tokens in browser storage/bundle/logs. Check only intended localhost ports are published; deny admin/management proxy paths. Repeat Linux connectivity/permission suite and full application/script tests after integration. Capture reviewed real login/dashboard/denial screenshots, never password/token fields or unredacted network captures.

Update API docs-as-contract, operations, test matrix, security limitations, dependencies, troubleshooting, screenshots, skills evidence and STATE.md. Commit/push each verified layer with sensitive-content review and five seconds between pushes. No fabricated incidents, metrics or training completions. Pages publication remains separately authorized.

## Design review

Independent builder check completed December 1 local: "Nothing important left." The reviewer found 2A sufficiently specified for planning; 2B/2C remain intentionally deferred. This is design review, not security certification or executed test evidence.

## Sources checked

- [Current Keycloak downloads and independent adapter version](https://www.keycloak.org/downloads)
- [Supported database versions](https://www.keycloak.org/server/db)
- [Canonical hostname and TLS termination](https://www.keycloak.org/server/hostname)
- [Reverse proxy boundaries](https://www.keycloak.org/server/reverseproxy)
- [Browser public client, PKCE and in-memory token handling](https://www.keycloak.org/securing-apps/javascript-adapter)

No containers, dependencies, certificates, host trust or authentication behavior were changed while preparing this design.
