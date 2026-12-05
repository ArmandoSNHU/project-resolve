# Isolated diagnostics implementation plan

> Use superpowers:executing-plans under existing full-auto authorization, with test-first implementation and scoped live acceptance.

**Goal:** Real isolated HTTP faults/reset and bounded internal probes without disturbing app services.
**Architecture:** One standard-library image, target service on new internal network, two one-shot probe profiles on isolated/data networks.
**Tech Stack:** Existing pinned Python3.12.16 base, Docker Compose, host Python operator; no new packages.
**Spec:** ../specs/2026-12-05-isolated-diagnostics.md

## Constraints and review focus

Fixed project/engine and target names only; no secrets/hostports/hostnetwork/admin capabilities. Refuse unknown profiles, unsafe DNS, malformed mode files, external redirects, wrong network ownership. Runtime failure must remain structured; health/reset must work during faults. Existing data/identity untouched.

## Tasks

- [x] Write failing scripts/test_isolated_diagnostics.py covering probe allowlist, no-I/O preview, unsafe DNS, real server modes and reset, manifest containment and operator no-mutation defaults.
- [x] Implement diagnostics/fixture.py (HTTP target/mode CLI), diagnostics/probe.py (bounded JSON probes), diagnostics/Dockerfile and compose.diagnostics.yaml. Run focused tests.
- [x] Implement scripts/isolated_diagnostics.py fixed commands, network ownership guards and dry-default start/probe/mode/reset. Verify full scripts suite and review.
- [ ] Dry-run/build/start only target; perform baseline/fault/reset cases, missing DNS and closed TCP, internal probes and noninterference checks. Capture actual evidence, update operations/security/test/state docs, scan exact staging and push verified milestone. Continue K2 access controls.
