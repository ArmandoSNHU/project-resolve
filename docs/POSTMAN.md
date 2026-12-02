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
