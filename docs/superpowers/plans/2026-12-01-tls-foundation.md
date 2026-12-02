# Phase 2A TLS foundation implementation plan

> For agentic workers: execute inline with the executing-plans and test-driven-development skills, then independent review. User directed continuing the reviewed project; no additional process approval requested.

**Goal:** Generate project-local certificates and verify HTTPS on the real NGINX/API path without changing host trust.
**Architecture:** Optional Compose TLS overlay on the existing web service, serving loopback 8443. Keep the 8088 baseline during this preparatory milestone; redirect/cutover belongs to OIDC integration. Local Python wrapper invokes pinned existing OpenSSL, rejects replacement and contains filesystem/Compose actions. CA private key never mounts into the web service.
**Tech Stack:** Python stdlib, existing OpenSSL 3.5.5, existing pinned NGINX image and Compose.
**Spec:** ../specs/2026-12-01-identity-design.md

## Global constraints

Project root only; explicit project-resolve Compose scope; no host trust/firewall changes; private files ignored; verify port 8443 before enabling; no insecure certificate bypass; no secret values printed. No Keycloak or Kubernetes completion claim from this milestone.

## Review focus

- Preexisting/partial certificates must never be overwritten or silently regenerated.
- Symlinks and output paths must not redirect writes outside the project.
- Existing listeners must cause enable to fail before Compose mutation.
- Wrong CA and hostname must fail actual TLS verification.
- Server mounts must exclude the CA private key and unrelated secrets.

## Task 1: certificate lifecycle

Files: scripts/tls.py, scripts/test_tls.py, infra/tls extensions config if needed.
Interfaces: main(argv), generate(), verify_files(), compose_command(*args), check_port(). Fixed root/certs/resolve directory with ca.crt, ca.key, server.crt, server.key. Default dry run; --check-tools reports only version; generate --run explicitly generates. OpenSSL version gate 3.5.5. CA lifetime 365 days, leaf 90 days; RSA 3072/SHA256; CA critical CA:true/pathlen:0 and keyCertSign/cRLSign; leaf critical CA:false, serverAuth, digitalSignature/keyEncipherment and localhost/127.0.0.1 SANs.
- [x] Write failing tests for no-side-effect dry-run, no replacement, path containment, safe Compose scope, certificate content/key correspondence and unknown trust/hostname.
- [x] Run tests red; implement exclusive directory generation and cleanup only of files owned by that attempt. Fail closed on partial/preexisting output. Capture subprocess output privately.
- [x] Run tests green and actual generation; verify chain, leaf key pair, purpose, SANs and expiration. Print public certificate fingerprint and metadata only.

## Task 2: optional HTTPS gateway

Files: compose.tls.yaml, infra/nginx-tls.conf, scripts/tls.py and tests.
Interfaces: enable --dry-run/--run, disable --dry-run/--run, verify --run. Commands explicitly select root Compose files and project. Enable requires valid complete certificates, free 8443 and existing built web image; up only web with --no-deps, no migration or data changes. Disable uses base config to recreate web without HTTPS, preserving certificates. Raw Compose output captured; failure output sanitized.
- [x] Write failing checks for loopback mapping, read-only leaf-only mounts, modern TLS and occupied port refusal.
- [x] Add overlay and NGINX config preserving safe logging/security headers and frontend/API behavior. Keep HTTP temporarily for existing baseline tooling.
- [x] Verify rendered config without exposing secrets; enable after dry-run and validate HTTPS /health/live and /health/ready with explicit CA, hostname mismatch and untrusted-chain rejection using real handshakes. Confirm private-key/CA file paths cannot be served as static assets.
- [x] Exercise disable/re-enable and repeat readiness verification. No browser bypass or host trust import.

## Task 3: evidence and delivery

- [x] Run full script suite, existing application suites and relevant Linux suite; retain exact outputs and scope.
- [x] Record actual TLS evidence, troubleshooting, operations/security/test matrix and reviewed screenshot. Mark browser-trusted validation and OIDC still pending.
- [x] Independent review, fix important findings with red/green tests, review staged secrets and outgoing commit, push milestone, update authoritative handoff.

## Rulings

Use existing feature branch and STATE.md as durable progress; avoid a second state system or moving live project data. TLS foundation is an incremental implementation of the approved identity design, not the complete Phase 2A. HTTP remains during this step to preserve baseline diagnostics; it will redirect after OIDC cutover. No new dependency download is needed for certificate generation.

## 2026-12-02 user save point

Tasks 1 and 2 implementation/live checks done; independent review fixes verified. Task 3 documentation/capture/Git delivery remains unfinished. See STATE.md for exact counts, ACL/path findings, current service state and restart order. Do not rerun certificate generation. Temporary report server stopped on user request.

## Closure review

2026-12-02 fresh read-only review found no critical or important code/configuration findings. Script suite and live checks reproduced; screenshot and required layer documentation completed. Milestone Git delivery is tracked in STATE.md.
