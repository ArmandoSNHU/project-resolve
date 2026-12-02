# K1 deployment investigation — 2026-12-02

## Docker multi-platform image import

First ordered deployment built and loaded API/web, then failed while loading the pinned PostgreSQL image; no application Kubernetes resources had been created. Docker pull passed. Reproducing kind load returned exit1: containerd import with --all-platforms referenced an unavailable content digest. This matches the documented Docker containerd image-store issue at https://kind.sigs.k8s.io/docs/user/known-issues/.

The loader now guards the saved node and pulls only the three fixed infrastructure digests using that node's crictl. Local app images still use kind load. Regression first failed for missing loader; passed after implementation. Actual infrastructure pulls subsequently passed. No Docker settings, existing Compose images/volumes, or unrelated containers changed.

## Repeated local build index

The first retry rebuilt an unchanged API source tag and produced a different Docker image index. The saved-image equality guard refused before any application resources were created. Attempting to restore the original local index failed because it was no longer addressable in Docker. The original image still existed inside kind. Compared Docker's rebuilt image against the original node image: filesystem diff_ids, architecture, OS and Env/Cmd/Entrypoint/WorkingDir/User/ExposedPorts/Labels all matched. Explicitly reconciled only this pre-deployment build index; retained all content.

Runner now verifies and reuses saved image IDs without rebuilding. Unknown existing tags and changed recorded tags refuse; two regression tests failed before the helper existed and passed afterwards. This avoids relying on nondeterministic index/attestation metadata. No user/data/certificate replacement was performed.

## Acceptance status

Workload rollout completed with17 recorded resources; five workloads Ready and initialization Job succeeded. Trusted9443 Northstar/Cedar login, cross-tenant/role denial, both-way cross-deployment401 and Northstar onboarding7/7 passed. Database schema6/memberships5/organizations2; one synthetic ticket retained. Backup/restore and restart persistence are still pending; K1 is not yet complete.
