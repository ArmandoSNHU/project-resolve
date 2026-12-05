# Structured diagnostics implementation plan

> **For agentic workers:** Use superpowers:executing-plans to implement task-by-task under existing full-auto authorization.

**Goal:** Matching bounded read-only diagnostics from PowerShell and Bash for fixed local gateways.
**Architecture:** Standard-library Python engine plus thin shell launchers; deadline-enforced worker isolates blocking DNS.
**Tech Stack:** Existing Python, PowerShell, Bash; no new dependencies.
**Spec:** [diagnostics design](../specs/2026-12-04-diagnostics-design.md).

## Global constraints

Only compose8443/kubernetes9443, localhost, /health/ready. Default dry-run; no arbitrary targets, redirects, credentials, proxies, TLS bypass or host changes. Preserve existing services/secrets/certificates/data.20second total deadline,3second socket timeout. JSONschema1; exit0 success/preview,1 probe failure,2 invalid input.

## Review focus

Unknown/injected target must fail before I/O; external DNS answers must never connect; TLS failure must stop HTTP; redirects must not follow; expired/stalled subprocess must produce sanitized bounded failure. Tests below cover each.

## Task1: Probe contract and engine

Files: scripts/diagnostics.py and scripts/test_diagnostics.py. Interface: probe(target)->dict, main(argv)->exit int, run_bounded(target)->dict.
- [x] Add failing tests for dry-run no I/O, invalid target, unsafe DNS, TCP refused/timeout, TLS verification, redirect/no body access, healthy actual loopback fixture and total deadline.
- [x] Implement fixed-target engine and sanitized timestamped per-layer output; verify focused and full script suites.

## Task2: Shell parity and live evidence

Files: scripts/diagnose.ps1, scripts/diagnose.sh; wrapper integration tests in scripts/test_diagnostics.py.
- [x] Add failing shell parity/default/exit tests; replace old arbitrary-port wrappers with quoted fixed-target launchers.
- [x] Run both shells against actual gateways and compare classifications (timestamps/timing may differ). Capture positive and controlled fixture failures; document unavailable service states honestly.
- [x] Review implementation, update STATE/OPERATIONS/SECURITY/TEST_MATRIX/VERIFICATION and troubleshooting evidence. Scan exact staging, commit and push feature/phase1-core, verify remote hash. Continue isolated diagnostic targets/K2.

Execution ledger:206testsOK. Shell negative parity and isolated fixture positives verified; positive retained gateways await Docker startup approval. Read-only review fixes completed. Browser capture unavailable. No services changed.

December5 completion: user approved engine startup; both shells pass all four live gateway checks. PID-reuse recovery regression fixed;208testsOK. Reviewed actual evidence-report screenshot captured. Continue isolated targets/K2.
