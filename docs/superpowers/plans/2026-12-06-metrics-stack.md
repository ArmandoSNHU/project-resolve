# Metrics stack implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Real private scrapes, authenticated dashboard and local alert/recovery.
**Architecture:** Composeoverlay with dedicated internalnetwork, provisionedconfig and private stablecredentials; fixed guarded operator.
**Tech Stack:** Prometheus3.16.0/Grafana13.3.2, existingPython/Compose/TLS.
**Spec:** ../specs/2026-12-06-metrics-stack.md

## Review focus
Unownedports/networks/volumes, secretpartialstate/links, credentialredirectleak, anonymousdashboard exposure, fixedscrapes/boundedruntime, recoveryalwaysruns.

- [x] Fail tests for config containment, secretpreservation/drydefaults and fixed API access.
- [x] Implement config/dashboard/Compose/operator; fullscripts and actualpromtool config/rules checks.
- [x] Freshreview, start/realscrape/dashboard/anonymousdeny/alert/recovery/restartpreservation, screenshot/docs/evidence and verifiedpush.

Implementation, review, live acceptance and documentation complete; commit/push checkpoint follows.
