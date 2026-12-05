# K2 diagnostic reader

Provide one namespace-only diagnostic ServiceAccount, Role and RoleBinding named diagnostic-reader. Permit get/list/watch of pods/services/events, deployments/replicasets/statefulsets, jobs and endpointslices. No secrets/configmaps/logs/exec/portforward/mutations/cluster permissions. Disable token automount; no persistent token or workload change. Existing guarded ownership ledger controls create/reapply and refuses adoption/drift.

Acceptance: no-I/O dry default; strict desired/current RBAC contract; real impersonated allowed reads and explicit Forbidden for secrets, other-namespace pods and server-dry-run deployment patch; auth can-i additionally denies exec/portforward. Use existing pinned kubectl and local private kubeconfig, sanitized evidence only. Generic errors never count as denials. Original secrets/certs/data preserved; no full K2 completion claim.

References checked December5: [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) and [ServiceAccounts](https://kubernetes.io/docs/concepts/security/service-accounts/). Namespaced Roles/Bindings scope permissions; disabling automount avoids ambient pod tokens. Existing administrator impersonation tests authorization, not service-account token authentication.
