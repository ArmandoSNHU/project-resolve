# Learner exercise catalog

Design specifications only: none of these faults has been implemented or executed. All organizations and transactions are synthetic. Do not consult instructor material during an assessed run.

## Shared run contract

Every row is a customer ticket. The runtime will attach an immutable run ID, synthetic organization, affected service, timestamps and evidence links. Root cause and adapter details are excluded from learner responses. A shared [RCA and customer communication template](PORTFOLIO.md) applies to every exercise.

Training SLA targets (not commercial commitments): **S1** acknowledge within 5 minutes / restore within 30; **S2** 10 / 60; **S3** 30 / 120. Measure both acknowledgment and resolution from actual run timestamps; a fault lease may end a run before the SLA. Expiration marks it aborted, not completed. Progressive hints are optional, revealed one at a time and recorded. A repair must pass the specific automatic validation plus shared health, tenant-isolation and reset checks. Final competency assessment also needs evidence and RCA review.

| ID | Customer complaint | Business impact | Severity/SLA class | Available diagnostic evidence | Expected resolution |
|---|---|---|---|---|---|
| R01 | “The integration endpoint cannot be found.” | Orders cannot reach the synthetic fulfillment partner | S2 | DNS response and resolver config; worker error and request ID | Integration hostname resolves to the registered receiver and a delivery succeeds |
| R02 | “Connections fail immediately.” | Customer synchronization is stopped | S2 | TCP probe exit code; listener list; delivery log | Worker can establish TCP and receiver acknowledges a delivery |
| R03 | “The browser reports an unsafe integration certificate.” | Secure partner access is unavailable | S2 | TLS handshake output, certificate dates and chain | Trusted TLS handshake succeeds without disabling verification |
| R04 | “A secure integration fails for one hostname.” | Onboarding acceptance is blocked | S3 | TLS hostname verification result; endpoint configuration | Configured hostname matches certificate SAN and HTTPS request passes |
| R05 | “Customers see a gateway error.” | Portal operations are unavailable | S1 | NGINX error/access logs; API health; upstream TCP probe | Proxy serves a real tenant ticket request successfully |
| R06 | “The service says temporarily unavailable.” | Customer users cannot access the portal | S1 | Proxy response headers; maintenance config revision; health checks | Normal authenticated portal requests succeed |
| R07 | “Requests time out after a wait.” | Customer reports cannot be retrieved | S2 | NGINX timing/error logs; trace span timing; upstream response | Report request completes inside configured proxy timeout |
| R08 | “Delivery succeeds only intermittently.” | Partner updates are unreliable | S2 | Container-local packet counters; bounded probe samples; retries | Probe loss returns to baseline and all test events are acknowledged |
| R09 | “A healthy receiver is unreachable from the worker.” | Synchronization backlog is increasing | S2 | Network membership inspection; DNS and TCP probes from both services | Worker and receiver share intended lab connectivity |
| R10 | “One local partner path silently times out.” | One customer's integration is blocked | S2 | Fixture namespace route/filter counters; TCP timeout; unaffected control path | Allowed path works while unrelated control path remains unchanged |
| R11 | “Sign-in returns the user to an error page.” | New customer cannot complete onboarding | S2 | Keycloak event log; redirect URI; browser network trace with tokens removed | Authorization code + PKCE login completes for registered redirect |
| R12 | “Signed-in users cannot call the API.” | Customer work is blocked after authentication | S2 | Sanitized JWT claims; API auth reason code; issuer/JWKS health | Valid audience token accepted; wrong audience still rejected |
| R13 | “A team administrator cannot update configuration.” | Customer rollout is delayed | S3 | Membership/role audit history; 403 response; approved role matrix | Authorized admin can update; ordinary member remains denied |
| R14 | “The portal shows an old customer setting.” | Users act on stale configuration | S3 | Configuration revision; database value; cache hit/age | Read returns committed revision and the other tenant remains unchanged |
| R15 | “Updates are accepted but never arrive.” | Customer downstream processing stops | S2 | Outbox rows/age; worker heartbeat; receiver receipts | Queued events drain without duplicate side effects |
| R16 | “The partner rejects every notification.” | Customer's integration is unusable | S2 | Receiver signature failure reason; key version metadata; delivery attempts | Correct signatures accepted and tampered/replayed events rejected |
| R17 | “A retry creates duplicate downstream work.” | Customer risks duplicate fulfillment | S2 | Event IDs; attempt history; receiver side-effect ledger | Repeated delivery has one side effect and retained attempt history |
| R18 | “Some database-backed actions hang.” | Customer agents cannot update tickets | S2 | DB lock view; statement durations; correlated request trace | Ticket update completes and blocking transaction is absent |
| R19 | “The support dashboard has stopped receiving logs.” | Engineers lose diagnostic visibility | S3 | Collector exporter failures; application log sequence; Loki ingest health | A newly generated trace-linked log is queryable |
| R20 | “A customer integration fails only with one payload.” | Customer's launch is blocked by a reproducible defect | S3 | API validation error; redacted payload; schema and correlation ID | Valid contract payload accepted and invalid payload remains rejected |

## Investigation workflow

1. Acknowledge the ticket and establish scope/impact without guessing a cause.
2. Reproduce from a known vantage point and retain sanitized output.
3. Form a hypothesis, choose a discriminating check, and record the result.
4. Apply the smallest authorized repair through the lab's controls.
5. Run service validation and a customer workflow, then explain the resolution.
6. Submit RCA, evidence and escalation if appropriate. Reset to baseline and record recovery outcome.

No exercise is complete until actual validation evidence exists. The eventual learner UI must not expose instructor-only fixture flags, adapter names, private hints or solutions through API responses, bundles or error messages.
