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
