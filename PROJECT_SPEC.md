# Project Resolve — requirements capture

This file preserves the user's requested scope. The [architecture proposal](docs/ARCHITECTURE.md) develops these requirements into a reviewable design. Neither document claims an operational implementation or final design approval.

## Mission

Create a functional, production-style enterprise SaaS homelab at `D:\FDE\Project-Resolve` on Aurora (Windows with Docker and WSL2). Demonstrate practical skills for Technical Support Engineer, Customer Support Engineer, Network Support Engineer, Solutions Engineer, Implementation Engineer, Integration Engineer, Application Support Engineer, Customer Success Engineer, and Cloud Support Engineer roles.

Use genuine services, integrations, authentication, logs, network traffic, and troubleshooting exercises. This is not a drone project or primarily an AI chatbot project. Use synthetic customer organizations and data only.

Canonical repository supplied by the user: https://github.com/ArmandoSNHU/project-resolve

## Required stack

React and TypeScript; FastAPI and Python; PostgreSQL; Redis; Docker Compose; NGINX; Keycloak; Prometheus; Grafana; Loki; OpenTelemetry; GitHub Actions; Postman-compatible API collections; PowerShell and Bash diagnostic scripts.

Select compatible, maintained versions and pin dependencies and container images. Exact versions, lockfiles, and compatibility validation remain to be done.

## Core platform

### Dashboard delivery requirement

User requirement: a high-tech dashboard launchable from GitHub Pages once the platform is ready. Account for this from the first React implementation. Provide a polished, responsive operations interface covering service health, topology, tickets, integrations, diagnostics, incidents and competency evidence. Preserve accessibility, readable information density and clear error/empty states.

The frontend must support a static deployment independent of the private lab backend. Proposed modes are a clearly labeled synthetic portfolio demonstration and an authenticated live-lab connection. Demonstration data must never appear as measured operational data or completed exercises. Live connection design must respect localhost/private-service defaults; this requirement does not authorize public backend exposure, GitHub publishing or remote control.

1. Multi-tenant enterprise SaaS application.
2. Customer self-service portal.
3. Technical support engineer dashboard.
4. Customer onboarding and configuration.
5. Enterprise identity and access management.
6. REST API and webhook integration platform.
7. Network diagnostics center.
8. Infrastructure monitoring and observability.
9. Incident management and ticketing.
10. Knowledge base and technical documentation.
11. Controlled incident simulation engine.
12. Solutions engineering training environment.

## Training modes

### Support engineer

Receive simulated customer tickets; investigate application failures; analyze real service logs; reproduce customer problems; perform root-cause analysis; document resolutions; write customer communications; escalate reproducible software defects.

### Network engineer

Diagnose DNS resolution, TCP connectivity, TLS certificates, reverse proxy misconfiguration, packet loss/latency, firewall/routing scenarios, HTTP 502/503/504 responses, and container networking. Simulate these inside the lab without changing host networking.

### Solutions engineer

Conduct customer discovery and requirements gathering; write architecture proposals; implement proofs of concept and API/webhook integrations; configure SAML and OpenID Connect; onboard enterprise customers; demonstrate the product; run implementation acceptance tests; prepare customer handoff documentation.

## Incident simulator acceptance requirements

Design at least 20 realistic exercises. Every incident needs:

- Customer complaint and business impact.
- Severity and SLA target.
- An actual reproducible fault.
- Available diagnostic evidence.
- Expected resolution criteria and automated service validation.
- Optional progressive hints.
- Root-cause analysis template.

Do not immediately reveal root causes. Keep solutions in a separate instructor mode. Track actual resolution times, completed exercises, diagnostic evidence, and demonstrated competencies. Never fabricate performance metrics or completed incident records. Restrict injection to lab services and provide reliable recovery/reset.

## Portfolio deliverables

User addition, December6,2026: after implementation is complete and verified, deliver a PDF user guide explaining how to use Project Resolve and its functions. Cover setup/startup, login and roles, feature workflows, integrations, diagnostics, monitoring, exercises, troubleshooting, backup/recovery and safe shutdown. Include reviewed screenshots from the verified running system, tested commands, a contents section and the tested release/commit. Keep credentials and instructor-only solutions out of the general user guide. Render and inspect the final PDF before delivery; a draft does not satisfy this requirement.

Professional README; architecture diagrams; network topology; API documentation; customer implementation guides; troubleshooting runbooks; incident case studies; sample discovery documents; sample architecture proposals; automated test results; portfolio demonstration instructions; competency matrix linking completed exercises to engineering skills.

Distinguish illustrative templates and planned exercises from executed case studies and measured results.

## Development phases

| Phase | Scope |
|---|---|
| 0 | Environment inspection and architecture |
| 1 | Core SaaS application and Docker deployment |
| 2 | Enterprise authentication and onboarding |
| 3 | APIs, webhooks and integration testing |
| 4 | Network diagnostic capabilities |
| 5 | Monitoring, logging and distributed tracing |
| 6 | Incident simulator and support workflows |
| 7 | Solutions engineering training scenarios |
| 8 | Testing, security and portfolio documentation |

## Initial assignment and unresolved input

First inspect the repository/environment, then create `AGENTS.md`, `PROJECT_SPEC.md`, `README.md`, `ROADMAP.md`, `SKILLS_MATRIX.md`, and `CHANGELOG.md`. The text after those filenames was garbled; no additional filename or instruction could be reliably recovered. `.env.example` and `.gitignore` are separately required by the safety rules.

See [STATE.md](STATE.md) for progress and restart instructions; historical save-point status does not override it.

## Design and acceptance references

- [Architecture and network topology](docs/ARCHITECTURE.md): service boundaries, identity, data isolation, telemetry, resource budget and recovery design.
- [Delivery roadmap](ROADMAP.md): measurable phase exit gates.
- [Learner catalog](docs/EXERCISES.md): twenty planned customer incidents with evidence, SLA and resolution criteria. Private adapter design and solutions are maintained separately for instructors.
- [Skills matrix](SKILLS_MATRIX.md): planned competency mapping and rules for actual completion evidence.
- [Portfolio templates](docs/PORTFOLIO.md): discovery, proposal, implementation, RCA and demonstration requirements.
- [Dependency policy](docs/DEPENDENCIES.md): exact versions and image digests are mandatory before the Phase 1 deployment gate.

Acceptance requires real tenant-isolated workflows, local identity/integrations, actual telemetry, automated validation for every fault and reliable scoped recovery. Templates and design rows alone do not satisfy implementation acceptance. The learner application must enforce instructor-only solutions on the server; source repository access is outside that training boundary.

## Kubernetes requirement

Mando requires real Kubernetes build and troubleshooting evidence in addition to Linux and Compose. Add a local Kubernetes deployment of Project Resolve, infrastructure checks, security controls, scoped failure/recovery exercises, screenshots and portfolio documentation. Preserve localhost-only defaults, no paid cloud, existing data and truthful competency records. [Kubernetes track](docs/KUBERNETES_TRACK.md) defines milestones and acceptance; STATE.md owns implementation status and links executed evidence.
