# Kubernetes K0 investigation

2026-12-02 tooling selection: official kind0.33.0 release defaults to a digest-pinned Kubernetes1.37.0 node. Current Kubernetes patch is1.37.3, but registry inspection of kindest/node:v1.37.3 returned not found. Chose the official release-tested digest, recorded the patch gap, and selected same-minor kubectl1.37.3. No claim of full patch currency or cluster acceptance.

Missing installer module failed before implementation. Checksum, existing-file preservation, environment filtering and unverified-execution refusal are covered by script tests. Official binary checksum fetches, actual downloads and executable-version checks succeeded. No model/runtime/cloud provisioning or host-level installation. Cluster lifecycle failures/acceptance will be recorded separately as they occur.

## Ownership guards and actual creation

Missing kube module failed before implementation. Guard tests reject foreign context/endpoint, extra clusters, credential plugins/file references, proxy/insecure TLS, changed node/image/container labels, public binds and foreign networks before any cluster mutation. Local review found a partial-creation resume could overwrite a previously recorded namespace identity; failing record_identity regression preceded a refusal/preservation fix. Ready state is now saved only after verification succeeds.

Actual pinned image pull and kind creation succeeded on the dedicated network. Initial verification:1 Ready node,9 Ready pods, project namespace, exact loopback API,8GiB/4CPU node cap and default kubeconfig unchanged. No creation failure or destructive cleanup occurred. Restart/Compose noninterference evidence follows in VERIFICATION; no NetworkPolicy enforcement or app deployment is inferred.
