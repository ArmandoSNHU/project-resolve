# Screenshot evidence

## Organization configuration

Reviewed full-page captures of the rebuilt dashboard at `http://127.0.0.1:8088/#organization`: [desktop](2026-12-01_organization_desktop.png) (1440 x 1100) and [mobile](2026-12-01_organization_mobile.png) (390 x 844). Captured on 2026-12-02 UTC (2026-12-01 local), after an explicit browser reload. They show session-only demo configuration saved at version 2 and default severity S2; no live database operation or learner completion is implied by these images. Real HTTP acceptance is recorded separately in [verification](../VERIFICATION.md).

Capture times: desktop `2026-12-02T00:57:09Z`, mobile `2026-12-02T00:57:04Z`. SHA-256: desktop `0ab2e9e2d90781a7ab5641e35e81a8bc04192d8f826fce0ec08711c3bcd0edb4`; mobile `1f9d47460bb0976cbd1c9b4031b6bb91a1e2a5728f6669c2c597db123e960cbb`.

Final assets: `index-CkyZvONl.js`, `index-B-aKkv3Q.css`. Source: uncommitted organization milestone on feature/phase1-core, before its milestone commit. Used Playwright as the disclosed fallback because Windows computer-use node_repl was unavailable. Original captures remain under ignored artifacts/screenshots; only visually reviewed copies are included here. Both final viewport checks passed without horizontal overflow.

## Linux Operations report

[Linux verification capture](2026-12-01_linux-operations.png), captured 2026-12-01 at approximately 23:23:18Z with a 1440 x 1200 viewport and full-page capture. This is a real Playwright screenshot of the locally rendered [recorded command output](../evidence/2026-12-01-linux-report.txt), not a terminal screenshot or live dashboard. It shows actual agent-executed Linux probes and permission recovery; no learner exercise completion is claimed. Reviewed visually for secrets and legibility. Source was the uncommitted Linux milestone on feature/phase1-core; the report server at localhost:8099 was stopped after capture. Windows computer-use node_repl remained unavailable, so the browser fallback was disclosed.

SHA-256 report: `8852e7fc85abf204dfc0b4985e125f6f35ecd89dcd4cb3665e076dac4f7cbed3`. Screenshot: `2a9bbb8b96ba20e531e4856c516d9508da3ad8de9524ea5c10b29343ab0954f1`.

## Core dashboard captures

These are real captures of the running React dashboard, **in demo mode** with synthetic fixtures. They do not show measured service metrics, enterprise SSO or completed training exercises. Both were visually inspected for layout and exposed secrets before copying from ignored raw artifacts.

| Capture | UTC capture time | Browser viewport | What it demonstrates |
|---|---|---|---|
| [Desktop overview](2026-12-01_phase-1_dashboard_demo_desktop.png) | 2026-12-01 21:38:15Z | 1440 × 1100, full-page capture | Operations layout, topology, ticket queue, explicit demo labels and zero verified runs |
| [Mobile overview](2026-12-01_phase-1_dashboard_demo_mobile.png) | 2026-12-01 21:38:25Z | 390 × 844, full-page capture | Responsive navigation/cards/topology and horizontally scrollable ticket table |

Method: Playwright browser screenshot tool. The requested Windows computer-use skill was read, but its mandatory `node_repl` runtime was absent from the available tools. Browser capture was used as a disclosed fallback; Windows computer-use capture is not claimed. No unrelated apps, credential fields or host desktop were captured.

Build provenance: uncommitted `feature/phase1-core` working build at capture time, served by the project NGINX container at `http://127.0.0.1:8088/#overview` after rebuild/reload. CSS asset `index-BbJG1Zs8.css`; JS asset `index-BZ9NEFKe.js`. Source SHA-256:

```text
frontend/src/App.tsx    532EFA7E9949859F155BD8AB1BEC3C85543E36736C5B03EBF798E20BA51F6570
frontend/src/api.ts     F8B2C9CED19CD435D920C2190B523131C7A1CFE24312847AD683C1F4D7955F78
frontend/src/styles.css 500443B68D1C0CD24338A0E0C625E5997D6268560E6F694CB1E4D7ED340E6491
```

No exercise run ID applies. Raw originals are retained under ignored `artifacts/screenshots/`. The current implementation's automated and live evidence is in [VERIFICATION.md](../VERIFICATION.md).

## Postman acceptance capture

[Postman verification](2026-12-01_postman-verification.png), captured 2026-12-02 at approximately 01:28:50Z (December 1 local), 1440 x 1100 full-page image. Playwright screenshot of locally rendered [recorded command output](../evidence/2026-12-01-postman.txt) on localhost:8107; temporary server stopped afterward. Windows computer-use node_repl unavailable, browser fallback disclosed. Visually reviewed: count-only results, no tokens/customer data. Minor separator glyphs render as question marks; results are legible. Source: uncommitted Postman milestone on feature/phase1-core, collection hash recorded in evidence. Not live telemetry, a terminal screenshot or an exercise completion. SHA-256 image: `76a6c2be19005521f578161b97b6ddcb4d1f20aeccfde901d86e2c6944789c16`.

## TLS foundation report

[TLS verification capture](2026-12-02_tls-verification.png), captured 2026-12-02 at approximately 06:22:30Z, 1440 x 1100 full-page image. Playwright fallback after reading computer-use skill; node_repl unavailable. Visually reviewed for secrets and legibility. Shows locally rendered [recorded TLS results](../evidence/2026-12-02-tls.txt), not normal browser trust, a terminal capture, Keycloak login or learner completion. Source: uncommitted TLS milestone on feature/phase1-core; source hash is in the report. Temporary server on 127.0.0.1:8107 stopped after capture. SHA-256 image: `541336c3e4f6182ed0665b50d334a3b5c92bbff3d8f84fbf7e936315da603244`.

## Keycloak foundation report

[Keycloak verification capture](2026-12-02_keycloak-verification.png), captured approximately 2026-12-02T06:40:30Z, viewport 1440 x 1100, full page. Playwright fallback; node_repl unavailable. Visually reviewed for secrets and legibility. Shows locally rendered [recorded operator results](../evidence/2026-12-02-keycloak.txt), not browser login or completed OIDC integration. Uncommitted Keycloak foundation on feature/phase1-core. Source report captured after real provisioning/repeat/restart checks. Temporary report listener 8108 stopped; 8107 also verified closed after cleanup. SHA-256 image: `c9f9be0546cd26fd139d613a755672314fe94972df0017ffbc072b13a789ad27`.


## Identity integration deployment, demo view

[Rebuilt dashboard](2026-12-02_identity-bootstrap.png), captured 2026-12-02 approximately 07:25:50Z, full-page 1425 x 1353 image. Uncommitted identity integration build on feature/phase1-core, deployed/restarted web at http://127.0.0.1:8088. Demo mode is visible: synthetic preview data, no live metrics, authenticated session or OIDC login evidence. Playwright fallback because computer-use node_repl is unavailable; image visually reviewed for legibility and secrets. No new layout/viewport acceptance claimed. SHA-256: `a448d5323b566fa2c936e6343ee32fad2fc935a8d630e76f247508872183c0b7`.


[2026-12-02_oidc-northstar.png](2026-12-02_oidc-northstar.png): captured 2026-12-02 approximately 08:26-08:27Z, 973 x 1671, full-page Playwright fallback. Live trusted HTTPS deployment, uncommitted OIDC acceptance increment; Northstar administrator or Cedar member as named. Visually reviewed: synthetic rows only, no credentials. Shows tenant/role and four healthy services. Static topology labels still show the older HTTP ingress; they are not TLS evidence. Captured before the later POST-logout rebuild; no visual layout change in that rebuild. SHA-256 `f5c2c80d03279e1e88c3898eff2f53dedf72ecd7cfedb2b6494cf7c2eff84e44`.


[2026-12-02_oidc-cedar-member.png](2026-12-02_oidc-cedar-member.png): captured 2026-12-02 approximately 08:26-08:27Z, 973 x 1338, full-page Playwright fallback. Live trusted HTTPS deployment, uncommitted OIDC acceptance increment; Northstar administrator or Cedar member as named. Visually reviewed: synthetic rows only, no credentials. Shows tenant/role and four healthy services. Static topology labels still show the older HTTP ingress; they are not TLS evidence. Captured before the later POST-logout rebuild; no visual layout change in that rebuild. SHA-256 `28e8902dcbb61bd1bb3dda04a1cb8f675ad852499930885ebb90bc75c3e4a7b6`.

## Corrected TLS topology

[Live TLS topology](2026-12-02_tls-topology.png), captured 2026-12-02T16:45:39.328835+00:00, 973 x 1077 full page. Actual trusted HTTPS Northstar administrator workspace after web rebuild/recreation; uncommitted topology correction on af0be7e. Playwright fallback; computer-use node_repl unavailable. Visually reviewed: synthetic rows only, no credentials or unrelated apps. Corrects earlier captures showing HTTP8088. Diagram labels describe architecture; live four-service summary is separately measured. No exercise completion. SHA256 `de35b282fca26da45ff3f29df48f2ee66618891f79f636558f1d430618e3e2a3`.

## Onboarding wizard and measured failure

[onboarding-northstar](2026-12-02_onboarding-northstar.png): captured 2026-12-02T17:08:44.863188+00:00, 973 x 2298 full-page Playwright fallback, uncommitted wizard on65c14f8 after web rebuild/recreation. Actual trusted local OIDC administrator session; synthetic organization only. Visually reviewed for credentials and legibility. Success shows server-generated versioned handoff; failure shows actual Redis failure with no handoff. Top service cards retain their own earlier check timestamp and are not the acceptance result. No exercise credit. SHA256 `9bd4cf31518dc1a2f239497d10d3a3a2dcaf9862f666a907c195e7e2de51965a`.

[onboarding-cedar](2026-12-02_onboarding-cedar.png): captured 2026-12-02T17:08:23.745575+00:00, 973 x 2298 full-page Playwright fallback, uncommitted wizard on65c14f8 after web rebuild/recreation. Actual trusted local OIDC administrator session; synthetic organization only. Visually reviewed for credentials and legibility. Success shows server-generated versioned handoff; failure shows actual Redis failure with no handoff. Top service cards retain their own earlier check timestamp and are not the acceptance result. No exercise credit. SHA256 `6eb31f8452f868596395d95df7a2145b7c6f7cd1171bb2f199336a5785f5296b`.

[onboarding-failed-check](2026-12-02_onboarding-failed-check.png): captured 2026-12-02T17:08:12.456819+00:00, 973 x 1843 full-page Playwright fallback, uncommitted wizard on65c14f8 after web rebuild/recreation. Actual trusted local OIDC administrator session; synthetic organization only. Visually reviewed for credentials and legibility. Success shows server-generated versioned handoff; failure shows actual Redis failure with no handoff. Top service cards retain their own earlier check timestamp and are not the acceptance result. No exercise credit. SHA256 `87f7d074fb6da8ec90c9f6f906965ea5f08adf4fa584d105bb93c09f8c0d8e6e`.

## SAML federation and signature rejection

[2026-12-02_saml-cedar.png](2026-12-02_saml-cedar.png): captured 2026-12-02T17:35:18.769955+00:00, 958 x 1338. Actual trusted local browser via Playwright fallback (computer-use node_repl unavailable), uncommitted SAML integration on d3870da. Visually reviewed: synthetic Cedar workspace or actual signature-rejection page, no credentials/assertions/unrelated apps. App access remains OIDC after upstream SAML federation; screenshot alone does not establish protocol verification. No learner exercise credit. SHA256 `79964012b6ff84155c21f5161ceb689e1a50d02918d11849151c388eb4d49339`.

[2026-12-02_saml-certificate-rejected.png](2026-12-02_saml-certificate-rejected.png): captured 2026-12-02T17:38:42.754444+00:00, 973 x 980. Actual trusted local browser via Playwright fallback (computer-use node_repl unavailable), uncommitted SAML integration on d3870da. Visually reviewed: synthetic Cedar workspace or actual signature-rejection page, no credentials/assertions/unrelated apps. App access remains OIDC after upstream SAML federation; screenshot alone does not establish protocol verification. No learner exercise credit. SHA256 `d6b5ce969f342db9cad527b7dc80211d62d977131e7771c1da3676ec119e2692`.

[2026-12-02_saml-enterprise-login.png](2026-12-02_saml-enterprise-login.png): captured 2026-12-02T17:49:35.845603+00:00, 973 x 980, actual enterprise IdP login after verified logout/password-required flow. Cleared browser autofill before capture; empty fields visually reviewed, no credentials. Playwright fallback, uncommitted integration on d3870da. SHA256 `0ed0018e9f23f289de952d173eb8290df19b6997c8c0dd79c11eab211c222d21`.

## Operator-provisioned customer

[2026-12-02_harbor-onboarding.png](2026-12-02_harbor-onboarding.png): captured 2026-12-02T18:10:43.022783+00:00, 958 x 2331, actual trusted Harbor administrator onboarding/handoff after operator provisioning and membership recovery. Playwright fallback, uncommitted operator layer on a67d5cd. Visually reviewed: synthetic profile/ticket count and measured checks only, no secrets. Earlier scroll/focus and unfinished-layout captures were replaced. No learner exercise credit. SHA256 `d713e70abd5aa0ea3c6e7cd72958bf5aa1156be473574a6ab19b223328550ff2`.

## Kubernetes K0

[2026-12-02_kubernetes-k0.png](2026-12-02_kubernetes-k0.png): captured 2026-12-02T18:30:47.583771+00:00, 958 x 1068. Browser rendering of the actual aggregate restart verification record in [evidence](../evidence/kubernetes-k0.json), not an application/cluster dashboard mockup or learner result. Local file report, Playwright fallback; no listener opened. Visually reviewed: counts, fixed local endpoint and explicit K1/NetworkPolicy/patch limitations; no kubeconfig or credentials. Uncommitted K0 on07a1ec8. SHA256 `dc56b7a4ecdd76acb669e6ba0cea78950f68ed05670b7efd62a0d01b12f07b24`.


## Kubernetes application acceptance

[2026-12-02_kubernetes-onboarding.png](2026-12-02_kubernetes-onboarding.png): captured 2026-12-02T19:12:32.022095+00:00,958 x1919. Actual trusted9443 Kubernetes Northstar administrator onboarding, configuration2, seven measured checks passed and one retained synthetic ticket. Playwright fallback; visually reviewed synthetic-only content, no credentials. Uncommitted workload layer on7da70f5; screenshot alone does not establish cluster topology or recovery. No learner exercise credit. SHA256 `f4784f251b20f47d177238b4e2b75e38b841460733d742a66557524c3213daa5`.


[2026-12-02_kubernetes-restarted.png](2026-12-02_kubernetes-restarted.png): captured 2026-12-02T19:23:18.817536+00:00,958 x1077. Actual trusted9443 Northstar service map after all five workloads were restarted and the forward recovered. Shows9443 gateway, retained ticket and4/4 service checks. Separate API verification confirmed saved version2 onboarding handoff7/7, exercise_credit=false. Playwright fallback; visually reviewed, no secrets/unrelated apps. Uncommitted recovery layer on0bac5ca. SHA256 `e34e44a6deb6019d7cefe2f8c795c3196e1d9b88786e8179e6b5631c9f7bb009`.


## Phase3 durable ticket creation

[2026-12-02_phase3-idempotent-ticket.png](2026-12-02_phase3-idempotent-ticket.png): captured 2026-12-02T23:22:21.523025+00:00,958 x1453. Actual trusted Compose8443 ticket list after six concurrent creates, conflict/tenant denial and post-restart retries. One retained synthetic integration fixture is visible; event/idempotency counts are separately verified in [evidence](../evidence/phase3-idempotency.json). Playwright fallback (node_repl unavailable), visually reviewed synthetic-only data/no credentials. Uncommitted layer on b614346. No learner exercise credit. SHA256 `fb959a5d8bde3d4568afa92e0ae006cf02295bfad4a4cd1e9ad7acb10317a9be`.


## Phase3 API-key management

[2026-12-02_api-keys-desktop.png](2026-12-02_api-keys-desktop.png): captured2026-12-02T23:42:43.298Z, 1350x1601; actual trusted Compose8443 Northstar administrator Integrations screen after successful create/dismiss/revoke. Both fixture keys revoked; no credential field visible. Uncommitted UI on92e01c0. Playwright fallback (computer-use node_repl unavailable); visually reviewed synthetic-only metadata/no secrets. Mobile390px has no horizontal overflow. No webhook or learner-exercise claim. SHA256 `61753b96e0e8978d50eb9abb1dc09710e211dd6b2873915dbec26fb54c8d964d`.

[2026-12-02_api-keys-mobile.png](2026-12-02_api-keys-mobile.png): captured2026-12-02T23:42:43.298Z, 375x2401; actual trusted Compose8443 Northstar administrator Integrations screen after successful create/dismiss/revoke. Both fixture keys revoked; no credential field visible. Uncommitted UI on92e01c0. Playwright fallback (computer-use node_repl unavailable); visually reviewed synthetic-only metadata/no secrets. Mobile390px has no horizontal overflow. No webhook or learner-exercise claim. SHA256 `a637015a0818f0aa26e2763f64f11b618db49520c84a59b7185e537beca65d26`.

## Private signed delivery and recovery

[2026-12-02_webhook-verification.png](2026-12-02_webhook-verification.png): captured2026-12-03T00:15:53.687Z (December2 local),1085x1106. Browser rendering of actual aggregate [verification record](../evidence/phase3-webhooks.json), explicitly not an application monitoring dashboard or learner incident. Shows signed/rejected/duplicate checks, five-attempt dead letter, same-event recovery and persisted3deliveries/3receipts after restart. Playwright fallback; local file report, no listener opened. Visually reviewed:no credentials/unrelated apps. Uncommitted runtime on cfc511c. SHA256 `a1b0c4c06ee0b630ce36388fadf5b31a07559982ed94930095cdb8d040ccd3bb`.

## Tenant delivery status

[2026-12-02_delivery-dashboard.png](2026-12-02_delivery-dashboard.png): captured2026-12-03T00:21:57.953Z (December2 local),1350x2254. Actual trusted8443 Northstar Integrations page: enabled subscription,3acknowledged deliveries,0pending/inflight/dead. Administrator API200 and forgedCedar403 checked separately. No receiver continuous-health claim, no secrets. Playwright fallback, visually reviewed; mobile390px has no horizontal overflow. Uncommitted view on c315b93. SHA256 `0caff32f9e835cc164a5afc0ca715550fcd7892ea1ef7873ddded83892366ae3`.

[2026-12-02_delivery-mobile.png](2026-12-02_delivery-mobile.png): captured2026-12-03T00:21:57.953Z (December2 local),375x3314. Actual trusted8443 Northstar Integrations page: enabled subscription,3acknowledged deliveries,0pending/inflight/dead. Administrator API200 and forgedCedar403 checked separately. No receiver continuous-health claim, no secrets. Playwright fallback, visually reviewed; mobile390px has no horizontal overflow. Uncommitted view on c315b93. SHA256 `06abf32b067c262eafbd00c3fecd4f2b3927217ea565c9b34a46de63a147bfbc`.


[2026-12-02_kubernetes-integrations.png](2026-12-02_kubernetes-integrations.png): captured2026-12-03T00:53Z (December2 local),1350x1983. Actual trusted9443 Northstar administrator integration screen after schema10 rollout, subscription disabled and zero keys/deliveries. Playwright fallback; visually reviewed synthetic-only content, no secrets. Uncommitted rollout on e0066cf. No delivery/recovery or learner-exercise claim. SHA256 `39e3ab0b1cf7fed4379daec117308fe4ca02fdff48c5d706e9a2766e3a82f57a`.


[2026-12-02_kubernetes-delivery.png](2026-12-02_kubernetes-delivery.png): captured2026-12-03T01:04:07.828Z (December2 local),1350x2074. Actual trusted9443 Northstar Integrations screen: revoked acceptance key, enabled subscription,2acknowledged deliveries/0dead after outage recovery and webhook restarts. Playwright fallback; visually reviewed, no secrets. Uncommitted operator on51fdbbe; no learner incident credit. SHA256 `17141ab1808245e5ac0f453e6029c41e5bc8994a182dd3736c137398d9736851`.


[2026-12-05_diagnostics-recovery.png](2026-12-05_diagnostics-recovery.png): captured2026-12-05T12:35:10.632Z,973x739. Actual browser rendering of recorded four-run diagnostic recovery evidence; explicitly a report, not application monitoring. Both shell/target combinations pass;208testsOK and26protectedfiles unchanged. Playwright tool became available again; visually reviewed, no secrets or unrelated apps. Uncommitted recovery on41ace0b. SHA256 `c04ce91e6758b24757470897f0478a3269695a55ef889a69831b02ba80149e03`.


[2026-12-05_isolated-diagnostics.png](2026-12-05_isolated-diagnostics.png): captured2026-12-05T12:58:07.952Z,1200x1000. Browser-rendered report of17actual live acceptance records; explicitly not continuous monitoring. Expected faults/reset and internal/gateway checks;217testsOK,26protectedfiles unchanged. Playwright fallback; visually reviewed, no credentials/unrelated apps. Uncommitted build on43ed342. No learner exercise credit.


[2026-12-05_diagnostic-rbac.png](2026-12-05_diagnostic-rbac.png): captured2026-12-05T13:05:05.795Z,1200x850. Browser-rendered recorded live7-case authorization report; explicitly not continuous monitoring.224testsOK, repeated resource IDs preserved,26protectedfiles unchanged, bothgatewaysready. Playwright fallback; visually reviewed, no credentials/unrelated apps. Uncommitted build on ecfbeea. No token-authentication/fullK2/learnercredit claim.


[2026-12-06_namespace-policy.png](2026-12-06_namespace-policy.png): captured2026-12-06T07:00:17.274Z,1200x800. Browser-rendered recorded5-case namespace admission evidence, not continuous monitoring.234testsOK,9podUIDs preserved,26protectedfiles unchanged,bothgatewaysready. No persisted fixtures or learnercredit. Playwright fallback; visually reviewed, no secrets/unrelated apps. Uncommitted build on e46fedc.


[2026-12-06_request-telemetry.png](2026-12-06_request-telemetry.png): captured2026-12-06T07:17:07.752Z,1200x800. Recorded liveCompose metrics/log/outage/reset report; not continuousmonitoring.175backend/236script tests, sixcounterincrements/threepublicdenials,42JSONevents/6correlatedIDs,26protectedfiles unchanged. Playwrightfallback; visually reviewed, no secrets/unrelatedapps. Uncommittedbuild on56f3609. Kubernetes telemetry/centralstack pending; nolearnercredit.


[2026-12-06_grafana-live.png](2026-12-06_grafana-live.png): actual Grafana dashboard,1440x1000; capture file timestamp 2026-12-06T07:35:09.828266+00:00. Playwright fallback, visually reviewed, no credentials/unrelated apps. Four panels show real scrape outage/recovery and request/latency series; server-error panel has no data. Uncommitted monitoring build on74fa41e. SHA256 `211ab1bce509eefff88c2e2c431a6295899ef6e63563d29a53e474886d39a93a`. No learner credit.
