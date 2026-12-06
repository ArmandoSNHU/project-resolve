# Request telemetry implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Bounded real request metrics and safe structured logs for subsequent local observability.
**Architecture:** resolve/telemetry.py wraps official client with private registry; app middleware observes templates/status/duration and returns generated requestIDs. Internal scrape is explicitly denied at all gateways.
**Tech Stack:** Existing FastAPI/Python3.12 and prometheus-client0.26.0 hashpin.
**Spec:** ../specs/2026-12-06-request-telemetry.md

## Review focus
Unhandled exceptions, attacker methods/paths/headers, registry isolation/concurrency, scrape recursion/publicexposure, unchanged tenant authorization and bounded label cardinality.

- [x] Add backend tests for telemetry behavior and gateway contract regression; reproduce missing implementation failure.
- [x] Pin official client and implement telemetry/middleware/internalendpoint; update API contract and gateway deny rules; focused/full suites.
- [x] Fresh review, scoped live rebuild/restart, actual internal samplecounts/publicdenial/secretcanaries/readiness and preservation; docs/evidence/screenshots/save/push.

K2 CNI/operationalwork remains tracked; this is Phase5foundation only. No runtime success claimed before acceptance.


Task1/2complete: missingmodule andgatewayrule RED→GREEN. Finalreviewfixed omittedidentitygateway andfailedscrapeexclusion withfailingregressions. Fullbackend175passed/scripts236OK; outboxrollbackDBassertionretained;Kustomizesourceupdated. Actualfault/recoverypreviewfailure corrected andrerunpassed. Task3livecounter/publicdeny/log/redaction/outage/reset/preservationevidence saved. No deferredfindings; stagingreview/savepush follows.
