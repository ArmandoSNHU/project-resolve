# Retained signing-key rotation drill

Authorized by existing identity design/full-auto instruction. Never modify existing key providers or TLS material. Add one named project fixture provider, preserving it on retries. Back up/restore the identity database before mutations. Default CLI dry-run has no side effects.

1. Test-first prepare an rsa-generated RS256 fixture at low priority; refuse conflicting/ambiguous providers. Save original active key/provider identity in supported realm attributes for recovery.
2. Test-first activate only the owned fixture by priority. Reset only that fixture to low priority; verify original active key restored. Keep both public keys available; never delete provider/private keys.
3. Verify real old/new token signatures and acceptance, then reset even on failed verification. Document interrupted-run explicit reset and scope limits. Real browser/API JWKS refresh acceptance follows operator capability checks.
4. Review, full script suite, sanitized live evidence, docs and sequential commit/push.

Source: [Keycloak realm keys](https://www.keycloak.org/docs/latest/server_admin/index.html#realm_keys). Higher-priority active providers sign new tokens; retain old keys for existing signatures. No production rotation policy or compromised-key response claimed.

Review focus: conflict adoption, private-key regeneration, ambiguous reset, failure after remote change, retention of old tokens, secret output. Existing runtime is not restarted for dynamic Admin API priority updates; ephemeral operator starts fresh each command.

Execution: initial missing-functions errors, then regeneration detection regression failed and fixed. Live prepare exposed stripped custom component fields. Supported-field regression failed then passed; recovery metadata moved to realm attributes, preserving unrelated attributes. Explicit prepare reconciles an exact low-priority fixture only when metadata is wholly absent and the current signer is a different provider. Activate/reset refuse absent/partial/conflicting metadata. This permits recovery after create-before-save interruption; cost: a manually created identical low-priority fixture can be explicitly adopted by prepare.

Initial independent review found no consequential issues; revised-metadata review unavailable due reviewer usage limit. Self-review plus missing/conflicting metadata and reconciliation tests completed; independent review of that final revision remains a limitation. No merges authorized. Final scripts 81 green; live both-key acceptance and reset passed. No keys removed or original providers edited.
