# Diagnostic RBAC acceptance corrections

December5,2026. Local Kubernetes1.37 / kubectl1.37.3. Fresh source review found two false-positive paths before live verification. First, `auth can-i create pods/exec` parses a named pod rather than the exec subresource. It could report denial even if exec were allowed. Second, checking only Forbidden identity/resource could accept a preliminary deployment GET denial as proof of PATCH denial.

Hypotheses were confirmed by inspecting command construction/matcher and writing failing tests. The exact-argument regression failed; the expanded matcher contract errored before implementation. Corrections use `auth can-i create pods --subresource=exec` (and portforward) and require the exact forbidden verb/namespace along with identity/resource. Regression also rejects cannot-get-deployments for an expected patch denial and wrong namespaces. No real exec/portforward or workload change was attempted.

Final full scripts: Ran224tests in8.411s / OK. Seven real authorization cases subsequently passed; repeated apply preserved resource UIDs, gatewaysready,26protectedfiles unchanged. No unsuccessful live repair is claimed. Evidence: ../evidence/kubernetes-diagnostic-rbac.json. No learner credit. Operational lesson: validate the exact requested authorization action, not any error against the same resource.
