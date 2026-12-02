# K0 implementation plan

Use executing-plans/test-first/verification-before-completion. Preserve retained Compose data and credentials. Local review; independent reviewer unavailable.

1. Failing local tool download/checksum/preservation/default-dry-run tests; fixed version lock and installer. Download only fixed public binaries, verify hashes and executable versions; docs/save/push tooling layer.
2. Failing kubeconfig/ownership/context/environment/port-conflict tests; fixed kind config, durable creation intent and guarded create/verify/namespace/restart. Never delete/adopt an unrelated cluster.
3. Actual cluster build, Ready system workload/loopback/namespace/resource/restart checks and Compose noninterference; reviewed evidence, docs and push K0. Then K1 same application with separate data and explicitly designed identity origin.

Executed: tools07a1ec8 pushed; K0 guarded creation/readiness/restart and Compose noninterference passed, scripts125green. Partial-resume identity refusal regression fixed. Evidence/docs/save underway. K1 is next, not yet deployed.
