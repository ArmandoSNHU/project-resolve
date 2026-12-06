# Namespace resource and admission policy

Upgrade only owned project-resolve namespace to Restricted Pod Security v1.37 (enforce/warn/audit). Preserve namespace UID, data, pods and credentials. No workload rollout needed for admission policy changes. Audit existing pods first and refuse incompatible security settings; server admission remains authoritative. Fresh namespace creation uses the same labels, never downgrades to baseline.

One exact ResourceQuota named lab-budget: requests.cpu3, limits.cpu12, requests.memory6Gi, limits.memory6Gi, pods20, persistentvolumeclaims2, requests.storage10Gi. Current observed7runningpods request700m CPU/3200Mi memory and limit6CPU/3200Mi; leave room for controlled jobs/rollouts. Quota admission does not reserve node capacity or demonstrate runtime throttling. Future telemetry sizing requires explicit measured revision.

Live acceptance uses only server-dry-run Pod creation: one compliant pod admitted; privileged/root, hostnetwork and missing-seccomp rejected by PodSecurity; a compliant resource-heavy pod rejected by lab-budget. No fixture pod is persisted/scheduled. Verify quota status and exact namespace labels, repeatUIDpreservation, both gateways and protected files. Generic failures never count as denials. No CNI/network-isolation or fullK2 claim.

References checked2026-12-06: https://kubernetes.io/docs/concepts/security/pod-security-standards/ and https://kubernetes.io/docs/concepts/policy/resource-quotas/ . No packages/images downloaded.
