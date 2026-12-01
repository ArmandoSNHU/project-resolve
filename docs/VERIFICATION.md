# Phase 1 verification — 2026-12-01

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
