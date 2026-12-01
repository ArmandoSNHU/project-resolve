# Portfolio and customer delivery templates

All examples are synthetic. These are templates and proposed exercises, not completed engagements or incident case studies. Replace blanks with evidence from real lab runs; do not invent customer endorsements, performance gains or resolution times.

## Discovery example — Northstar Parts

Synthetic customer: Northstar Parts wants an order-status portal and signed notifications to its local fulfillment service. Customer users must only see their organization. Support needs audited access to diagnose delivery failures. Stakeholders: customer administrator, fulfillment developer and support lead.

Questions to resolve: source of identity and required SSO protocol; tenant membership owner; event schema and retention; expected request/event volumes; acceptable delay and retry policy; escalation contacts; onboarding sign-off; permitted diagnostic data. Capture actual answers during the scenario rather than assuming contractual SLAs.

| Requirement | Proposed acceptance test | Owner / result |
|---|---|---|
| Tenant separation | Customer A cannot read/update B's ticket, including guessed IDs | Unassigned / not run |
| Enterprise sign-in | Authorized account signs in through OIDC; disabled account denied | Unassigned / not run |
| Reliable notifications | Local receiver accepts signature; retry has one side effect | Unassigned / not run |
| Supportability | Correlate one delivery through logs/traces and audit support access | Unassigned / not run |

## Solutions architecture proposal template

- Customer objective and business process: ____
- Discovery requirements, assumptions and open questions: ____
- Component/context diagram and trust boundaries: ____
- Identity flow, roles and tenant mapping: ____
- API schema, webhook signature and delivery guarantees: ____
- Volume/latency/retention targets (explicitly proposed or measured): ____
- Failure modes, retry limits, recovery and support ownership: ____
- Alternatives and tradeoffs: ____
- Implementation milestones, acceptance evidence and rollback: ____
- Out-of-scope work and customer sign-off: ____

For Northstar Parts, the starting proposal is the shared platform with a tenant-scoped local webhook receiver and OIDC login. A second scenario, Cedar Services, requires SAML identity brokering using a second local identity fixture. A third, Harbor Logistics, focuses on migration/import validation and idempotent replay. All three are Phase 7 deliverables; no deployment has been accepted.

## Customer implementation guide outline

1. Confirm discovery answers and record the approved acceptance matrix.
2. Create synthetic organization and least-privilege administrator membership.
3. Register exact OIDC redirect URIs or SAML entity ID/ACS URL and validate certificate trust. Record configuration names and key versions, never secret values.
4. Configure tenant settings and register only the local allowlisted integration destination.
5. Generate credentials locally; exchange through the lab's approved secret flow.
6. Run positive and negative API/SSO tests and deliver one signed event.
7. Verify tenant isolation, retry/deduplication, monitoring and operator support access.
8. Obtain scenario acceptance, record outstanding limitations and hand over recovery/support instructions.

Executable commands will be added with the implementation. Do not use this outline as evidence of a completed setup.

## Troubleshooting runbook template

Record service, symptom, affected tenant/run ID, severity and first-observed time. Start with live/readiness checks and a customer transaction; compare failures from browser, proxy, API and worker vantage points. Capture DNS/TCP/TLS/HTTP evidence before changing configuration. Follow the request ID into logs and traces, then inspect relevant DB/cache/queue state. Form and test one hypothesis at a time. Apply only a scoped authorized repair, validate the business workflow, check other-tenant noninterference and run recovery. Escalate when evidence identifies a reproducible product defect or when the repair exceeds lab authority.

Each implemented runbook must include exact commands, expected successful and failed outputs, prerequisites, rollback, timeout and escalation boundary. Never list a hypothetical command as verified.

## RCA / incident case-study template (all exercises)

| Field | Evidence to supply |
|---|---|
| Identity | Exercise/run ID, fixture version, synthetic tenant, author |
| Complaint and impact | Original symptom, affected workflow/users, observed scope |
| Severity/SLA | Assigned target and actual acknowledgment/resolution timestamps |
| Timeline | Time, observation/action, evidence link; distinguish inference from observation |
| Reproduction | Minimal prerequisites and repeatable steps |
| Hypotheses | Expected evidence, actual result and why rejected/retained |
| Root cause | Mechanism and evidence connecting it to the symptom |
| Resolution | Scoped change, authorization and rollback |
| Validation | Exact commands/output, customer workflow, isolation and recovery results |
| Prevention | Proposed correction, regression test and owner; do not claim it already shipped |
| Communication | Customer acknowledgment, progress update and resolution summary |
| Competencies | Matrix IDs, evidence and reviewer/self-assessment |

Customer acknowledgment: “We reproduced [observed symptom] affecting [scope]. We are checking [next diagnostic step]. Our next update is due [time].”

Resolution: “Service was restored at [measured time]. [Plain-language cause] affected [workflow]. We changed [repair] and verified [customer action]. [Remaining limitation or follow-up].”

Defect escalation: include expected/actual behavior, minimal sanitized reproduction, version, severity, request/trace IDs, evidence, workaround and regression-test proposal. Do not attach credentials or complete raw token-bearing browser exports.

## Screenshot evidence throughout development

User requirement: take screenshots as work progresses, not only at the final portfolio stage. Capture each meaningful visible milestone after verifying the current running build: dashboard layout, onboarding/login, tenant separation, API/webhook results, diagnostic views, logs/metrics/traces, incident symptoms, repair validation and restored baseline. For an incident, aim for before/during/after captures with the same run ID. Avoid collecting redundant images for every minor edit.

Store raw captures in ignored `artifacts/screenshots/`. Publish only reviewed, sanitized copies under `docs/screenshots/`. Suggested filename: `YYYY-MM-DD_phase-N_feature_demo-or-live_run-id_step.png`; omit run ID when no exercise is involved. Maintain `docs/screenshots/INDEX.md` when the first reviewed capture exists, recording file, capture time/timezone, build commit (or explicitly uncommitted build), phase/feature, demo/live mode, run ID if applicable, viewport and what the image proves. Link captures from relevant case studies and milestone notes.

Check every image for passwords, tokens, cookies, authorization headers, private account details and unrelated applications before sharing or committing. Prefer capturing a safe view rather than editing secrets out afterward. Use synthetic customer records. Clearly distinguish design mockups, demo fixtures and actual running-system evidence. Screenshots complement automated checks and logs; they do not prove a backend operation succeeded by themselves.

For UI work, capture the principal desktop view and a representative narrow viewport when layout changes affect responsiveness. Restart changed services before live captures. Use the computer-use skill to take the screenshots yourself: Mando explicitly authorized project-scoped navigation/viewing and screenshot capture. Do not ask the user to supply screenshots or repeat this authorization. Other side effects remain governed by existing safety rules. If the environment cannot capture a screen, record the missing evidence and reason in STATE.md rather than inventing an image. Screenshot inventory and current availability belong in STATE.md and the capture index.

## Future demonstration sequence

1. Show real startup/readiness output and explain the architecture/topology.
2. Sign into two synthetic tenants and demonstrate access isolation.
3. Onboard a customer, call the REST API and observe a signed webhook.
4. Start one authorized exercise without opening instructor solutions.
5. Investigate real logs/probes/traces; explain each hypothesis and repair.
6. Show automated validation, measured elapsed time, customer communication and RCA.
7. Reset the lab, verify baseline and show the competency evidence record.

Save raw artifacts under ignored `artifacts/`. Publish only deliberately reviewed extracts under `docs/case-studies/` when real cases exist. A demo recording must state its date, commit, test results and limitations. Current screenshot and automated-test evidence is linked from README.md; STATE.md owns implementation progress. No completed incident case study is implied by these templates.
