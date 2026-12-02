# Customer organization configuration

The two synthetic organizations are pre-provisioned: Northstar Parts and Cedar Services. This workflow demonstrates configuration and handoff, not public signup, individual user administration or enterprise onboarding. Keycloak remains Phase 2.

## Configure and verify

1. Open the local dashboard at `http://127.0.0.1:8088`. Select **Organization** to explore session-only demo settings. Reload resets the demo; it never writes the lab.
2. To configure the real lab, connect using the appropriate local bootstrap token. Keep its value private. The token determines the tenant; a header, form field or URL cannot change membership.
3. Open **Organization**. Edit the synthetic display name, reporting timezone or default ticket severity. Save. A successful response updates the displayed version and produces a persisted audit event.
4. Refresh signals to reread the server. Create a ticket to verify the default severity. The form preselects the loaded organization default; explicit severity overrides it. The API uses the default when severity is omitted or null.
5. Disconnect before switching credentials. Confirm the other organization retains its own configuration. Record sanitized results in the implementation handoff.

The reporting timezone is stored for future reports; current dashboard timestamps use the browser timezone. Supported values are UTC, America/Chicago and Europe/London. No notification, DNS, routing or external integration configuration is sent anywhere.

## API contract

`GET /api/v1/organization` returns the current tenant profile. `PUT /api/v1/organization` requires all four fields below; use the version obtained from GET:

```json
{
  "display_name": "Northstar Parts",
  "timezone": "America/Chicago",
  "default_severity": "S2",
  "version": 1
}
```

Version 1 is illustrative, not a value to reuse blindly. Names must be nonblank and at most 120 characters; timezone/severity use explicit enums; version must be an integer from 1 through 2147483646. Tenant IDs and unknown fields are rejected with 422. Every successful PUT increments the version, even if editable values are unchanged. At the integer version ceiling, migration/operator intervention would be needed; this is not an unlimited revision counter.

401 means authentication failed. 409 means the submitted version no longer matches (or the expected profile is missing); copy the draft, refresh, compare and save deliberately. Do not automatically retry an old write with a new version. A network failure after sending a save may leave its outcome unknown; GET the current profile before retrying. 503 means database failure; mutation and audit roll back together when the transaction fails. The profile's display name is also returned by `/api/v1/me`.

The [Postman collection](../api/project-resolve.postman_collection.json) includes GET/PUT requests. Run GET first to populate `organization_version`, adapt the synthetic sample, and reread after each save. Never export populated credentials. Collection JSON is checked, but execution in Postman itself is not claimed.

## Database and migration checks

```powershell
docker compose --project-name project-resolve logs --tail 40 migrate
docker compose --project-name project-resolve exec -T postgres psql -U resolve_admin -d resolve -c "SELECT version FROM schema_migrations ORDER BY version; SELECT relname,relrowsecurity,relforcerowsecurity FROM pg_class WHERE relname='organizations';"
```

Expected ledger: 1 and 2; organization RLS flags both true. This administrative metadata check is not an enforcement test. Integration tests use the restricted runtime role to verify hidden cross-tenant rows and denied identity changes.

The migration runner holds a transaction advisory lock and applies only unapplied numbered files. Migration 002 seeds profiles once; reruns preserve edited configuration and prior tickets. Never edit an applied migration to change a running database; add a new numbered migration. Migration checksum enforcement and rollback migrations are not implemented. Do not delete volumes to resolve a schema issue.

## Security and evidence

All bootstrap token holders can configure their own tenant; individual administrator roles are not implemented. RLS trusts the application's tenant context and does not protect against compromised runtime credentials choosing another context. The runtime role cannot insert/delete organizations or update their identity columns. Audit records contain action, organization UUID and tenant, not old/new settings or individual user attribution.

Tests and execution evidence: [test matrix](TEST_MATRIX.md), [verification](VERIFICATION.md), [build troubleshooting](troubleshooting/organization-configuration.md). Completing this configuration flow is not an assessed incident completion.
