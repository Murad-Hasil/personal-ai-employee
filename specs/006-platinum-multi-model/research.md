# Research: Phase 4 Platinum — Multi-Model + Cloud Deployment

**Branch**: `006-platinum-multi-model` | **Date**: 2026-03-11 | **Stage**: Phase 0

---

## Decision 1: LLM Abstraction Strategy

**Decision**: Implement a thin `Brain` class with a provider-dispatch pattern (Strategy pattern without heavy frameworks).

**Rationale**:
- Phase 3 Gold calls the Anthropic SDK directly in skills/orchestrator — no `brain.py` exists yet. We create a new one in `phase-4-platinum/orchestrator/brain.py`.
- Strategy pattern (one class per provider, shared base) stays under 200 lines per file, meets the constitution.
- Avoids heavy abstraction libs (LangChain, LiteLLM) to keep dependencies minimal and auditable.

**Alternatives considered**:
- **LiteLLM**: Unified API but adds ~200 transitive deps, obscures provider errors.
- **Direct SDK calls at call-site**: No abstraction — impossible to swap provider without touching every skill.
- **LangChain**: Overkill; designed for chains/agents, not single prompt dispatch.

**Chosen structure**:
```
phase-4-platinum/orchestrator/brain.py        # public Brain class + factory (<200 lines)
phase-4-platinum/orchestrator/providers/
  anthropic_provider.py                        # AnthropicProvider (<200 lines)
  groq_provider.py                             # GroqProvider (<200 lines)
  openrouter_provider.py                       # OpenRouterProvider (<200 lines)
  base_provider.py                             # Abstract base (<50 lines)
```

---

## Decision 2: Groq SDK vs Raw HTTP

**Decision**: Use the official `groq` Python SDK (mirrors OpenAI SDK interface).

**Rationale**:
- `groq` SDK uses identical call signature to `openai`: `client.chat.completions.create(...)`.
- Minimal learning curve; Groq is OpenAI-compatible.
- `openrouter` is also OpenAI-compatible — single `openai` SDK can service both via `base_url` override.

**Alternatives considered**:
- **Raw HTTP (httpx)**: More control but requires manual auth, retry, streaming — not worth it.
- **openai SDK for all three**: Works for Groq + OpenRouter, but Anthropic has a different message format — still needs a separate adapter.

---

## Decision 3: Vault Sync Transport

**Decision**: Git (private GitHub repo) with a push/pull sync script run by cron on both machines.

**Rationale**:
- Git is already the VCS for the project — vault Markdown files are plain text, Git-native.
- Private repo on GitHub/GitLab = free, encrypted in transit (HTTPS/SSH).
- `.gitignore` natively enforces secret exclusion before first push.
- Conflict resolution: last-writer-wins via `git pull --rebase` (conflicts logged, not fatal).

**Alternatives considered**:
- **Syncthing**: Excellent P2P sync but requires a running daemon and doesn't provide history/audit trail.
- **rsync over SSH**: Works but no history, no conflict detection, harder to exclude secrets declaratively.
- **Dropbox/iCloud**: Cloud-first, secrets risk, subscription cost.

**Sync script design**:
```bash
# vault_sync.sh (runs every 60s via cron or PM2 cron job)
git -C $VAULT_PATH add -A
git -C $VAULT_PATH commit -m "sync: $(date -u +%Y%m%dT%H%M%SZ)" --allow-empty
git -C $VAULT_PATH pull --rebase
git -C $VAULT_PATH push
```

**Gitignore rules** (enforced before first sync):
```gitignore
.env
*.env.*
sessions/
cookies/
*.secret
*.pem
*.key
__pycache__/
.venv/
```

---

## Decision 4: Process Management on Cloud VM

**Decision**: PM2 (Node.js process manager) with `ecosystem.config.js`.

**Rationale**:
- PM2 is the de-facto standard for always-on Python/Node processes on Linux VMs.
- Supports auto-restart on crash, log rotation, `pm2 startup` for boot persistence.
- `pm2 save` + `pm2 startup` = single command to enable reboot-safe operation.
- PM2 cron jobs manage the vault sync interval without a separate systemd unit.

**Alternatives considered**:
- **systemd**: More native but requires root/sudo for service files; less portable.
- **supervisor**: Older, fewer features than PM2 for cron + process management combined.
- **Docker**: Adds complexity; not justified for a single-VM personal AI employee.

---

## Decision 5: Claim-by-Move Atomicity

**Decision**: Use `os.rename()` (POSIX atomic) to move files between vault subdirectories on the same filesystem.

**Rationale**:
- `os.rename()` on the same filesystem is guaranteed atomic by POSIX — no partial writes.
- No external lock server, database, or semaphore required.
- Works identically on Linux (cloud) and macOS/WSL (local).
- If rename fails with `FileNotFoundError`, another agent already claimed the file — graceful skip.

**Alternatives considered**:
- **File locking (fcntl)**: Requires both processes to cooperate on the lock protocol; rename is simpler.
- **Redis SETNX**: Overkill — adds a network dependency.
- **SQLite WAL**: Works but violates "vault = Markdown files" constitution principle.

---

## Decision 6: Domain Routing Field

**Decision**: Use YAML front-matter field `domain: cloud | local` in each ActionFile.

**Rationale**:
- Consistent with existing vault file conventions (all Markdown + YAML front-matter).
- Agents read the field before claiming — zero coupling between agents.
- Default behaviour for missing `domain` field: falls back to `local` (safer agent handles it).

---

## Decision 7: Heartbeat Protocol

**Decision**: Each agent writes `In_Progress/<AGENT_ID>/.heartbeat` with a Unix timestamp every 30s.

**Rationale**:
- Simple, file-based, no network required.
- Watchdog reads heartbeat age to distinguish "busy but alive" from "crashed".
- TTL check: `now - heartbeat_mtime > CLAIM_TTL_MINUTES * 60` → reclaim.

---

## Decision 8: Cloud VM OS + Provisioning

**Decision**: Ubuntu 22.04 LTS, provisioned via a single idempotent `setup_vm.sh` bash script.

**Rationale**:
- Ubuntu 22.04 LTS = 5-year support, widely supported by all major cloud providers.
- Single shell script keeps the setup auditable and version-controlled.
- Idempotency: script checks if tools are installed before re-installing.
- No Terraform/Ansible — reduces operational complexity for a single VM.

**Script responsibilities**:
1. `apt-get update && install git curl python3 python3-pip nodejs npm`
2. `npm install -g pm2`
3. `pip install uv`
4. `git clone <vault-repo> ~/AI_Employee_Vault`
5. `git clone <project-repo> ~/personal-ai-employee`
6. `cd ~/personal-ai-employee/phase-4-platinum && uv sync`
7. `cp .env.cloud.example .env` (operator fills in minimal cloud-only vars)
8. `pm2 start ecosystem.config.js && pm2 startup && pm2 save`

---

## Technology Resolutions Summary

| Question | Answer |
|----------|--------|
| Brain abstraction | Strategy pattern, `brain.py` + `providers/` |
| Groq SDK | `groq` pip package (OpenAI-compatible) |
| OpenRouter SDK | `openai` pip package with `base_url` override |
| Vault sync | Git + cron via PM2 |
| Process management | PM2 on Ubuntu 22.04 LTS |
| Claim atomicity | `os.rename()` |
| Domain routing | YAML front-matter `domain:` field |
| Heartbeat | File-based `.heartbeat` with mtime check |
| Secret exclusion | `.gitignore` enforced before first push |
