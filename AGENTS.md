# Project Resolve — agent instructions

Build a local enterprise SaaS troubleshooting and solutions engineering lab on Aurora (Windows, Docker, WSL2). This is an operational services portfolio, not a drone or primarily AI chatbot project. Use synthetic organizations and customer data only.

## Read order

1. Read `D:\AGENTS.md` for the drive map.
2. Read this file, then `STATE.md`, the single authoritative session state and Restart Point.
3. Read `PROJECT_SPEC.md` for the user requirements. Read the remaining design documents when created.
4. Check `git status`; preserve intentional handoff work.

## Scope and safety

Mando authorizes full-auto execution of Project Resolve implementation, testing, troubleshooting, documentation, screenshots and incremental feature-branch commits/pushes. Do not ask for repeated design/process confirmations or routine project-scoped actions. Apply this authorization to existing plans; platform-enforced tool approvals still apply. Preserve the explicit constraints below; this is not authorization for unrelated machines, paid services, public exposure or destructive data loss.

- Work only within `D:\FDE\Project-Resolve`. Do not modify other repositories or containers.
- Do not change host firewall, routing, or network settings. Bind published development services to localhost and check port conflicts before starting them.
- Cloud/paid API calls, model downloads, and model runtimes require explicit approval. No paid cloud provisioning.
- External sends, remote-host actions, and computer control require explicit authorization. Build capability checks and dry-run coverage before real side effects.
- Keep incident injection restricted to project-owned lab services. Include reliable reset/recovery. Never issue broad Docker cleanup commands.
- Never print or commit secrets. Report secret names only. Provide `.env.example` and `.gitignore` before implementation.
- Pin dependency and image versions after checking current official compatibility/support information. Never describe proposed versions as tested.
- Follow test-first development for features/fixes: failing test, minimal implementation, passing test, full suite. Restart changed services before live validation.
- Never fabricate operational measurements, exercise completion records, or test results.
- Mando authorizes incremental commits and pushes of each verified layer/milestone to https://github.com/ArmandoSNHU/project-resolve. Include tests, troubleshooting evidence and documentation; check staged content for secrets first. Push the working feature branch without force; this does not authorize automatic merges, Pages deployment or public backend exposure.

## Current safe commands

Push milestones sequentially: inspect the exact staged files and outgoing commits for sensitive information, commit only the intended milestone, push its explicit branch, and verify success before proceeding. Leave at least five seconds between pushes. Never batch parallel pushes or include credentials, private raw logs, unreviewed captures or runtime data. Secret scans supplement manual review; they are not a guarantee that all sensitive content is detected.

```powershell
Set-Location D:\FDE\Project-Resolve
git status --short --branch
Get-Content STATE.md
Get-Content PROJECT_SPEC.md
python scripts/lab.py preflight
python scripts/lab.py test
python -m unittest discover -s scripts -p test_safety.py
python scripts/smoke.py --restart
docker compose --project-name project-resolve --profile tools run --rm --no-deps linux-tools python test_linux.py
```

For setup/start/recovery commands see README.md. Use `--dry-run` before lifecycle side effects. All Compose commands must explicitly pass `--project-name project-resolve`; inherited environment must never select another project. Startup checks port availability; keep secrets out of command output. Tests run in a separate ephemeral PostgreSQL database.

## Architecture pointers

`PROJECT_SPEC.md` preserves requirements. `STATE.md` records observations, progress and pending choices. `docs/ARCHITECTURE.md` owns the architecture/topology proposal; `ROADMAP.md` defines phase gates. `docs/EXERCISES.md` is learner-facing; `docs/INSTRUCTOR.md` contains solutions and must never enter learner API responses or frontend bundles. `SKILLS_MATRIX.md` defines evidence requirements. Do not duplicate changing implementation status here.

## Completion standard

Document troubleshooting as the build proceeds, not only at phase completion. For each substantive failure, retain symptoms/impact, reproduction and environment, hypotheses, diagnostic commands and sanitized results, unsuccessful attempts, confirmed root cause (or explicitly unresolved), fix, regression test and verification evidence. Link relevant screenshots and commits when available. Keep investigation records under `docs/troubleshooting/`, promote reusable procedures into `docs/OPERATIONS.md`, and reference records from `STATE.md`. Never invent missing historical evidence or count build debugging as completed training exercises.

For each infrastructure layer or capability added, update `docs/OPERATIONS.md`, `docs/TEST_MATRIX.md` and `docs/SECURITY.md`: document its checks, expected results, actual tests, controls and gaps. Keep executed evidence in `docs/VERIFICATION.md`; never represent planned monitoring or tests as implemented.

Capture screenshots yourself using the computer-use skill as visible features and troubleshooting milestones are verified. Mando explicitly authorizes project-scoped computer use to navigate/view Project Resolve and take these screenshots; do not ask him to capture them manually or request the same permission again. This does not authorize unrelated apps, external sends, publication or host configuration changes. Follow `docs/PORTFOLIO.md` for storage, naming, metadata and redaction. Do not substitute mockups for running-system evidence or claim captures that were not taken.

Source, docs, and tests must agree. Update `STATE.md` with a dated session entry, exact verification output, and Restart Point. Keep changing status out of this file. For an API, add a docs-as-contract test covering the real endpoint surface. Commit messages must state what changed, why, and verification. Never force-push.
