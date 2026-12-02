# Operator-managed synthetic customer provisioning

Goal: provision a new synthetic organization and customer administrator through a local operator, with dry-run, stable protected password, auditable database transaction and retry after partial identity creation. No public signup, email sends, role-promotion API or implicit membership. Existing organizations, credentials, roles and records are preserved; drift is refused.

Storage prerequisite: replace original two-name tenant CHECK constraints with bounded lowercase slugs and a real tickets-to-organizations foreign key. Preserve forced RLS and runtime privilege boundaries; runtime cannot create organizations/memberships. Prove third-tenant API writes/read isolation and unknown-tenant rejection with actual PostgreSQL tests before implementing the operator.

Operator: protected per-tenant provisioning manifest/password, fixed issuer and scoped identity service. Create only missing user/organization/membership, preserve existing profiles and passwords, and record operator audit once per actual mutation. Explicit membership deactivate/reactivate validates the managed subject/role and audits actual state transitions, not silent reconciliation. No arbitrary database/server destinations. Back up retained stores before deployment and live mutations.

Acceptance: default dry-run does not read secrets or start processes; interrupted retry retains credentials and yields one organization/membership/audit; existing mismatches fail without updates. Actual new administrator signs in, completes onboarding, creates a ticket, cannot access existing tenants. Existing tenants remain available. Save each verified layer; Kubernetes follows.

Full-auto authorization covers this existing roadmap work; no additional design approval or external services required.
