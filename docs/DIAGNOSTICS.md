# Fixed gateway diagnostics

Run from the repository with Python, PowerShell or Bash already installed. These are read-only host-loopback checks. The default only previews the target; `--run` / `-Run` performs the checks. No credentials are needed.

```powershell
pwsh -NoProfile -File scripts/diagnose.ps1 -Target compose
pwsh -NoProfile -File scripts/diagnose.ps1 -Target compose -Run
pwsh -NoProfile -File scripts/diagnose.ps1 -Target kubernetes -Run
python scripts/diagnostics.py --target compose --run
```

```bash
bash scripts/diagnose.sh --target compose
bash scripts/diagnose.sh --target compose --run
bash scripts/diagnose.sh --target kubernetes --run
```

Only `compose` (localhost8443) and `kubernetes` (localhost9443) are accepted. The old arbitrary `-Port`/positional port interface is removed. Execute Bash on the same host as the listener; WSL or a container's loopback is not assumed to reach Windows. Git Bash on Windows was used for the recorded comparison.

Both wrappers return the same JSON schema. `checked_at` is UTC; `elapsed_ms` uses a monotonic clock. Checks run in DNS → TCP → TLS → HTTP order; subsequent layers are skipped after a failure. Child execution has a20second deadline and sockets have3second timeouts. DNS must contain127.0.0.1 and only loopback answers; the connection uses127.0.0.1 directly, preserving localhost SNI and HTTP Host.

| Exit / result | Meaning and next step |
|---|---|
| 0 / dry_run true | No network or CA-file read performed; not a health result |
| 0 / ok true | DNS/TCP/TLS and HTTP200 readiness status passed; not a customer transaction |
| 1 / connection_refused | No accepting listener at the fixed address/port; inspect engine, service and owned forwarding state |
| 1 / resolution_failed or unsafe_dns_answer | Resolver failed or returned an out-of-scope address; no TCP connection attempted |
| 1 / ca_unavailable | Project public CA is missing, linked, oversized or cannot load; preserve existing certs and inspect setup |
| 1 / certificate_invalid | Certificate chain/name/time verification failed; do not bypass TLS |
| 1 / tls_failed | TLS handshake/protocol/transport failed; compare listener protocol and server state |
| 1 / timeout or deadline_exceeded | A socket stage or total worker exceeded its bound; unknown stages are not counted as passes |
| 1 / redirect_refused | HTTP3xx returned; redirect was not followed |
| 1 / http_unhealthy | Non-200 readiness status; compare dependency readiness using existing authorized operator checks |
| 1 / http_protocol_error | Invalid HTTP response; no response body is retained |
| 1 / probe_unavailable | Child failed or returned invalid output; no raw stderr is printed |
| 2 / invalid_arguments | Invalid target/options; no probe performed |
| 127 / python_unavailable | Shell launcher cannot find Python |

TLS verification uses `certs/resolve/ca.crt` explicitly. It does not modify or test the OS/browser trust store. Output contains negotiated protocol, public leaf-certificate SHA256/expiry and HTTP status only. Bodies, headers, exceptions, cookies and authentication material are never included. Proxy variables and TLS key-log environment are not passed to the worker. HTTP redirects are never followed.

## Executed evidence and limits

On December4local, both PowerShell and Git Bash reported DNS pass/TCPconnection_refused/TLS+HTTPskipped and exit1 for both retained gateways. The Docker named pipe was absent, its service stopped and no Docker Desktop/backend process was found. This establishes endpoint unavailability, not a failure in application code. [Recorded four-run results](evidence/diagnostics-host.json) contain actual timestamps and durations. Starting the shared engine awaits user approval because it can restart unrelated containers.

The suite exercised real ephemeral loopback TLS/HTTP200, redirect302, unhealthy503 and untrusted certificates, without changing live services. These fixtures establish probe behavior, not current deployment health. No new screenshot was captured: browser access reported unavailable. Positive live gateway checks, isolated fault-target services, internal DNS/TCP diagnosis and K2 controls remain pending. No learner exercise completion is claimed.

Implementation references: [Python SSL contexts](https://docs.python.org/3/library/ssl.html) and [subprocess timeout handling](https://docs.python.org/3.13/library/subprocess.html). Explicit SSLContext configuration avoids automatic SSLKEYLOGFILE handling; subprocess.run handles child termination on timeout.


## December5 recovery result

Startup was approved and Docker Desktop started successfully. Both shells now pass all four checks for both retained targets, exit0; [positive recovery evidence](evidence/diagnostics-recovery.json) supersedes December4runtime unavailability. Compose readiness briefly returned503 during identity warmup, then200. Kubernetes needed stale PID-record recovery: the PID belonged to a different executable, which was left untouched. Owned forwarding now verifies system-trusted readiness. Script suite208testsOK;26protected files unchanged. An actual evidence-report screenshot is indexed under screenshots/INDEX.md. Isolated fault targets/internal probes/K2 remain pending.
