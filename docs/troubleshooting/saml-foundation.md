# SAML fixture foundation — 2026-12-02

Environment: existing OIDC Compose stack, pinned Keycloak26.8.2, retained PostgreSQL18.7. A second private IdP needs independent credentials and persistence without replacing the existing stack.

Tests first failed on the absent federation module/operator. After implementation, review found that merely checking credential length allowed a newline in runtime.env. A synthetic64-character newline regression returned `Ran 6 tests` / `FAILED (failures=1)`; full lowercase-hex validation corrected it. No live credential was replaced.

The design uses existing identity-data networking rather than attaching another network to retained PostgreSQL. A separate database owner provides database isolation, not a separate network trust boundary. Initial start and repeat start returned canonical metadata and one signing certificate; repeat start verified retained backup/restore counts. Startup import skips existing realms; seed comparison refuses changed material instead of silently overwriting.

No substantive live startup failure is claimed. Restart and final verification evidence is recorded in docs/VERIFICATION.md. Browser integration remains pending; no assertion/login or learner exercise completion is inferred from metadata.

## Broker and gateway acceptance

Added explicit signed broker, passwordless prelinked cedar-federated account, and Cedar-only application membership. Gateway exposes only fixed protocol/login/resources and this broker's callback/login/descriptor; private IdP/master/management/account and unknown broker paths remain denied. Lazy Docker DNS lets ordinary OIDC run while the optional IdP is stopped.

Actual initial browser federation returned app root and /me200 with exactly Cedar customer_member. Correct endpoint/header check returned Cedar200/Northstar403. An earlier probe used a nonexistent plural organization URL and wrong header and returned404; it is discarded as isolation evidence.

Certificate drill retains good/bad public certificates in realm attributes before mutation, validates the full broker contract, and changes only signingCertificate. Reset refuses unexpected certificate/config drift; it never disables signature validation or regenerates keys. The first browser retry timed out waiting for the provider link because an existing session returned directly to the workspace. That attempt proves no assertion rejection. Restored baseline before retry; subsequent probes clear only localhost browser cookies to require a fresh IdP exchange. Logout propagation still requires separate validation.

Fresh-cookie mismatch attempt returned HTTP400 with an invalid-signature notice and no captured app token; reset restored /me200/Cedar membership. Reviewed success/failure captures are indexed under screenshots.

Logout then returned IdP400/Logout failed. Whitelisted log checks found logout-binding/service wording; Keycloak26.8.2 SamlProtocol.finishBrowserLogout source confirms missing logout return URL causes that failure. Seed omitted saml_single_logout_service_url_post. Fresh-seed regression failed before adding the exact broker endpoint. Existing realms need a narrow Admin API update, since import skips them. Do not delete/reimport the realm or edit Keycloak tables directly.

Repair uses documented offline bootstrap-admin service recovery with the IdP stopped, backed-up database and an ephemeral container. It adds a temporary local master service client, updates only the signed SAML client's fixed POST logout endpoint, deletes that newly created recovery client and checks fresh authentication is rejected. Existing passwords/keys are retained. It preserves original seed as a private before-logout file, then amends only that endpoint. No persistent master administrator is intended.

First recovery attempt used Compose run's unsupported --env-file flag; no recovery client was created, and finally restored IdP availability. Compose run --help showed --env-from-file. Regression failed before correction; interruption coverage verifies restart and unchanged seed/passwords on bootstrap failure. Recovery secrets never appear in argv/output.

Sources: https://www.keycloak.org/server/bootstrap-admin-recovery and https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/protocol/saml/SamlProtocol.java . Final recovery/logout results belong in VERIFICATION.
