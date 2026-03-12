# Data Model: Phase 4 Platinum

**Branch**: `006-platinum-multi-model` | **Date**: 2026-03-11

---

## Entities

### 1. ActionFile

A Markdown file in the vault that represents a unit of work for an agent.

**Location**: `AI_Employee_Vault/Needs_Action/<filename>.md` (initial state)

**YAML Front-matter Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `task_type` | string | yes | One of: `email_triage`, `social_draft`, `health_check`, `financial_finalization`, `whatsapp_dispatch`, `social_post_execute` |
| `domain` | string | yes | `cloud` or `local` — designates the responsible agent |
| `status` | string | yes | See State Transitions below |
| `claimed_by` | string | no | `AGENT_ID` of the agent that claimed this file |
| `claimed_at` | ISO8601 | no | Timestamp when claim occurred |
| `completed_at` | ISO8601 | no | Timestamp when task finished |
| `created_at` | ISO8601 | yes | Timestamp when file was created |
| `source` | string | no | Origin reference (e.g., email thread ID, vault trigger filename) |
| `priority` | int | no | 1–5 (1=highest); default 3 |

**State Transitions**:

```
Needs_Action/           → status: pending
In_Progress/<agent_id>/ → status: in_progress
Pending_Approval/       → status: awaiting_approval   (HITL gate)
Approved/               → status: approved             (human moves file)
Done/                   → status: done
Logs/ (error)           → status: error
```

**Body**: Plain English description of the task, readable by both human and agent.

---

### 2. Agent

A running process that claims and processes ActionFiles.

**Configuration** (`.env`):

| Variable | Description |
|----------|-------------|
| `AGENT_ID` | Unique identifier: `cloud` or `local` |
| `AGENT_DOMAIN` | Which files to claim: `cloud` or `local` |
| `LLM_PROVIDER` | `anthropic`, `groq`, or `openrouter` |
| `ANTHROPIC_API_KEY` | Required if `LLM_PROVIDER=anthropic` |
| `GROQ_API_KEY` | Required if `LLM_PROVIDER=groq` |
| `OPENROUTER_API_KEY` | Required if `LLM_PROVIDER=openrouter` |
| `ANTHROPIC_MODEL` | Default: `claude-sonnet-4-6` |
| `GROQ_MODEL` | Default: `llama3-8b-8192` |
| `OPENROUTER_MODEL` | Default: `meta-llama/llama-3-70b` |
| `CLAIM_TTL_MINUTES` | Stale claim threshold; default: `30` |
| `HEARTBEAT_INTERVAL` | Seconds between heartbeat writes; default: `30` |
| `VAULT_PATH` | Absolute path to `AI_Employee_Vault` |

---

### 3. Brain

Stateless LLM dispatch layer. Not persisted — instantiated per call.

**Interface**:
```
Brain.ask(prompt: str, system: str = "", max_tokens: int = 1024) -> str
```

**Resolved provider map**:

| `LLM_PROVIDER` | Provider Class | SDK Package |
|----------------|---------------|-------------|
| `anthropic` | `AnthropicProvider` | `anthropic` |
| `groq` | `GroqProvider` | `groq` |
| `openrouter` | `OpenRouterProvider` | `openai` (base_url override) |

---

### 4. HeartbeatFile

**Location**: `AI_Employee_Vault/In_Progress/<AGENT_ID>/.heartbeat`

**Content**: Unix timestamp (float as string), updated every `HEARTBEAT_INTERVAL` seconds.

**Reclaim condition**: `os.path.getmtime(.heartbeat) < now - CLAIM_TTL_MINUTES * 60`

---

### 5. VaultSyncConfig

**Location**: `phase-4-platinum/sync/vault_sync.sh`

**PM2 cron config** (`ecosystem.config.js`):
```javascript
{ name: "vault-sync", script: "sync/vault_sync.sh", cron_restart: "*/1 * * * *", autorestart: false }
```

**Git remote**: `VAULT_SYNC_REMOTE` env var (SSH or HTTPS URL to private repo)

---

### 6. PM2EcosystemConfig

**Location**: `phase-4-platinum/ecosystem.config.js`

**Processes managed**:

| PM2 Name | Script | Restart Policy |
|----------|--------|---------------|
| `watchdog` | `orchestrator/watchdog_loop.py` | always |
| `vault-sync` | `sync/vault_sync.sh` | cron: `*/1 * * * *` |
| `email-sentinel` | `sentinels/email_sentinel.py` | always |
| `health-sentinel` | `sentinels/health_sentinel.py` | always |

---

## Vault Folder Extensions (new in Platinum)

The constitution vault structure is extended with two new subdirectories:

```
/AI_Employee_Vault/
  /In_Progress/          ← NEW: claimed tasks; subfolders per AGENT_ID
    /cloud/
    /local/
  /Pending_Approval/     ← EXISTS (used in Gold); extended for cross-agent handoffs
```

Note: `/In_Progress/` is **not synced** between cloud and local (transient process state). Only the final handoff file written to `/Pending_Approval/` is synced.
