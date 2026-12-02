# Phase3 implementation plan

1. Read current API/store/tests and add failing real-DB idempotency/outbox tests. Introduce numbered migration007, atomic create handling, docs-as-contract updates and full suites. Back up/migrate/restart Compose, validate duplicate/conflict/isolation, capture/save/push.
2. Add failing key management/auth scope tests; implement hash-only keys, revoke/expiry, OIDC-only administration and audit. Live synthetic credential handoff remains private. Full tests, live checks, UI evidence, save/push.
3. Test fixed-target signing/verification, durable receipts, lease/retry/dead-letter semantics and no-send default. Add separate restricted roles/runtime secrets and project-local receiver/worker, run real retry/reset/duplicate acceptance. Save/push each coherent slice.
4. Integration UI/Postman, Kubernetes versioned migration/workload parity and fullPhase3 acceptance. Continue diagnostics/K2 next.

No completion claims until executed evidence. Preserve active Compose8443 and Kubernetes9443 installations and all previous data.
