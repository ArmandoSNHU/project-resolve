# TLS foundation investigation - 2026-12-02 save point

This records actual build debugging, not completed learner exercises. Work is uncommitted at the save point.

## Baseline and implementation

Backend baseline: `28 passed, 1 warning in 2.16s`; frontend: `Tests 12 passed (12)`. Warning is existing Starlette/httpx deprecation. Test DB was project-scoped and stopped after verification. Added optional compose.tls.yaml, infra/nginx-tls.conf and scripts/tls.py with default dry-run, generate, enable, disable and verify actions. HTTP 8088 remains; HTTPS binds 127.0.0.1:8443. Authentication is still bootstrap. No Keycloak installed.

Initial test scaffold had a string-escaping SyntaxError, corrected before meaningful red run. Proper red: ModuleNotFoundError for tls, then ten passing certificate/config/lifecycle tests. Generated RSA3072 CA and leaf with SHA256, localhost and 127.0.0.1 SANs, 365/90 day lifetimes. Existing/partial output refuses replacement. CA private key never mounts into NGINX.

## Windows ACL boundary

First enable failed before any Compose mutation. Normal Docker operator could not read ca.crt created by the sandbox identity. Diagnostic checks isolated it to certificate access; port was free and Compose config valid. Python's Windows mkdir(0700) creates a protected ACL for the creator. Temporarily enabling inheritance made files readable, but exposed inherited broad permissions; that was not retained as the final control.

An initial new-ACL Set-Acl attempt failed with unauthorized operation; the shell continued and printed a success-looking line. That line is NOT evidence of ACL success. Corrected by modifying the existing ACL as its owner, enabling terminating errors, removing inherited/rule entries, granting only creator, the observed Docker operator SID, SYSTEM and Administrators, then re-reading and asserting four explicit entries with inheritance disabled. Final verification succeeded. Do not copy personal SIDs into the repository. Future actual generation must run as the local Docker operator, not a sandbox identity. No host trust or unrelated ACL changed. Treat project parents as trusted local storage; this is not a defense against a hostile host administrator.

## OpenSSL path difference

The sandbox resolved Git OpenSSL 3.5.5; the normal PowerShell profile resolved Conda OpenSSL 3.5.6, causing the exact version gate to fail after the permissions issue was repaired. Wrapper now selects the Git installation explicitly on Windows and validates 3.5.5. No global PATH/software changes. Other platforms require the matching version on PATH; not tested there.

## Independent review corrections

Reviewer found remote Docker endpoint inheritance, cleanup of a replaced certificate directory, and missing Windows Python ACL-version gate. Added three regressions: `Ran 13 tests in 1.326s` / `FAILED (failures=3)`. Implemented fixed local Docker pipe/socket plus removal of DOCKER_* overrides; cleanup checks resolved path and original device/inode identity before unlinking; Windows generation rejects Python older than 3.12.4 before OpenSSL or key writes. Final full script suite: `Ran 26 tests in 1.297s` / `OK`. Residual: trusted parent directories are required; path checks are not an atomic security sandbox against concurrent malicious filesystem changes.

## Actual live verification

TLS1.3 handshake with explicit CA file; /health/live and /health/ready both 200 with expected states; wrong hostname rejected; an empty trust store rejects the CA. Three guessed private-file URLs returned no private-key material. Rendered Compose inspection confirmed loopback-only ports and three read-only mounts (NGINX config, leaf certificate, leaf key). Real disable/re-enable passed twice, including after local Docker endpoint hardening. Linux regression: `Ran 10 tests in 0.669s` / `OK`.

Recorded result: [TLS evidence](../evidence/2026-12-02-tls.txt). No screenshot was captured before the user's save-point request; the temporary browser report server on 8107 was stopped. Its HTML remains ignored under artifacts/tls-view. No browser trust installation, certificate bypass, enterprise identity verification or exercise completion claimed.

## Resume

Finish operations/security/test matrix/dependency documentation and reviewed screenshot, rerun the script suite if changed, scan exact staged files including certificate exclusions, then commit/push the milestone. Keep existing certs/resolve files and data. Do not rerun generation or rotate the CA. Continue Keycloak/memberships next; host/browser CA trust installation still needs specific approval.
