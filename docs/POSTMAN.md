# OIDC tooling (current deployment)

The commands below supersede bootstrap-only examples later in this historical guide. Run capability/dry-run checks before acquiring credentials:

```powershell
python scripts/postman_check.py --check-tools
python scripts/postman_check.py --oidc --dry-run
python scripts/smoke.py --oidc --restart --dry-run
```

For each real run, use the Playwright callback in `scripts/oidc_browser_handoff.js` against the local lab. With Playwright MCP, pass its absolute filename to browser_run_code_unsafe. It signs in the existing synthetic northstar-admin and cedar-member fixtures through the real PKCE browser flow and saves only short-lived access tokens to ignored/protected `secrets/identity/tool-tokens.json`. Prerequisites: trusted CA, active OIDC mode, fixture profiles completed, and no existing handoff file. It uses a temporary file input to read existing fixture passwords into the login form, never returns them, removes the input, clears capture references, and deletes the browser download copy after saving. Do not inspect raw browser logs or print the handoff. These credentials are local lab material, never production credentials.

Immediately run ONE consumer, then acquire a fresh handoff for the other:

```powershell
python scripts/postman_check.py --oidc --run
python scripts/smoke.py --oidc --restart --run
```

The consumer removes the handoff even when parsing fails. CLI preflight failures also clean it up; cleanup failure returns a failing exit code. If browser automation itself is interrupted, inspect only file existence and remove the transient handoff before retrying. The callback has fixed project paths and assumes fixture profile setup is complete; it returns a sanitized failure if a new required action blocks login. Do not paste credentials into argv or chat. Token payload checks are freshness/origin preflight only; the API performs signature and authorization checks.

Postman uses the project CA with TLS verification enabled, no redirects, uploads or reporting, and retains only aggregate counts. Smoke uses normal system TLS trust, refuses redirects, verifies both memberships before writes, restarts only the OIDC API overlay when requested, and verifies persisted state. Both retain synthetic tickets; Postman also retains a same-value configuration revision/audit event. Neither confers exercise completion credit. Bootstrap paths refuse while OIDC mode is selected. Smoke is now dry-run by default; `--run` is required in either mode.

Executed evidence: Postman14 requests/14 assertions/zero errors; OIDC smoke9 checks including restart persistence. Full scripts90 tests. See VERIFICATION.md for exact output.

---

# Local API verification with Postman

The runner requires the user-installed Postman CLI **1.96.0**. It does not install software, log in or initialize a cloud workspace. Use the reviewed repository collection; scripts in arbitrary collections are executable code.

```powershell
postman.cmd --version
python scripts/postman_check.py --dry-run
python scripts/postman_check.py --check-tools
python scripts/postman_check.py --run
python -m unittest discover -s scripts -p 'test_*.py'
```

Default invocation is a dry run. Capability checking validates the collection and CLI version without reading lab credentials. The real run requires the running local lab and project `.env` with NORTHSTAR_TOKEN, CEDAR_TOKEN and optional RESOLVE_HTTP_PORT. No token value belongs in shell arguments or the committed collection.

The 14 requests check liveness/readiness, identity, dependency health, ticket list/create/read/update, organization read/save/readback, anonymous denial (401), cross-tenant ticket denial (404), and stale configuration conflict (409). Each request contains one named test with multiple expectations. Success requires exactly 14 requests and 14 passing tests, no skipped tests, request/script errors or CLI failure. Missing/malformed reports fail closed. The runner deletes any previous summary before run preflight so an old PASS cannot represent a failed attempt.

**Side effects:** each successful run retains one synthetic Northstar ticket and one organization audit/version increment. Editable organization values are repeated from the preceding GET. Run without concurrent configuration edits; a version conflict should fail acceptance, not overwrite another operator's changes. These are build checks, not completed training exercises.

`artifacts/postman-summary.json` contains counts, exit code, CLI version, UTC time and collection SHA-256 only. Raw JSON includes request headers and bodies; it must never be published. A unique ignored directory holds the transient environment and raw report and is removed on normal success or exception. Forced termination may leave sensitive files: inspect only this project's `artifacts/postman-*` directories privately and remove only identified run leftovers. Do not publish raw CLI output or logs. Windows chmod is not a guarantee of owner-only ACLs; protect the project directory with the user's existing access controls.

The runner passes explicit no-report-events and no-upload flags, strips inherited API keys, proxies and Node options, and disables redirects. Targets are fixed loopback requests; token values are loaded privately into a temporary environment. These controls do not prove zero external network traffic by the installed CLI and are not a sandbox for malicious scripts. CLI user-profile logs/configuration are outside the runner's report cleanup. No login/logout or global configuration changes are performed.

If verification fails, check version, local readiness and `.env` key names without printing values. Inspect the count-only summary if present. Missing summary means preflight/process/report failure; never reuse older evidence. A concurrent configuration update or unavailable dependency must be investigated before rerunning. See [troubleshooting](troubleshooting/postman-cli.md), [verification](VERIFICATION.md) and [recorded evidence](evidence/2026-12-01-postman.txt).

Official references: [local collection runs](https://learning.postman.com/docs/postman-cli/postman-cli-collections/), [run options](https://learning.postman.com/docs/postman-cli/postman-cli-run-collection/), [authentication/configuration](https://learning.postman.com/docs/postman-cli/postman-cli-authenticate-and-configure/). Installed 1.96.0 help, telemetry flag implementation and actual JSON output were also inspected.


## Integration acceptance profile

Use `python scripts/postman_check.py --integrations --dry-run`, then `--integrations --check-tools`. With the existing protected short-lived OIDC browser handoff prepared, run `python scripts/postman_check.py --integrations --oidc --run`. Bootstrap is refused before credentials/CLI access. The separate api/integrations.postman_collection.json contains16local requests/assertions: metadata, key creation, idempotent create/retry/conflict, ticket read, scope/tenant denial, secret-free key listing, revoke/rejection, read-only scope and final metadata. It retains one synthetic ticket/event and two revoked key metadata rows. Both keys have300second TTL as a bound if a run is interrupted before revocation; inspect/revoke unused keys after a failed run.

Tokens and generated keys stay in transient local files/process variables; never export populated collection variables. Reporting/uploads remain disabled and raw CLI output/reports withheld/deleted. Summary identifies profile and exact collection hash; a new run invalidates the previous summary. Browser tools may create an extra download copy during handoff—remove that exact transient copy as well as the consumed protected file. The live integration run passed16requests/16assertions/0errors; see evidence/phase3-postman.json. This profile does not independently prove retry timing or Kubernetes parity; their evidence is separate.
