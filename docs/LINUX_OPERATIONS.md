# Linux Operations layer

This layer demonstrates a real Debian Linux userspace running in Docker on WSL2, Bash automation, process/network inspection and Unix permissions. It does not demonstrate administering a separate Linux VM, systemd, SSH or a physical Linux host. The kernel belongs to Docker's Linux environment; package tooling belongs to this container.

## Build and capability check

Run in PowerShell from `D:\FDE\Project-Resolve`, with the core lab running:

```powershell
docker compose --project-name project-resolve config --quiet
docker compose --project-name project-resolve --profile tools build linux-tools
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools bash diagnose.sh --check-tools
```

The default command is a dry-run: it names the targets without contacting them. The capability check verifies required executables without contacting services. Neither proves connectivity. `run --rm --no-deps` creates and removes only a temporary tools container; it never starts/stops dependencies. No new host port is published, so there is no new port to reserve. Build requires package-registry access; runtime only joins the internal data network.

## Automated diagnostic report

```powershell
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools bash diagnose.sh run
```

Expected: a UTC timestamp, `vantage=linux-tools:data`, seven result rows and `checks=7 failures=0`. DNS and TCP are checked separately for `api:8000`, `postgres:5432`, and `redis:6379`; HTTP checks API readiness. Exit 0 means those checks passed; 1 means one or more failed; 2 means invalid arguments or missing tooling. DNS/TCP commands have a five-second outer timeout; HTTP has a twelve-second limit. Each check continues after another check fails.

Only fixed targets are supported. No credentials, response bodies or environment dumps are emitted. HTTP ignores proxy variables, does not follow redirects and only accepts status 200. DNS resolution uses the container's libc resolver (`getent`); `dig` is available for manual comparison.

The data-network vantage reaches the API directly. It **does not verify NGINX, the browser, host loopback or customer authorization**. Pair this report with [host ingress checks](OPERATIONS.md) and the functional smoke script. A successful TCP connection is not proof of an authenticated database operation. Missing dependencies should produce failures; do not silently start or repair services during diagnosis.

## Interactive Linux investigation

```powershell
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools bash
```

Inside the shell:

```bash
cat /etc/os-release
uname -sr
id
ps -eo pid,ppid,user,comm
ip -brief address
ip route
ss -lnt
getent ahostsv4 api
dig +time=2 +tries=1 api
nc -z -w 3 postgres 5432
curl --noproxy '*' --max-time 12 --fail http://api:8000/health/ready
df -h /tmp
stat -c '%a %U %G %n' /opt/resolve/diagnose.sh
cat /opt/resolve/installed-packages.tsv
exit
```

Interpret the namespace correctly: `ps` and `ss` show the diagnostic container, not API processes or sockets. No application log volumes are mounted. Use the scoped Compose logs in the operations guide for application logs. Avoid `env`, `set`, full Docker inspect or shell tracing around secrets. Review addresses and package metadata before publishing captures.

`openssl` is installed for later TLS work; the current core uses HTTP. Packet capture is deliberately absent: all capabilities are dropped, and no privileged capture path is implemented. Do not add NET_ADMIN/NET_RAW, mount the Docker socket or change host networking to make a diagnostic command work.

## Disposable permission failure and repair

```powershell
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools bash permissions.sh --dry-run
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools bash permissions.sh run
```

This automated demonstration creates a private directory under the container's bounded `/tmp`, writes synthetic configuration, changes its mode to 000 and confirms a real read denial as UID 10002. It restores mode 600, verifies content and permissions, then removes only its own file/directory on exit. It refuses root because root can invalidate the permission-denial lesson. `--rm` and the temporary filesystem also discard the workspace when the container exits.

This shows an actual filesystem failure and repair but reveals the cause by design. It is **not** a blind simulator exercise or credit for the operator completing R01–R20. Future learner exercises must hide instructor solutions and record real operator actions separately.

## Reproduce verification

```powershell
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools python test_linux.py
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools shellcheck diagnose.sh permissions.sh
```

The ten unittest methods use stubbed DNS/TCP/HTTP clients for deterministic failure cases; the permission test uses the real Linux filesystem and non-root identity. Executable test stubs live in the read-only image outside the normal PATH; temporary call logs live in `/tmp`. Each test verifies stub resolution before executing probes. Stubs are never selected by the live probe command. They are not physical dependency-outage tests. See [verification](VERIFICATION.md) for executed results and [test matrix](TEST_MATRIX.md) for scope.

## Evidence and progression

For an investigation record the command, UTC time, namespace/vantage, exit code, observed output, hypothesis, repair and verification. Use [the troubleshooting record](troubleshooting/linux-layer.md) as the first example. Screenshots supplement text evidence; they do not prove a person performed the work independently.

Next steps: blind permission/DNS/listen-address scenarios with reset validation; TLS endpoints; scoped packet capture design; then a separately approved Linux VM for SSH, users/groups, systemd and OS patching. None is claimed delivered by this initial layer.

## Dependency basis

The image reuses the repository's pinned Python 3.12.16 Bookworm digest. Debian describes Bookworm LTS support through June 2028 ([official support notice](https://www.debian.org/News/2026/20260712)); that is not a blanket security guarantee for all packages. Direct diagnostic tools are pinned in [packages.lock](../linux/packages.lock) to candidates queried from official Debian indexes on 2026-12-01. Transitive apt dependencies use the current signed repository, not a dated snapshot; exact full rebuild reproducibility is not claimed. The built image retains the complete installed package/version inventory. Refresh pins deliberately, rebuild and re-test; do not silently loosen pins if a package disappears.

Compose profile/run behavior follows [Docker's official profile guidance](https://docs.docker.com/compose/how-tos/profiles/).
