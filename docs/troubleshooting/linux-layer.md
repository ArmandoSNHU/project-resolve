# Linux layer: implementation investigation

## Context and reproduction

On 2026-12-01 the user approved an optional Linux diagnostic container and Bash tools. Core services already used Linux containers, but there was no dedicated operational shell or tested Linux diagnostic report.

## Test-first evidence

Ten behavioral test methods were written before the scripts. Running `linux/test_linux.py` in a non-root Linux container with networking disabled produced `Ran 10 tests in 0.059s` and `FAILED (failures=14)`; parameter subtests explain why failures exceed methods. Bash reported the scripts absent and returned 127. This was the intended implementation gap, not a customer outage. No speculative network repair was attempted.

## Resolution design

Added fixed-target Bash probes, dry-run/capability modes, bounded commands, sanitized result rows and aggregate failure exit status. Added a temporary filesystem permission demonstration with root refusal and exact-path cleanup. Container restrictions and network vantage are documented in [Linux Operations](../LINUX_OPERATIONS.md).

## Verification

### Test stubs bypassed on a noexec filesystem

The first implemented test run returned `FAILED (failures=6, errors=1)` after `Ran 10 tests in 0.638s`. Simulated failures returned success and the expected call-log file was missing. The hypothesis was that executable stubs in temporary storage were not selected. Inspection with `command -v`/`type -a` showed `/usr/bin/curl` rather than the temporary stub; `findmnt -no TARGET,OPTIONS /tmp` confirmed `/tmp rw,nosuid,nodev,noexec,relatime,size=32768k`.

Root cause: Bash skipped non-executable PATH candidates on the noexec mount and fell through to installed tools. This first run therefore contacted the fixed real lab targets instead of injecting the intended stub failures; it did not prove failure handling. No application fault was injected and no unrelated destination was contacted.

Fix: bake executable stubs into the read-only image outside the normal runtime PATH, use temporary storage only for call logs, and assert the selected executable path before each test. Keep `noexec` explicit in Compose instead of relaxing it. Fresh container verification returned `Ran 10 tests in 0.602s` / `OK`; ShellCheck also passed. This is a Linux mount/command-resolution debugging case, not a completed training incident.

Final results belong in [VERIFICATION.md](../VERIFICATION.md). Mocked network failure tests do not establish a real outage recovery. The real permission demonstration and live dependency checks are recorded separately. No completed learner incident or operator resolution time is inferred from automated implementation tests.
