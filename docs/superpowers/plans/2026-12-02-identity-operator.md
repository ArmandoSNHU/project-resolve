# Scoped operator and bootstrap retirement

Execute under existing full-auto authorization. Preserve every existing credential, account record, certificate and volume. Disable the bootstrap account instead of deleting it; retained credentials become inactive recovery material. New service credentials are generated once in protected ignored secrets/identity/service.json.

1. Test-first protected setup and explicit inactive/active/retired state. Never replace credentials or follow linked paths. Default dry-run performs no reads/writes.
2. Test-first service client provisioning in resolve realm: confidential client, client-credentials only, realm-management realm-admin role; no browser/password grants. Refuse conflicts, preserve secret on retry. Verify real service token/realm access and denied master administration before enabling the operator path.
3. Back up/restore identity database before each mutation. Activate service login without implicit bootstrap fallback. Verify existing commands through new login before retirement.
4. Test-first retirement: verify service access, find exact configured bootstrap user in master, disable it and end sessions, retain account/password. Confirm old password login denied and service access survives. Document partial-failure recovery without automatically re-enabling credentials.
5. Restart identity/web as scoped services, verify gateway/readiness/browser and suites. Review, secret scan, commit/push explicit branch and record exact evidence.

Shared interfaces: host file state selects operator Client.login; state becomes active only after service provisioning/access tests. Retired state becomes true only after disable and negative login check. App runtime never mounts this file. Master access denial defines realm isolation. No operations on other realms except disabling the existing bootstrap account through its already-authorized administrator context.

Remaining 2A layers follow separately: signing keys, redirect checks, OIDC tooling. Review focus: conflicting client adoption, privilege scope, secret replacement, fallback after failed service auth, partial retirement, master privilege leakage.

Completion: all five steps executed. Final review fixed two important findings with failing regressions before changes: administrative-capability gate and explicit partial-retirement reconciliation. Full script suite 65 green; live restart/retirement/realm-scope/gateway checks passed. Ruling: preserve disabled bootstrap record/secret instead of delete under user's preservation requirement; recovery retains sensitive inactive material. Reconciliation reports disabled-state uncertainty rather than claiming master inspection. No deferred review findings.
