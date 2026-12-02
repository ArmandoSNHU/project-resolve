# K1 implementation plan

Use executing-plans, test-first changes and verified incremental saves. Preserve the retained Compose deployment and K0 ownership.

1. Failing selected-issuer/frontend origin/logout/topology tests. Add exact8443/9443 origin support without cross-issuer trust or arbitrary destinations; full relevant suites, rebuild/restart Compose and existing login regression; docs/save/push.
2. Failing protected Kubernetes credential/seed/manifest/namespace ownership tests. Generate separate secrets and TLS leaf; build/load immutable images; scoped resources and ordered migration/identity startup. Dry-run first.
3. Deploy actual workloads and loopback forward; trusted browser9443 login/roles/onboarding/isolation, actual persistence and backup/restore, Compose noninterference; reviewed screenshots/docs/tests and K1 push.

No deletion/adoption of unknown resources. Node patch-gap limitation remains from K0. Local review disclosed while independent reviewer unavailable.

2026-12-02: Steps1-3 verified, including Kustomize base/local overlay, count-based restore, five-workload restart and fresh-browser persistence. See STATE.md and docs/VERIFICATION.md for exact evidence and remaining K2-K4/clean-cluster limits.
