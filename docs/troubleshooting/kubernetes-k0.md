# Kubernetes K0 investigation

2026-12-02 tooling selection: official kind0.33.0 release defaults to a digest-pinned Kubernetes1.37.0 node. Current Kubernetes patch is1.37.3, but registry inspection of kindest/node:v1.37.3 returned not found. Chose the official release-tested digest, recorded the patch gap, and selected same-minor kubectl1.37.3. No claim of full patch currency or cluster acceptance.

Missing installer module failed before implementation. Checksum, existing-file preservation, environment filtering and unverified-execution refusal are covered by script tests. Official binary checksum fetches, actual downloads and executable-version checks succeeded. No model/runtime/cloud provisioning or host-level installation. Cluster lifecycle failures/acceptance will be recorded separately as they occur.
