# K1 deployment investigation — 2026-12-02

## Docker multi-platform image import

First ordered deployment built and loaded API/web, then failed while loading the pinned PostgreSQL image; no application Kubernetes resources had been created. Docker pull passed. Reproducing kind load returned exit1: containerd import with --all-platforms referenced an unavailable content digest. This matches the documented Docker containerd image-store issue at https://kind.sigs.k8s.io/docs/user/known-issues/.

The loader now guards the saved node and pulls only the three fixed infrastructure digests using that node's crictl. Local app images still use kind load. Regression first failed for missing loader; passed after implementation. Actual infrastructure pulls subsequently passed. No Docker settings, existing Compose images/volumes, or unrelated containers changed.

## Repeated local build index

The first retry rebuilt an unchanged API source tag and produced a different Docker image index. The saved-image equality guard refused before any application resources were created. Attempting to restore the original local index failed because it was no longer addressable in Docker. The original image still existed inside kind. Compared Docker's rebuilt image against the original node image: filesystem diff_ids, architecture, OS and Env/Cmd/Entrypoint/WorkingDir/User/ExposedPorts/Labels all matched. Explicitly reconciled only this pre-deployment build index; retained all content.

Runner now verifies and reuses saved image IDs without rebuilding. Unknown existing tags and changed recorded tags refuse; two regression tests failed before the helper existed and passed afterwards. This avoids relying on nondeterministic index/attestation metadata. No user/data/certificate replacement was performed.

## Acceptance status

Workload rollout completed with17 recorded resources; five workloads Ready and initialization Job succeeded. Trusted9443 Northstar/Cedar login, cross-tenant/role denial, both-way cross-deployment401 and Northstar onboarding7/7 passed. Database schema6/memberships5/organizations2; one synthetic ticket retained. Backup/restore and restart persistence are still pending; K1 is not yet complete.


## Windows backup copy path

The first custom-format resolve backup was saved, but copying it into the owned PostgreSQL pod failed. Reproduced kubectl cp exit1: `one of src or dest must be a local file specification`. Windows drive-colon syntax was parsed as a remote source. Source database and archive were preserved; the newly created empty disposable target was retained for inspection. Added a regression and changed the copy source to the repository-relative path (kubectl already runs in the fixed project root).

After the fix, application and Keycloak custom dumps restored into separate newly generated disposable databases with matching aggregate counts. Source resolve counts: organizations2/tickets1/memberships5/onboarding1/audits3. Source Keycloak counts: realms2/users6/clients14/credentials6. Successful disposable targets were removed; private archives retained. Full suite at this point `Ran 162 tests in 2.033s` / `OK`. Workload restart/persistence verification follows separately.


## Forward recovery and Kustomize packaging

After web pod replacement, kubectl initially retained the listener until a request exposed the lost pod connection. Initial recover correctly refused a still-running process. A trusted readiness probe caused the stale forward to exit; archived its private record/log and started a new fixed loopback forward. Added bounded probe/exit-wait recovery and healthy-forward reuse, with failed-then-passing regressions. A second actual web restart followed by the revised recover returned trusted_gateway_ready=true. No process was killed by PID; a still-running unresponsive process remains an explicit refusal.

Kustomize initially rejected an overlay referring to an ancestor base as a cycle. Moved the base beside overlays under infra/kubernetes, retained root as a facade, and used generated public resources with a source-agreement test. kubectl client dry-run emits sequential JSON documents rather than one List; added bounded stream decoding/scope and resource-set validation. Actual rendering produced14 public objects; private Secrets remain runtime-only. Repeated deployment uses this Kustomize path.

The failed-copy disposable target was explicitly verified empty and removed by its exact generated name; source databases and every backup retained. Five-workload restart preserved PVC UID and both database count vectors. Fresh Northstar login200, retained ticket200/count1 and handoff200/version2/seven passed checks/exercise_credit=false. Final script run before delivery:165 tests OK.
