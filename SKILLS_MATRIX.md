# Engineering competency matrix

This maps planned exercises to skills. **No competencies have been demonstrated yet.** Completed-run IDs, elapsed times and evidence links remain empty until verified. Runtime records, not this planning table, will own completion history.

| Exercise | Primary competencies | Evidence required for credit |
|---|---|---|
| R01 | DNS, service discovery | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R02 | TCP, connectivity | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R03 | TLS, PKI | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R04 | TLS, implementation | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R05 | Reverse proxy, HTTP 502 | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R06 | HTTP 503, configuration | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R07 | HTTP 504, latency | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R08 | Packet loss, retry analysis | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R09 | Container networking | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R10 | Firewall, routing | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R11 | OIDC, onboarding | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R12 | JWT, identity integration | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R13 | RBAC, least privilege | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R14 | Redis, cache consistency | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R15 | Queues, asynchronous systems | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R16 | HMAC, webhook security | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R17 | Idempotency, defect escalation | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R18 | PostgreSQL, lock analysis | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R19 | Logging, observability | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |
| R20 | API contracts, escalation | Sanitized diagnostic output; hypothesis/repair; automatic validation; RCA; customer update |

## Role coverage

### Linux evidence track

The [Linux Operations guide](docs/LINUX_OPERATIONS.md) provides reproducible practice for Bash, exit codes/timeouts, Unix permissions, process/network namespaces, service discovery and least-privilege containers. Implementation test/live-probe evidence is recorded in docs/VERIFICATION.md. These agent-executed checks demonstrate repository capability; they do not certify Mando's independent exercise completion. Learner run IDs and resolution times remain unassigned until observed. VM administration, SSH, systemd and packet capture remain planned.

| Target role | Relevant exercise IDs / scenario | Additional portfolio evidence |
|---|---|---|
| Technical Support Engineer | R05–R07, R14–R18, R20 | Ticket triage, impact/severity, hypothesis log and escalation |
| Customer Support Engineer | R11–R16, R20 | Clear acknowledgment, progress update and resolution communication |
| Network Support Engineer | R01–R10 | DNS/TCP/TLS probes, topology, packet evidence and scoped recovery |
| Solutions Engineer | R04, R11–R13, R16, R20 | Discovery, architecture proposal, live POC and acceptance demo |
| Implementation Engineer | R04, R11–R13 | Onboarding checklist, SAML/OIDC configuration, rollback and handoff |
| Integration Engineer | R01–R04, R15–R17, R20 | Postman collection, signed webhook delivery, retries and idempotency |
| Application Support Engineer | R05–R07, R14–R20 | SQL/cache/queue analysis, logs and reproducible defect report |
| Customer Success Engineer | R11–R16 | Requirements-to-acceptance mapping and customer adoption handoff |
| Cloud Support Engineer | R01–R10, R18–R19 | Container/network/identity/telemetry diagnosis; explicitly local lab evidence |

## Assessment record contract

Store run ID, exercise version, operator, competency IDs, started/acknowledged/resolved timestamps, elapsed duration/provenance, validation result, reset result, hint usage, artifact hashes and reviewer decision. Completion requires a successful service validation; competency credit further requires reasoning and communication evidence. Do not award all role skills merely because one exercise passed.

Status vocabulary: planned, attempted, validated, assessed. A self-assessed result must say self-assessed. Never invent a reviewer or convert a planned SLA into achieved performance. Include failed/aborted runs when reporting totals; calculate success rate only from clearly defined, real attempts.

## Kubernetes evidence track

[K0-K4 and proposed K01-K10 exercises](docs/KUBERNETES_TRACK.md) cover declarative deployments, Services/DNS/EndpointSlices, probes/events/logs, rollout/rollback, requests/limits/scheduling, RBAC/ServiceAccounts, enforced NetworkPolicy, StatefulSets/PVCs, migrations, Helm and cluster recovery. Relevant roles include Cloud Support, Network Support, Application Support, Implementation and Solutions Engineer. All Kubernetes scenarios are planned; no operator competency, completion or elapsed time is claimed. Require actual fault/repair/validation, screenshots, RCA and customer communication under the assessment contract above.
