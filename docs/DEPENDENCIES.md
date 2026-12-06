# Dependency selection and pinning gate

Phase 1 exact pins are recorded in `backend/requirements.in`, hash-locked `backend/requirements.lock` and `backend/requirements-dev.lock`, `frontend/package.json`/`package-lock.json`, and `images.lock.json`. Dockerfiles and Compose use patch tags plus immutable digests. Later-phase components remain unselected; do not infer their compatibility from the core build.

Registry selection on 2026-12-01: FastAPI 0.165.0, Uvicorn 0.55.0, psycopg 3.3.9, redis-py 8.2.0, pytest 9.2.0, httpx 0.29.0; React/React DOM 19.3.1, TypeScript 7.0.2, Vite 8.4.0, Vitest 5.1.2. Container runtimes: Python 3.12.16, Node 24.23.0, PostgreSQL 18.7, Redis 8.8.4 and NGINX 1.30.8. Sources: package-owned PyPI/npm records and official Docker Hub image tag/digest metadata. Complete transitive versions/hashes are in the lockfiles.

Build/test compatibility is recorded in [VERIFICATION.md](VERIFICATION.md). Host Node 24.14.1 is below jsdom 31.0.1's supported minimum; use the pinned test container as authoritative. Python locks were generated under Python 3.12. Starlette currently warns that the supported httpx test transport is deprecated in favor of httpx2; tests pass, and a future dependency update should migrate that transport. No claim of a complete security/license audit is made; that remains a release gate.

| Component group | Selection requirement | Required committed artifact |
|---|---|---|
| Python / FastAPI / validation / ORM / PostgreSQL driver / worker / OTel SDK | Supported Python minor with compatible wheels and instrumentation; use one toolchain across CI/container tests | Exact runtime image tag + digest; locked direct/transitive versions and hashes |
| Node / React / TypeScript / build/test tools | Supported Node LTS and compatible React/toolchain peer dependencies | Exact build image tag + digest; package manifest + npm lockfile; deterministic `npm ci` |
| PostgreSQL / Redis / NGINX / Keycloak | Supported release lines; verify Keycloak database support and proxy settings | Exact patch tags and immutable image digests in Compose |
| Prometheus / Grafana / Loki / OTel collector / Tempo | Verify exporter/protocol/storage configuration compatibility | Exact tags/digests and checked-in configuration |
| Fault/receiver/diagnostic tools | Local-only targets; bounded privileges; reproducible networking behavior | Locked dependencies and image digests |
| GitHub Actions | Least-privilege permissions, no secrets on untrusted pull requests | Actions pinned to full commit SHA, with release label comments |

For each selected component, record version, source release/support URL, check date, license, image platform/digest and compatibility test result. Never use `latest`, a floating major-only image tag, or an unlocked install in CI. A lockfile is not proof of compatibility: build and test the complete set.

Official starting points: [Node releases](https://nodejs.org/en/about/previous-releases), [Python versions](https://devguide.python.org/versions/), [PostgreSQL support](https://www.postgresql.org/support/versioning/), [Keycloak containers](https://www.keycloak.org/server/containers), [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/), [OpenTelemetry collector](https://opentelemetry.io/docs/collector/).

Upgrade through a branch with lockfile/digest diffs, migration backup/restore validation, security scan results and full test output. Retain a known-good configuration for rollback; database migrations require an explicit restore/forward-repair plan.


Linux tools reuse the pinned Python/Bookworm base from images.lock.json; direct apt package versions are in [linux/packages.lock](../linux/packages.lock). The built image includes the full installed package inventory. Transitive apt resolution is not snapshot-locked; see [Linux dependency basis](LINUX_OPERATIONS.md) for official support sources and rebuild limitations.

## TLS tooling

TLS reuses the pinned NGINX image; no new image or package was selected. Existing Git OpenSSL 3.5.5 is enforced by `scripts/tls.py --check-tools` and was executed successfully on 2026-12-02. Windows certificate creation requires Python >=3.12.4 for protected mkdir ACL behavior. Conda OpenSSL 3.5.6 on PATH is deliberately not selected. This records tested local tooling, not an independent OpenSSL vulnerability audit or a claim of cross-platform validation.

## Keycloak foundation pin - checked 2026-12-02

Official [downloads](https://www.keycloak.org/downloads) listed Keycloak 26.8.2; [database support](https://www.keycloak.org/server/db) lists PostgreSQL 18.x. Reviewed [container setup](https://www.keycloak.org/server/containers) and [proxy guidance](https://www.keycloak.org/server/reverseproxy). Selected Apache-2.0 Keycloak image from quay.io/keycloak/keycloak, tag 26.8.2 plus index digest sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3; registry linux/amd64 manifest sha256:75b5c435a83b530caba5923922f93d47b2e3f8b4ad9e79200581122996653e55. Exact index pin is in images.lock.json and compose.identity.yaml. Pulled and ran locally with PostgreSQL 18.7; provisioning/discovery/restart checks passed. Operator reuses the built project API image and its existing locked psycopg. No new Python/npm dependency or model downloaded. No full vulnerability audit is claimed.


## Identity application pins (2026-12-02)

Added PyJWT 2.15.1, cryptography 51.0.0, cffi 2.1.1 and pycparser 3.12. Exact versions and distribution SHA-256 hashes were checked against official PyPI release metadata and appended to both Python locks while preserving existing pins. Built and tested in the pinned Python 3.12 image. Sources: [PyJWT](https://pypi.org/pypi/PyJWT/2.15.1/json), [cryptography](https://pypi.org/pypi/cryptography/51.0.0/json), [cffi](https://pypi.org/pypi/cffi/2.1.1/json), [pycparser](https://pypi.org/pypi/pycparser/3.12/json). Locks describe this append workflow; this was not a full re-resolution of old dependencies.

Browser adapter keycloak-js 26.2.5 is exact-pinned with npm integrity in package-lock.json; checked official npm metadata and [Keycloak JavaScript adapter guidance](https://www.keycloak.org/securing-apps/javascript-adapter). Production build and 18 frontend tests passed in the pinned Node container. Host npm reported an existing Node/jsdom engine mismatch, so host runtime is not the validation environment. No full dependency vulnerability audit is claimed.

## Kubernetes K0 pins

infra/kubernetes/versions.json owns exact Windows amd64 binary hashes/URLs and node digest. Verified local tools: kind0.33.0, kubectl1.37.3. Node selection: official kind0.33.0 release-tested Kubernetes1.37.0 image; not yet runtime-tested by the tooling slice, and behind current1.37.3 patch (matching kind node tag unavailable). Both client/server minor1.37 avoid skew; bundled host kubectl1.34.1 is not used. Sources checked2026-12-02: https://github.com/kubernetes-sigs/kind/releases/tag/v0.33.0 , https://kubernetes.io/releases/ , https://kind.sigs.k8s.io/docs/user/quick-start/ . Official release checksum assets were fetched before download.


## Request telemetry client (2026-12-06)

prometheus-client0.26.0 selected from official [PyPI version metadata](https://pypi.org/pypi/prometheus-client/0.26.0/json), Python>=3.9, Apache-2.0, no mandatory transitive dependencies. Exact wheel/sdist SHA256s added to both existing locks without changing prior pins. Built on pinned Python3.12.16; full backend175tests pass, including exposition parser/actualcounter acceptance inside runningAPI. Official [instrumentation guidance](https://prometheus.io/docs/practices/instrumentation/) informs bounded route labels; [textformat](https://prometheus.io/docs/instrumenting/exposition_formats/) matches endpoint content type. Monitoring server/collector images are not yet installed by this layer.


## Explicit OTel SDK (2026-12-06)

Official PyPI metadata selected [opentelemetry-sdk1.46.1](https://pypi.org/project/opentelemetry-sdk/1.46.1/) and [OTLP HTTP exporter1.46.1](https://pypi.org/project/opentelemetry-exporter-otlp-proto-http/1.46.1/), Python>=3.10. Regenerated both hash locks with project-local pip-compile on Python3.12.10; container hash install and184tests passed on pinned Python3.12.16. Existing direct versions retained; OTel API aligned from1.45.3 to1.46.1 and matching exporter/protobuf/requests dependencies added. FastAPI currently imports the deprecated OTel _logs alias, producing a warning; explicit project code uses the new logs namespace. Starlette TestClient also retains its prior httpx deprecation warning. No vulnerability audit claim.
