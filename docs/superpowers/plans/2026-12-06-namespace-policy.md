# Namespace policy implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Enforced Restricted Pod Security and bounded namespace resources with real admission evidence.
**Architecture:** Fixed policy manifests integrated with existing namespace and UID guards; dry-default operator audits existing pods and tests admission without persisting fixtures.
**Tech Stack:** Existing pinned Kubernetes1.37/kubectl1.37.3 and Python.
**Spec:** ../specs/2026-12-06-namespace-policy.md

## Global constraints
Owned namespace only; preserve existingdata/secrets/certificates; no workload mutation or downloads; quotas exactly as spec. Test first and verify runtime.

## Review focus
No downgrade/adoption; unsafe init/ephemeral containers; alternate volume/namespace access; admission errors must identify specific policy; every fixture command serverdryrun; no mutation via verification.

- [x] Add failing scripts/test_kube_policy.py for quota scope/drift, existing pod hardening, noIO preview and exact admission outcomes.
- [x] Add scripts/kube_policy.py, quota contract in kube_resources.py and shared restricted namespace contract in kube.py/namespace.json. Focused/full tests.
- [x] Fresh review; dry-run/install/repeat/actual admission acceptance and preservation. Record docs/evidence/screenshots, staged secret review, save/push.

Baseline e46fedc;224tests in8.290s OK; bothgatewaysready. No rulings/deferredfindings yet.


Task1/2 complete: missingmodule RED→GREEN. Final review fixes: ownership/recreation, inheritedpod privileges, precise admissionmatching — RED2failures/2errors→GREEN. Livefixture schemafailure reproduced with regressionRED1failure→GREEN; full234/234. Task3 acceptance5cases passed,9podUIDs/quotaUIDpreserved,26protectedfiles unchanged,gatewaysready. No deferredfindings. Evidence/docs complete; save/push follows staging review.
