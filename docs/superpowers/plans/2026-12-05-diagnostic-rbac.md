# Diagnostic RBAC implementation

Spec: ../specs/2026-12-05-diagnostic-rbac.md. Use executing-plans under existing full-auto authorization.

Review focus: no wildcards/extra rules/subjects/clusterroles, no adoption or credential prints, distinguish Forbidden from transport errors, mutation probes must retain server dry-run, service-account groups must match real identity.

- [x] Fail tests for strict three-resource manifests and dry-default scoped operator.
- [x] Implement exact RBAC validation integrated with existing UID ledger; bounded fixed acceptance commands. Run focused/full tests.
- [x] Fresh review, dry-run/install/reapply/actual permissions acceptance, preservation checks and screenshots; document gaps, save/push.

Task ledger starts at ecfbeea. No additional downloads or cluster/workload restarts required for authorization objects.


Task1/2: complete, test-first missing module then7focused/224full pass. Task3: fresh review found2important acceptance defects. Final: fixed subresource argv and Forbidden verb/namespace matching — regression RED (1failure/1error) → GREEN, suite224/224. Actual7checks passed, install/reapply preservedUIDs,26protectedfiles unchanged. No deferred findings. Save/push follows evidence review.
