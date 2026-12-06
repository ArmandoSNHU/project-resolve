# Namespace policy verification corrections

2026-12-06, local Kubernetes1.37/kubectl1.37.3. Source review found existing matching-label namespaces could be adopted without a saved UID, or missing recorded ones recreated; partial pod auditing missed alternate volumes/hostports/procMount; broad PodSecurity matching could accept the wrong violation. No unknown namespace or unsafe live pod was created. Regression run2failures/2errors confirmed missing guards.

Fix: refuse adoption/recreation, create only truly new namespace, conditional UID/resourceVersion JSONPatch for existing labels, refuse server warnings. Audit regular/init/ephemeral containers and Restricted volume types; match exact Pod/name/policyversion and violation, quota name and requests.cpu. Focused tests passed.

Live acceptance then failed privilegedcase: API schema rejected privilegedtrue combined with allowPrivilegeEscalationfalse before PodSecurity. The negative-check matcher correctly failed acceptance. Changed only the dryrun fixture to allowPrivilegeEscalationtrue, after a regression first failed. Final234tests in9.007s OK; all5liveadmissionchecks passed. Original9podUIDs andquotaUID preserved;26protectedfiles unchanged andbothgatewaysready. No workload repair/restart, data loss or completed learner exercise claim. See ../evidence/kubernetes-namespace-policy.json and ../screenshots/INDEX.md.
