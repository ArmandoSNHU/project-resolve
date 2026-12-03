# Private webhook runtime — 2026-12-02

## Implementation failures and fixes

Receiver tests failed1/153 because Starlette Headers has no multi_items method. The raw header list preserves duplicates and was used instead; duplicate-signature rejection then passed. Runtime control tests first failed on missing functionality, then one test audit query used an unescaped literal percent with bound parameters. Parameterizing the LIKE expression fixed the test. The operator initially returned the subscription's previous enabled flag after a successful change; a regression reproduced1failed/164passed, then returning the resulting state fixed it. Final backend `165 passed, 1 warning in 18.08s`.

The script preview initially always said enable_subscriptions=false and omitted tenant scope, including for enable. A failing regression caught it; previews now report the intended action and tenant/event. Scripts `Ran 172 tests in 2.084s` / `OK`. Frontend `Tests 34 passed (34)` after updating operator-managed delivery copy.

## Live setup and preservation

Ran scripts/webhooks.py start --dry-run, then --run. Protected worker/receiver configuration was created once with distinct database passwords and per-tenant signing keys; repeated setup preserved it. Backups restored into fresh disposable databases with matching counts. Migration010 preserved organizations3/tickets13/audits55/memberships7. No subscriptions or deliveries were seeded. Both services became healthy with empty host port bindings. All31 preexisting .env/identity/federation/provisioning/Kubernetes/certificate files retained their exact SHA256 hashes. New webhook configuration is private/ignored. Existing active database-role passwords are verified by authentication, never overwritten on a mismatch.

## Actual delivery and controlled failure

Enabled Northstar explicitly with an operator audit. Two existing outbox events delivered and produced two receipts. Exact duplicate returned200 and did not add a receipt; tampered signature401 and stale timestamp401. Only the project receiver was stopped. Created one synthetic ticket (201); its event reached pending attempt4/network_error and then dead attempt5/network_error. No unlimited retry or lost event.

Recovery dry-run attempts failed: the up/health dry-run output reported the stopped receiver exited(0) while simulating a start. The initial start dry-run also failed, without a retained diagnostic cause. No broad cleanup was attempted; the optional federation container was preserved despite Compose's orphan warning. After inspecting the scoped preview, actual up -d --no-deps --no-build --wait webhook-receiver restored health. The explicit tenant/event retry preview was followed by an audited reset of only that dead event. The same event ID delivered; totals became3delivered/3receipts/0dead. Disable/re-enable verified correct resulting status. Both services restarted and returned healthy; rows persisted. Post-restart duplicate acknowledged without another receipt.

This was build acceptance, not a completed learner incident. Northstar remains explicitly enabled; Cedar/Harbor are not subscribed. Receiver inbox insertion is the current side effect; no external system was contacted. HTTP is private but unencrypted internally; HMAC protects authenticity/integrity. Kubernetes still has schema6; Phase3 UI status/Postman/parity and later phases remain pending.
