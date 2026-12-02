# Onboarding acceptance integrity

New endpoints initially returned404 in five regressions. Implemented forced-RLS state, explicit administrator dependency, versioned profile confirmation and real dependency checks; initial63 backend tests passed.

A direct database test then attempted accepted=true with NULL accepted_version. Expected CheckViolation was not raised. Root cause: PostgreSQL CHECK treats a NULL result as satisfied; equality to confirmed_version alone was insufficient. Added accepted_version IS NOT NULL to the acceptance invariant. This migration had not yet been applied to retained lab data. Restarted only the ephemeral postgres-test service to rerun corrected migration from empty tmpfs. Regression and full suite passed; final67 tests (one existing warning). Separate injected audit failure proved profile confirmation rolls back; test trigger removed in finally and restricted to resolve_test.

Backed up/restored retained resolve DB, applied004, rebuilt/restarted API, refreshed web upstream DNS. Live Northstar admin confirmation/acceptance/handoff passed with seven actual checks. Original configuration values retained; version/audit and onboarding state intentionally changed. No learner credit. Existing account/secret/cert material untouched.
