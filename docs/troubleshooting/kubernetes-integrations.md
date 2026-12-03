# Kubernetes integration upgrade: image ownership

On December 2, 2026, the retained K1 upgrade completed migrate-v10 and started the private webhook receiver/worker, then stopped before updating the API image. The API remained ready on its prior image. Both database backup/restore checks passed and original application counts remained `[2,1,5,1,3]`.

The public API manifest server-side dry-run reported one conflict with `kubectl-create` at `.spec.template.spec.containers[name="api"].image`. Reading the owned deployment with `--show-managed-fields=true` showed both the original create manager and `resolve-k1` owning that field. Default JSON inspection hides managed fields. Retrying the same server-side apply cannot resolve this ownership conflict.

The fix performs a narrow JSON patch, without force-conflicts. It validates the saved deployment UID, recorded old/new images, approved field managers, and unchanged desired configuration. The patch tests UID, resource version and old image before replacing only the image. A server dry-run precedes mutation; ordinary guarded apply and rollout verification follow. Unknown owners, image tags, UID changes and configuration drift are refused. All original credentials, certificates, initializer and persistent storage are retained.

Regression evidence: the new test first failed with missing `image_patch`; after implementation, `Ran 8 tests` / `OK`. Full script suite: `Ran 183 tests in 2.772s` / `OK`. Live retry and browser acceptance remain in progress; this record does not yet claim their success or learner exercise credit.


Live follow-up: narrow API patch/apply completed and API ready. Web guard then found only a missing `volumeMounts[2].readOnly` false field: Kubernetes omits that default. New regression first failed with configuration-drift refusal, then passed after normalizing only mount readOnly to false. Full scripts184testsOK. Guarded completion rolled API/web ready and verified original initializer/spec and application counts unchanged.

The old forward exited after web pod replacement. Recovery archived its record but left forward.log, so subsequent recover lacked forward.json and start refused an existing log. The exact archived command was verified, its PID was no longer running, and9443 was free; the log was retained under its matching archive name. Start then returned trusted_gateway_ready:true. Initial archive failure cause was not further established. Actual OIDC login200/integration200 and forgedCedar403 passed. Browser selector attempts incorrectly used link and a concatenated icon label; a button matched by Integrations succeeded. These are build troubleshooting, not learner exercises.
