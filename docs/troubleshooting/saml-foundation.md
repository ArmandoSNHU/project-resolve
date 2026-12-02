# SAML fixture foundation — 2026-12-02

Environment: existing OIDC Compose stack, pinned Keycloak26.8.2, retained PostgreSQL18.7. A second private IdP needs independent credentials and persistence without replacing the existing stack.

Tests first failed on the absent federation module/operator. After implementation, review found that merely checking credential length allowed a newline in runtime.env. A synthetic64-character newline regression returned `Ran 6 tests` / `FAILED (failures=1)`; full lowercase-hex validation corrected it. No live credential was replaced.

The design uses existing identity-data networking rather than attaching another network to retained PostgreSQL. A separate database owner provides database isolation, not a separate network trust boundary. Initial start and repeat start returned canonical metadata and one signing certificate; repeat start verified retained backup/restore counts. Startup import skips existing realms; seed comparison refuses changed material instead of silently overwriting.

No substantive live startup failure is claimed. Restart and final verification evidence is recorded in docs/VERIFICATION.md. Browser integration remains pending; no assertion/login or learner exercise completion is inferred from metadata.
