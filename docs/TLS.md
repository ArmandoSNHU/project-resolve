# Local TLS foundation

Optional HTTPS serves the existing application at https://localhost:8443. HTTP remains at http://127.0.0.1:8088 during this preparatory milestone; authentication is still bootstrap. This is not completed OIDC or browser-trusted sign-in.

## Existing installation

Preserve `certs/resolve` and `.env`. Never regenerate to repair an access or service failure. The CA and leaf already exist locally; private material is ignored and must not be committed or displayed.

```powershell
python scripts/tls.py --check-tools
python scripts/tls.py verify --run
python -m unittest discover -s scripts -p 'test_*.py'
```

Verification checks certificate/key correspondence, localhost DNS and 127.0.0.1 SANs, server purpose, at least one day remaining, a real TLS handshake and two health endpoints. Real negative handshakes reject an unrelated hostname and an empty trust store. Expected: `valid` and `https_live` true, two health checks and both rejection flags true. Current observed protocol is TLSv1.3.

## Lifecycle and recovery

All actions default to dry-run. With core services already running and the web image built, enable requires valid existing material and free port 8443:

```powershell
python scripts/tls.py enable --dry-run
python scripts/tls.py enable --run
python scripts/tls.py verify --run
```

Enable refuses an occupied port, including an already enabled gateway; use verify on a healthy running gateway. Disable recreates only web from the base Compose configuration and preserves certificates and data:

```powershell
python scripts/tls.py disable --dry-run
python scripts/tls.py disable --run
python scripts/tls.py enable --dry-run
python scripts/tls.py enable --run
python scripts/tls.py verify --run
```

The base `lab.py start/recover` and base-only Compose web recreation may remove the optional TLS overlay. Re-enable using this wrapper afterward. Disable/re-enable briefly interrupts web access; no migration, reseeding or volume deletion occurs. The wrapper fixes the local Docker endpoint, strips DOCKER_* overrides and explicitly selects project-resolve and its configuration files. It captures raw subprocess output privately and reports sanitized failure messages.

For fresh installations only, `generate --dry-run` then `generate --run` creates an exclusive directory. Existing or partial directories are refused. Windows generation requires Python >=3.12.4 and runs as the local Docker operator so protected directory ACLs permit Docker access. Git OpenSSL 3.5.5 is selected explicitly; a different version fails closed. RSA3072/SHA256 CA and leaf validity are 365/90 days; no automatic renewal or rotation is implemented. Do not weaken ACLs to repair access; see the [ACL investigation](troubleshooting/tls-foundation.md).

## Boundary and evidence

Only the leaf certificate/key and NGINX configuration mount read-only. The CA private key stays outside the container. TLS1.2/1.3 are enabled; session tickets are disabled. Loopback ports, safe access logging and frontend response policies are retained. Three private-path nondisclosure probes passed; SPA fallback responses do not imply files are served.

Host/browser trust is not installed and normal browser trust remains unverified. CA-file verification does not change system trust. Installing trust requires separate explicit approval; do not use an insecure browser bypass as TLS evidence. Internal API traffic remains HTTP within the local Compose network.

[Recorded verification](evidence/2026-12-02-tls.txt), [test/security evidence](VERIFICATION.md), [reviewed screenshot](screenshots/2026-12-02_tls-verification.png) and [troubleshooting](troubleshooting/tls-foundation.md) distinguish actual checks from pending identity work. No learner exercise is credited.
