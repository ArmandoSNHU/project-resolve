# Kubernetes integrations work order

1. Add failing guard/resource/config tests. Implement explicit upgrade module and independently protected seed. Keep schema6 deployment gate and completed initializer unchanged.
2. Verify source schemas/resource allowlist, immutable Secrets, nonroot private workloads and repeated/partial-state refusal. Full scripts suite and review.
3. Snapshot protected files and original resource/data identities. Dry-run then backup/restore both cluster databases. Build/load owned images; apply new Secrets and migrate-v10; verify schema/counts; roll API/web and private worker/receiver; recover9443 forwarding.
4. Run real browser/API/signature/duplicate/retry/recovery acceptance and restart persistence. Verify Compose unchanged, update operational/security/test/investigation evidence and capture actual UI. Scan exact staged files, save/push sequentially and verify remote hash.
