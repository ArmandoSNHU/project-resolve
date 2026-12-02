# Kubernetes engineering evidence track

Required by Mando on December 1, 2026: demonstrate building with Kubernetes and troubleshooting actual workloads. This document defines scope and acceptance; STATE.md owns current implementation status. This extends the existing lab, not a separate sample application.

## Recommended local target

Use a dedicated **kind** cluster named `project-resolve`, initially one control-plane node. Keep Compose as the reference deployment and recovery path. Run the same built application images on Kubernetes using a separate synthetic database dataset. Do not mount Compose data volumes into Kubernetes or share live database files. Expand to one control-plane plus two workers only after measuring resource use and before scheduling/drain exercises. Nodes on one Windows host do not demonstrate host-level high availability.

kind is recommended for an explicitly named disposable cluster and reproducible configuration. Docker Desktop's built-in Kubernetes would alter shared Desktop settings and is not selected. k3d is a reasonable lighter alternative but adds K3s-specific defaults to the learning path. No paid cloud resources are needed. This track demonstrates local Kubernetes skills, not operated EKS/AKS/GKE experience.

Initial planning inspection (2026-12-01) found Docker server 29.4.3, Docker-reported memory 33,562,927,104 bytes, Windows visible RAM 66,926,944 KiB and free RAM 31,209,496 KiB. This is one observation, not a reservation or workload benchmark. kubectl 1.34.1 is on PATH; kind, k3d, minikube and Helm were not found on PATH (not proof of absence elsewhere). No cluster contexts or remote clusters were queried.

Official sources currently list kind 0.33.0 and Kubernetes maintained minors 1.37, 1.36 and 1.35. Do not reuse bundled kubectl 1.34.1 for a 1.37 cluster: it exceeds the supported one-minor client skew. Select mutually supported exact kind/node/kubectl versions, checksums and image digests in the detailed implementation plan. Install tools under the project, not global PATH. Exact selected pins and subsequent executed evidence are in infra/kubernetes/versions.json and docs/VERIFICATION.md. Recheck CNI and gateway compatibility before selecting them.

## Delivery sequence

| Milestone | Build | Required acceptance evidence |
|---|---|---|
| K0 - safe cluster foundation | Project-local tools and kubeconfig, named kind cluster, dedicated namespace, explicit context guard, dry-run lifecycle scripts | Refuse unrelated kubeconfig/context/cluster; Ready node and system pods; only loopback API exposure; scoped recovery; verified tool/image pins |
| K1 - real application deployment | Kustomize base and local overlay; Deployments for web/API/Redis/Keycloak with the accepted OIDC/TLS configuration; Services; ConfigMaps; runtime-generated Secrets; migration Job; PostgreSQL StatefulSet/PVC | Existing API acceptance against cluster; rollout status; readiness/liveness; pod recreation preserves database data; migrations do not race API startup; secret-free manifests and evidence |
| K2 - operations and access controls | Requests/limits, quotas, dedicated service accounts, namespace-scoped diagnostic RBAC, Pod Security configuration, compatible policy-enforcing CNI | Real forbidden operations; pod hardening; allowed/denied traffic tests including DNS; rollout/rollback; bad image and probe diagnosis; no service-account token mounted where unnecessary |
| K3 - identity, routing and telemetry parity | Extend established identity/TLS parity with the later observability stack and a maintained Gateway API controller; local-only access | Correct issuer/audience/redirects in cluster; routed TLS acceptance; real logs/metrics/traces; tested rollback; compare Compose and cluster behavior |
| K4 - scheduling and delivery | Optional worker nodes, placement/drain/recovery, Helm chart after plain manifests are understood, CI manifest/chart checks | Actual rescheduling; documented local-storage limitations; Helm upgrade/rollback tests; reproducible clean cluster deployment and restore |

K0 and K1 follow the first working Compose OIDC slice, so deployment and identity failures can be investigated separately. Identity remains an active requirement. If Mando requests Kubernetes first, change the sequence explicitly and keep identity pending. K2-K4 evolve alongside diagnostics, observability and portfolio phases. Do not mark Kubernetes complete with manifests alone.

Kustomize teaches the native resource model first; Helm later demonstrates packaging and release lifecycle. Kubernetes API RBAC is distinct from application tenant/customer roles. Namespaces are workload boundaries, not replacements for tenant authorization and database RLS.

## Safety and design constraints

- Explicit `--kubeconfig` pointing inside ignored project artifacts, `--context kind-project-resolve`, and namespace on every namespaced command. Never change the user's default context. Before mutation verify the recorded local API endpoint and cluster identity; mismatches stop without touching other clusters.
- Loopback-only Kubernetes API and any port mappings. Initial access can use bounded `kubectl port-forward --address 127.0.0.1` after port checks. No NodePort/LoadBalancer published to all host interfaces; no tunnels, cloud resources or firewall/routing changes.
- kind's node containers require elevated container privileges; app pods should not. Document that boundary and use no Docker socket/host mounts in application pods. Kubernetes networking configuration stays inside project nodes; no manual host/WSL network modification.
- Keep credentials out of YAML, rendered Helm output, screenshots and Git. Kubernetes Secret base64 is not encryption; constrain RBAC and explicitly document whether at-rest encryption is configured. Cluster administrator kubeconfig is private runtime data.
- NetworkPolicy objects alone are not proof of enforcement. Select a maintained compatible CNI that actually enforces policies and prove denial plus allowed dependencies. Do not advertise default-deny isolation before those tests pass.
- Single-node local PVCs can survive pod restarts but are not backups or replicated storage. Cluster deletion can destroy data. Require a backup and a restore into a disposable test target before demonstrating reset; never silently delete the cluster to repair an application fault.
- Runtime identity issuer/origin must be configured per deployment target. Do not copy Compose's localhost:8443 issuer into a differently routed cluster. Use separate credentials and datasets. Use the same origin only with mutually exclusive deployment modes; otherwise specify and test separate exact origins and issuers in the detailed design.
- Pick a maintained Gateway API implementation when K3 is designed; do not infer an NGINX application reverse proxy is a Kubernetes ingress controller. No controller selected or installed yet.

## Troubleshooting and competency evidence

Proposed exercises, all **planned/unexecuted**:

| ID | Customer-visible symptom | Skill/evidence target |
|---|---|---|
| K01 | New release never becomes available | ImagePullBackOff: events, image reference/access, corrected rollout |
| K02 | API repeatedly disappears | CrashLoopBackOff: previous logs, bad configuration, verified recovery |
| K03 | Service exists but requests fail | Service selector/targetPort mismatch, EndpointSlice inspection, restored transaction |
| K04 | Healthy-looking pod receives no traffic | Readiness failure, probe reproduction, healthy endpoint return |
| K05 | API cannot reach database | Enforced NetworkPolicy denial, DNS versus TCP evidence, least-privilege repair |
| K06 | New pod stays Pending | Requests/quota/scheduling constraints, events and successful scheduling |
| K07 | Support operator receives Forbidden | ServiceAccount/RoleBinding inspection, scoped grant and denied excessive permission |
| K08 | Database pod cannot mount storage | PVC/storage-class diagnosis, controlled repair, retained-record verification |
| K09 | Deployment breaks existing requests | Failed rollout diagnosis and rollback, migration compatibility caveat |
| K10 | Maintenance interrupts a workload | Drain/rescheduling with workers, local storage limitation, validated recovery |

These are scenario outlines, not runnable incident definitions. Before simulator integration each needs the full existing incident contract: complaint, business impact, severity/SLA, actual fault, diagnostic evidence, resolution criteria, automated service validation, progressive hints, separate instructor solution, RCA template and reset. Learner screens must not reveal the fault name/solution just because it is listed in this engineering planning document.

For portfolio credit retain reviewed manifests/chart, architecture topology, sanitized commands/results, real screenshots, failure-to-recovery narrative, validation, and actual operator/run timestamps. Build automation evidence demonstrates the repository's capability; Mando's independent competency requires his observed exercise work. Do not claim measured recovery times, completed exercises or production cluster operations from a successful install alone.

## Sources

- [kind quick start and Windows binaries](https://kind.sigs.k8s.io/docs/user/quick-start/)
- [kind loopback API and port configuration](https://kind.sigs.k8s.io/docs/user/configuration/)
- [Kubernetes maintained releases](https://kubernetes.io/releases/)
- [Client/server version skew](https://kubernetes.io/releases/version-skew-policy/)
- [NetworkPolicy enforcement requirements](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
