# Postman CLI integration investigation - 2026-12-01

Scope: Windows npm-installed Postman CLI 1.96.0 against the existing localhost lab. No application outage or customer impact occurred.

The initial credential-free liveness probe exited 0 but ran zero assertions. It proved CLI/report capability only. Inspection showed Postman uses `run.summary.executedRequests` and `run.summary.tests`, unlike the anticipated Newman stats structure. Raw reports also contain headers, request bodies and response data. The runner therefore reads the actual schema, rejects missing counts and exports only an explicit aggregate allowlist. No raw report is committed.

Test-first runner discovery initially failed with ModuleNotFoundError before implementation. Nine tests then passed. Review identified two cleanup risks: a preflight failure retained an old passing summary, and exclusive-create failure could delete a preexisting environment file. Added tests reproduced `Ran 11 tests in 0.012s` / `FAILED (failures=2)`. Fix: invalidate summary before preflight and unlink the environment only if this invocation created it. Final full script suite: `Ran 13 tests in 0.016s` / `OK` (11 runner, 2 existing safety).

Authenticated verification: 14 requests, 14 assertions, zero failures and CLI exit 0. A separate no-auth liveness collection deliberately asserted false: exit 1, one assertion, one failed assertion. This was a harness negative control, not an injected service fault. Temporary reports and credentials were removed; only reviewed aggregate evidence remains. No service restart was required because application code/configuration did not change.

Capture preparation found port 8099 occupied. The shell sequence mistakenly continued to launch a report server despite the failed probe; that invocation was stopped. The corrected single-process flow checked port 8107 and started only after success. Capture used 8107, then the server was stopped. No existing listener was terminated or host settings changed. The harmless favicon 404 did not affect report capture. Future temporary servers must gate startup on a successful bind probe.

Resolution criteria: exact CLI version; no credentials in argv/committed collection; all acceptance assertions pass; false assertions cause nonzero exit; cleanup and stale-result tests pass. [Runbook](../POSTMAN.md), [reviewed screenshot](../screenshots/2026-12-01_postman-verification.png). No exercise completion or resolution-time metric is claimed.
