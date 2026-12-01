# Linux Operations implementation plan

**Goal:** Deliver the user-approved diagnostic container and Bash tooling, with reproducible Linux evidence.

**Approved design:** Optional Compose tools profile; non-root Linux shell; only project networks; no host ports, Docker socket, credentials or host filesystem mounts. Bounded DNS/TCP/HTTP probes target fixed project services. A disposable permission exercise demonstrates inspect/repair/verify without changing application data. Full VM/systemd/SSH and packet capture remain later work.

**Architecture:** Reuse the pinned Python Debian Bookworm image for Bash and standard-library behavioral tests; pin added Debian tool packages. Attach the one-shot container only to the internal data network for API/database/cache diagnostics. It intentionally cannot check NGINX on edge. Read-only root, bounded tmpfs, all capabilities dropped, no-new-privileges and CPU/memory/PID limits.

**Files:** `linux/Dockerfile`, `linux/packages.lock`, `linux/diagnose.sh`, `linux/permissions.sh`, `linux/test_linux.py`; tools service in Compose; operations/security/test/competency documentation and investigation record.

**Execution:** Follow test-first implementation directly in the existing project branch; user requires work only in this directory. No delegation needed.

- [x] Reproduce baseline tests; inspect official support and package versions.
- [x] Write and run failing tests for fixed targets, dry-run without network calls, capability checks, truthful aggregate failure and disposable permission recovery.
- [x] Implement scripts and hardened tools service; verify tests and ShellCheck in Linux.
- [x] Run real dependency probes and permission recovery; capture sanitized evidence and a browser screenshot of the actual report if Windows computer-use remains unavailable.
- [x] Update layer docs, troubleshooting record and state; run core regression suites and scoped live validation.
- [ ] Review secrets and exact diff, commit and push one milestone; verify remote matches.

Success means tests pass, live probes return measured results, permission failure is reproduced and repaired only inside temporary lab storage, and documentation distinguishes automation evidence from the user's completed exercises.
