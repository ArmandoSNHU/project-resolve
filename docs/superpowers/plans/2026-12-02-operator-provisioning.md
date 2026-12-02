# Operator provisioning plan

Use executing-plans, test-first changes and verification-before-completion.

1. Failing real-DB third-tenant/FK/RLS tests; migration005; full backend suite; retained DB backup/migration/restart/live readiness; docs and commit/push.
2. Failing stable protected manifest/operator transaction/retry/audit tests; minimal scoped provisioning; existing-state refusal and membership recovery. Full relevant suites.
3. Live third synthetic customer provision/repeat/login/onboarding/isolation; screenshots and operations/security/test/verification documentation; commit/push.

Preserve existing secrets/certificates/data. No signup, sends, cloud/model calls, remote hosts or new public ports. STATE.md owns progress. Independent reviewer unavailable; disclose local review.

Executed: storage a67d5cd pushed; audited operator/backend85/scripts111 and Harbor live acceptance passed. Documentation/review/save underway; no independent reviewer available.
