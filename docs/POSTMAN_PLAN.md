# Local Postman verification plan

User installed Postman CLI 1.96.0 and approved continuing local API verification. Do not sign in, initialize a Postman workspace or upload reports. Current application services remain unchanged.

Design: version-gated Python runner, default dry-run, fixed local JSON collection, explicit no-report-events/no-upload flags, no redirects, bounded timeouts, sanitized child environment, temporary ignored environment/report files and aggregate-only evidence. Tokens never appear in process arguments or printed output. Configuration PUT repeats last-read editable values with its version, creating an audit revision without resetting settings. The collection retains one synthetic ticket and checks unauthorized/cross-tenant denials and stale-write conflict.

- [x] Write failing runner tests for containment, credential handling, report filtering, failure outcomes and cleanup.
- [x] Add assertions for every collection request and safe configuration roundtrip.
- [x] Implement runner, verify CLI report capabilities with a credential-free local probe, then run full collection.
- [x] Prove failure detection with an intentionally false assertion against local liveness; no injected service fault.
- [x] Document exact results, limits, troubleshooting and safe commands; review sensitive content; commit and push sequentially.

Source of truth: installed CLI help and official Postman collection/reporting documentation. `--no-report-events` disables run-event reporting and publishing in the installed telemetry scope implementation. No claim of audited zero network egress is made; this is not a firewall or sandbox for malicious collection scripts. Collections are trusted reviewed repository code.
