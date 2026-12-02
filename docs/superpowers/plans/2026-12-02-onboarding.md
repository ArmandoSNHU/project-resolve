# Customer Onboarding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement task-by-task.

**Goal:** Persist and verify onboarding for existing synthetic organizations.
**Architecture:** Forced-RLS onboarding state and versioned organization transactions, OIDC administrator endpoints, React wizard.
**Tech Stack:** Existing pinned FastAPI/Psycopg/PostgreSQL/React; no new dependency.
**Spec:** docs/superpowers/specs/2026-12-02-onboarding.md

## Global Constraints
Preserve existing data/secrets/certificates; localhost only. No public signup or external sends. Acceptance measured, no exercise credit. Existing feature branch and full-auto commits/pushes authorized.

## Review Focus
Wrong role on POST despite generic member-create rule; stale acceptance after organization change; partial transaction/audit failure; failed readiness represented as accepted; stale frontend response after tenant change.

### Task1: Server contract and persistence
- [x] Write failing tests backend/tests/test_onboarding.py using isolated test DB and existing OIDC fixtures.
- [x] Add backend/migrations/004_onboarding.sql; Store methods and explicit administrator dependency/endpoints in app.py.
- [x] Run red/green + full backend suite; update docs/API.md docs-as-contract.
- [x] Back up/apply migration/restart API and verify real authorization/state; document and commit/push.

### Task2: Wizard and real acceptance
- [x] Write failing frontend tests, add OnboardingPanel.tsx and navigation; reuse organization form.
- [x] Run all relevant suites; rebuild/restart web.
- [x] Execute Northstar and Cedar administrator onboarding, failed/stale acceptance, audit/isolation and restart persistence. Capture reviewed screenshots.
- [x] Update operations/test/security/evidence/STATE; secret review, commit/push.

Pre-flight interfaces: OrganizationUpdate.version becomes confirmation version after atomic increment. Acceptance endpoint consumes that version; status/handoff compare it to current organization version. Existing generic POST role permission must be narrowed explicitly for onboarding. Bootstrap strings have no role and must be denied.

Ruling: execute inline in current authorized feature branch; independent reviewer unavailable due usage limit, so local review/test evidence will be disclosed. No merge. Existing user opted out of design/process confirmations.

Task1 verification:67 backend tests passed, one existing warning. Live Northstar server flow all200 with seven passed checks; backup/migration/restart complete. Source/docs aligned. Task2 remains.

Task2 complete:26 frontend tests, both admin wizard flows, settings invalidation, API restart persistence and real Redis failure/recovery verified. Three reviewed screenshots. Local review corrected loading/pending status and button contrast; no independent final review available.
