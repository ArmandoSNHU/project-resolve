# Project Resolve

An enterprise SaaS homelab for investigating customer issues, delivering integrations, and demonstrating support and solutions engineering skills on a single Windows host.

**Phase 1 core and organization configuration are runnable locally.** The React dashboard supports a clearly labeled demo workspace and a live tenant-scoped ticket workflow backed by PostgreSQL, Redis, FastAPI and NGINX. Organization settings support audited saves, version conflicts and default ticket severity. Local TLS, Keycloak OIDC/PKCE, tenant memberships and role enforcement are implemented. Administrator onboarding, SAML brokering, scoped API keys and private signed webhook delivery/recovery are implemented. An isolated Kubernetes deployment is available with Phase3 parity still pending; observability and incident execution remain later layers. Exercises are specifications, not completed incident records. See [STATE.md](STATE.md) for authoritative progress and verification evidence.

Repository: https://github.com/ArmandoSNHU/project-resolve

## What the lab will do

Synthetic customers will onboard through a React portal, authenticate through Keycloak, and use a tenant-scoped FastAPI service backed by PostgreSQL and Redis. Engineers will investigate tickets using real logs, metrics, traces, API requests, and network probes. A controlled simulator will introduce recoverable faults into project-owned services. A separate instructor experience will hold solutions.

Training covers technical/customer support, network and cloud support, application support, implementation, integrations, solutions engineering, and customer success engineering. Cloud-support competencies are practiced through local infrastructure; this does not claim experience operating a paid cloud deployment.

## Documentation

| Document | Purpose |
|---|---|
| [Project specification](PROJECT_SPEC.md) | Requirements, boundaries, acceptance criteria |
| [Architecture](docs/ARCHITECTURE.md) | Services, topology, identity, tenant isolation, resource budgets |
| [Roadmap](ROADMAP.md) | Phases and measurable exit gates |
| [Skills matrix](SKILLS_MATRIX.md) | Exercise-to-competency mapping and evidence requirements |
| [Learner exercises](docs/EXERCISES.md) | Twenty customer tickets, evidence sources and success criteria |
| [Portfolio guide](docs/PORTFOLIO.md) | Discovery, proposal, RCA and demonstration templates |
| [Dependency policy](docs/DEPENDENCIES.md) | Selection, pinning and compatibility gate |
| [Private Keycloak](docs/KEYCLOAK.md) | Internal identity service, provisioning and integration boundaries |
| [Local TLS](docs/TLS.md) | Optional HTTPS, CA-file verification and scoped recovery |
| [Operations guide](docs/OPERATIONS.md) | Layer-by-layer checks, expected results, logs and recovery |
| [Linux Operations](docs/LINUX_OPERATIONS.md) | Non-root Debian shell, Bash probes and disposable permission recovery |
| [Gateway diagnostics](docs/DIAGNOSTICS.md) | Fixed-target PowerShell/Bash DNS, TCP, verified TLS and HTTP evidence |
| [Organization configuration](docs/ORGANIZATION_GUIDE.md) | Tenant settings, conflict handling, migrations and customer handoff checks |
| [Test matrix](docs/TEST_MATRIX.md) | Existing assertions, general verification and coverage gaps |
| [Security controls](docs/SECURITY.md) | Implemented safeguards, verification and residual risks |
| [Changelog](CHANGELOG.md) | Repository changes |

Instructor material is deliberately excluded from the learner reading path. Repository readers can still find it; source visibility is not a security boundary. The future application must enforce instructor authorization on the server.

## Current use

With Docker Desktop running, start the local lab:

```powershell
Set-Location D:\FDE\Project-Resolve
python scripts/lab.py setup --dry-run
python scripts/lab.py setup
python scripts/lab.py preflight
python scripts/lab.py start --dry-run
python scripts/lab.py start
```

Open **http://127.0.0.1:8088**. The dashboard starts in demo mode. For live mode, use “Connect local lab” and manually enter the appropriate tenant token from your local `.env` (`NORTHSTAR_TOKEN` or `CEDAR_TOKEN`). Leave API base URL empty. Tokens remain in browser memory, not storage. Setup generates random credentials without displaying them and preserves an existing `.env`. Bootstrap access is explicitly local-only and temporary until Keycloak lands; it is not enterprise SSO.

Run verification and recovery:

```powershell
python scripts/lab.py test
python -m unittest discover -s scripts -p test_safety.py
python scripts/smoke.py --oidc --restart --dry-run
python scripts/lab.py recover --dry-run
python scripts/lab.py recover
python scripts/lab.py stop
```

The smoke script creates and retains a synthetic ticket, checks cross-tenant denial, and optionally restarts only the API to prove persistence. Recovery preserves data. There is deliberately no destructive reseed command. `start` refuses an occupied port; for an already running lab use recovery, or the documented project-specific Compose rebuild command below. Scripts never prune Docker resources.

```powershell
docker compose --project-name project-resolve up -d --build --wait web
```

PowerShell/Bash wrappers and read-only readiness probes are in `scripts/`. The full contract is in [API.md](docs/API.md); import the [Postman collection](api/project-resolve.postman_collection.json) or local `/openapi.json`. Interactive Swagger/ReDoc pages are disabled until their assets can be self-hosted under the security policy.

## GitHub Pages preparation

The static dashboard uses hash navigation and a configurable base path. With a compatible Node runtime (the pinned container uses 24.23.0):

```powershell
Set-Location frontend
npm.cmd ci
$env:BASE_PATH = '/project-resolve/'
npm.cmd run build
```

Output is `frontend/dist/`. Hosted Phase 1 mode is demo-only: the API client rejects bootstrap credentials outside localhost and rejects cross-origin endpoints. No GitHub Pages deployment has been performed; feature-branch source pushes are authorized. Future private connectivity needs its own validated access design.

## Screenshots and verification

See [screenshot evidence](docs/screenshots/INDEX.md) for desktop/mobile captures and provenance. They show the running dashboard in demo mode; they do not claim operational metrics or completed incidents. [Phase 1 verification](docs/VERIFICATION.md) records executed tests and limitations.

## Deployment intent

React/TypeScript, FastAPI/Python, PostgreSQL, Redis, NGINX and Keycloak will run through Docker Compose. Prometheus, Grafana, Loki and OpenTelemetry will provide observability; a local trace backend will retain traces. GitHub Actions, Postman-compatible collections, and PowerShell/Bash probes will make the work reproducible.

All published development ports bind to loopback. Base Compose publishes HTTP 8088; the optional TLS overlay adds localhost HTTPS 8443 with explicit CA-file verification. See [TLS setup and recovery](docs/TLS.md); browser trust and identity integration remain pending. No host firewall/routing changes, unrelated-container changes, public exposure, or paid cloud provisioning are part of the lab. Only synthetic customer data is allowed. [`.env.example`](.env.example) documents current configuration names with empty secret fields.

## Evidence standard

Record test commands and actual outputs, attach sanitized diagnostic artifacts, and link completed exercises to validated runs. Leave resolution times and performance results empty until measured. A reset or an abandoned exercise never counts as a successful resolution.

## Local Postman verification

[Postman CLI guide](docs/POSTMAN.md) provides a dry run, capability check and explicit local acceptance run with 14 assertions. It includes credential/report handling, write side effects, failure diagnosis and [recorded evidence](docs/evidence/2026-12-01-postman.txt).

## Kubernetes learning and delivery track

The real application also runs in a dedicated local kind cluster at **https://localhost:9443**, alongside Compose at8443. K0/K1 deployment, tenant login, storage restart persistence and count-based backup/restore have verified [evidence](docs/evidence/kubernetes-k1.json). Use the guarded commands in [Operations](docs/OPERATIONS.md). The [Kubernetes track](docs/KUBERNETES_TRACK.md) still requires K2-K4 network enforcement/RBAC, telemetry and delivery work; this single-node lab is not production HA.


## 2026-12-02 identity integration increment

Added HTTPS realm gateway, preserved synthetic identity fixtures, JWT/membership/role enforcement and PKCE frontend code. Deployed with bootstrap authentication retained; trusted browser acceptance and OIDC cutover remain pending. Verification: 58 backend, 18 frontend, 44 scripts, 10 Linux tests. See [current state](STATE.md), [identity guide](docs/KEYCLOAK.md) and [verification](docs/VERIFICATION.md).

Current OIDC smoke/Postman execution requires a fresh transient browser handoff and explicit --run. See [tooling guide](docs/POSTMAN.md).

Fresh setup leaves bootstrap authentication disabled and preserves an existing .env byte-for-byte. Base services can start for foundation checks but customer access requires completing [TLS](docs/TLS.md), [identity provisioning](docs/KEYCLOAK.md), trusted-CA setup and explicit `python scripts/auth_mode.py oidc --run` after its dry-run. Do not enable bootstrap as an implicit setup fallback; explicit recovery is documented separately. Clean-checkout deployment acceptance remains a release gate.

### Local enterprise SAML

The optional private IdP and signed broker use `scripts/federation.py` (dry-run by default). Follow [operations](docs/OPERATIONS.md) for setup/start, broker provisioning, trusted gateway checks, certificate mismatch/reset and retained-stack logout repair. Select **Cedar enterprise SAML** at the Keycloak sign-in page; the synthetic federated account has only Cedar member access. Existing local OIDC sign-in remains available. See [verification](docs/VERIFICATION.md) and [investigation](docs/troubleshooting/saml-foundation.md) for actual results and limits.

### Synthetic customer provisioning

`scripts/customers.py` provides default-dry-run setup/provision/disable/enable operations for local synthetic customer administrators. Follow [operations](docs/OPERATIONS.md) for protected manifests, backup, idempotency and audited membership recovery. This is an operator workflow; the application has no public signup or invitation sends.
