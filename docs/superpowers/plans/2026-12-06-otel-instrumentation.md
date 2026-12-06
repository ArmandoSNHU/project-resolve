# Explicit telemetry implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Secret-safe API/database traces and correlated SDK logs with bounded opt-in export.
**Architecture:** resolve/observability.py owns providers, safe spans/logs and fixed transport; app middleware owns root requests and lifecycle; Store owns database transaction scope.
**Tech Stack:** Python3.12, OTel SDK/HTTP exporter1.46.1, existing FastAPI/psycopg.
**Spec:** ../specs/2026-12-06-otel-instrumentation.md

## Constraints and review focus
No raw exceptions, SQL, headers, payloads or client correlation input. No global provider replacement. Preserve transaction/rollback semantics and existing response/metrics behavior. Disable export by default. Fixed collector only, redirects/proxies/auth disabled. Bounded queues and lifecycle cleanup; exporter failure cannot fail requests. Tests exercise concurrent context, failure and canary data.

- [x] Add failing tests in backend/tests/test_observability.py for SDK scopes/log correlation, fixed transport, disabled mode and API/DB parentage.
- [x] Implement backend/resolve/observability.py; integrate app.py and Store transaction context; regenerate exact hash locks and run full backend/scripts suites.
- [x] Fresh review; fix regressions test-first; document actual evidence and remaining live exporter/worker/proxy gates. Save/push verified source layer, then continue live stack and durable propagation.

Ruling: retain source-layer checkpoint before runtime enablement; actual SDK/isolatedDB evidence proves instrumentation only. Reviewer finding fixed test-first; save/push follows. Live stack is the next plan, not a completed Phase5 gate.
