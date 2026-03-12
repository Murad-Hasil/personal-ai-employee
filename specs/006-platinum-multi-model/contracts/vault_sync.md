# Contract: Vault Sync Service

**Module**: `phase-4-platinum/sync/vault_sync.sh`
**Date**: 2026-03-11

---

## Responsibilities

1. Add all changes in `VAULT_PATH` to Git staging.
2. Commit with an automated timestamp message.
3. Pull remote with rebase (resolves diverged histories).
4. Push to `VAULT_SYNC_REMOTE`.

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `VAULT_PATH` | yes | — | Absolute path to `AI_Employee_Vault` |
| `VAULT_SYNC_REMOTE` | yes | — | Git remote URL (SSH preferred) |
| `VAULT_SYNC_BRANCH` | no | `main` | Branch to sync |

## Execution Trigger

- PM2 cron job: every 60 seconds (`*/1 * * * *`)

## Secret Exclusion Rules

The following MUST be present in `AI_Employee_Vault/.gitignore` before the first push:

```gitignore
.env
*.env.*
sessions/
cookies/
*.secret
*.pem
*.key
In_Progress/
```

Note: `In_Progress/` is excluded from sync — it represents transient local process state.

## Conflict Resolution

- On `git pull --rebase` conflict: script writes conflict notice to `AI_Employee_Vault/Logs/sync-conflicts.md` and continues (does not abort the sync).
- Human resolves conflicts by editing the conflicting file and running `git add` + `git rebase --continue`.

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Sync successful |
| 1 | Git error (logged to `Logs/sync-error.md`) |
| 2 | `VAULT_PATH` or `VAULT_SYNC_REMOTE` not set |
