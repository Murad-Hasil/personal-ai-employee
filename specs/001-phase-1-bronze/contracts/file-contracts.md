# File Contracts: Phase 1 — Bronze Tier

**Branch**: `001-phase-1-bronze` | **Date**: 2026-02-19

Phase 1 has no HTTP APIs. All "contracts" are file-based interfaces between the three
components: File System Sentinel, Orchestrator, and the Vault.

---

## Contract 1: Drop Folder → Needs_Action/ (Sentinel Output)

**Producer**: `file_system_sentinel.py`
**Consumer**: `orchestrator.py` (via `vault.list_pending_tasks()`)

### Sentinel MUST produce (for every file detected):

1. **Task file** at `$VAULT_PATH/Needs_Action/<filename>`
   - Content: original file bytes, unmodified
   - Filename: collision-safe (see collision rule below)

2. **Metadata sidecar** at `$VAULT_PATH/Needs_Action/<filename>.meta.md`
   - Format: YAML front-matter + Markdown body
   - Required fields: `source`, `arrived_at`, `file_type`, `status: Pending`,
     `empty_file`, `collision_resolved`, `original_name`

### Collision rule:
If `<filename>` already exists in `Needs_Action/`:
- Rename to `<basename>_<YYYYMMDDTHHmmss><ext>`
- Set `collision_resolved: true` in sidecar
- Set `original_name: <original filename>` in sidecar

### Sentinel MUST NOT:
- Read files from `Needs_Action/`, `Done/`, `Approved/`, or any processed folder
- Modify the content of moved files
- Write to `Logs/loop.log` (that is the orchestrator's log)

---

## Contract 2: Orchestrator → Brain (Claude API Request)

**Producer**: `brain.py` (caller)
**Consumer**: Claude API (`claude-sonnet-4-5-20250929`)

### Request format:

```python
client.messages.create(
    model="claude-sonnet-4-5-20250929",
    max_tokens=1024,
    system=<contents of prompts/system.md>,
    messages=[
        {
            "role": "user",
            "content": f"TASK FILE: {task_filename}\n\n{task_content}\n\nMETADATA:\n{sidecar_content}"
        }
    ]
)
```

### Response contract (Claude MUST return valid JSON only):

```json
{
  "action": "move_to_done | write_hitl_request | invoke_mcp_tool | write_file",
  "sensitive": false,
  "tool": null,
  "tool_params": {},
  "outcome_note": "Plain English summary for vault.",
  "confidence": "high | medium | low"
}
```

### Failure handling (orchestrator responsibility):
- `response.content[0].text` is not valid JSON → `WARN` log → leave task → exit
- `confidence == "low"` → `WARN` log → leave task → exit
- API timeout / HTTP error → `ERROR` log → leave task → exit
- `sensitive == true` → HITL gate (Phase 1: not expected; log `WARN` + leave task)

---

## Contract 3: Orchestrator → Done/ (Task Completion)

**Producer**: `orchestrator.py` (via `vault.complete_task()`)
**Consumer**: Human (reads in Obsidian) + future bi_logic_developer skill

### Orchestrator MUST:
1. Append `outcome_note` from BrainDecision to the task file (as a new Markdown section)
2. Move the task file to `$VAULT_PATH/Done/<filename>`
3. Move the sidecar file to `$VAULT_PATH/Done/<filename>.meta.md`
4. Update sidecar `status` field to `Done` before moving

### Format appended to task file:

```markdown

---

## AI Employee Outcome

**Processed at**: 2026-02-19T14:30:00Z
**Decision**: move_to_done
**Confidence**: high

Plain English summary written by Claude here.
```

### Orchestrator MUST NOT:
- Move task file if Claude API call failed
- Move task file if JSON parse failed
- Move task file if `confidence == "low"`
- Delete the sidecar — it moves with the task file to `Done/`

---

## Contract 4: Orchestrator → Dashboard.md (State Update)

**Producer**: `vault.update_dashboard()` in `orchestrator.py`
**Consumer**: Human (reads in Obsidian)

### Dashboard.md structure (atomic overwrite on each loop iteration):

```markdown
# AI Employee Dashboard

**Last Updated**: 2026-02-19T14:30:00Z

## Status

| Metric | Value |
|--------|-------|
| Pending Tasks | 3 |
| Completed Tasks | 14 |
| Last Loop Run | 2026-02-19T14:30:00Z |
| Last Briefing | Never |

## Bank Balance

> 💰 **Not connected** — update manually or connect accounting integration in Phase 3.

## Pending Messages

> 📬 **Not connected** — Email/LinkedIn integration available in Phase 2.

## Active Projects

> *(Update manually in Business_Goals.md — Brain reads this for context)*
```

### Write rule:
- Atomic: write to `Dashboard.tmp.md` in same directory → `os.fsync()` → `os.replace()`
- Update ONLY the Status table values (`Pending Tasks`, `Completed Tasks`, `Last Loop Run`)
- Preserve all other sections (Bank Balance, Pending Messages, Active Projects) unchanged

---

## Contract 5: Sentinel / Orchestrator → Logs (Append-Only)

**Producer**: `file_system_sentinel.py` → `Logs/watcher.log`
**Producer**: `orchestrator.py` → `Logs/loop.log`
**Consumer**: Human (tail -f), future qa_security_auditor skill

### Log entry format (one line per event):

```
[2026-02-19T14:30:00Z] [INFO] file_system_sentinel | STEP: watch | FILE: invoice_acme.pdf | MSG: file received, moved to Needs_Action/
[2026-02-19T14:30:01Z] [INFO] orchestrator | STEP: watch | FILE: none | MSG: 1 pending task found
[2026-02-19T14:30:02Z] [INFO] orchestrator | STEP: read | FILE: invoice_acme.pdf | MSG: task loaded, 1024 bytes
[2026-02-19T14:30:03Z] [INFO] orchestrator | STEP: decide | FILE: invoice_acme.pdf | MSG: decision=move_to_done confidence=high
[2026-02-19T14:30:04Z] [INFO] orchestrator | STEP: act | FILE: invoice_acme.pdf | MSG: moved to Done/
[2026-02-19T14:30:04Z] [INFO] orchestrator | STEP: write | FILE: dashboard | MSG: Dashboard.md updated (pending=0, done=1)
```

### Rules:
- `watcher.log` → sentinel appends only; orchestrator MUST NOT write here
- `loop.log` → orchestrator appends only; sentinel MUST NOT write here
- Both files MUST be opened in append mode (`'a'`) — never truncate, never overwrite
- Log files are excluded from `.gitignore` (they stay local; never committed)
