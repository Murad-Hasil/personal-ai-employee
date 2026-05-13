# Contract: Claim-by-Move Protocol

**Module**: `phase-4-platinum/orchestrator/claim_manager.py`
**Date**: 2026-03-11

---

## Functions

### `ClaimManager.try_claim(action_file: Path) -> bool`

**Description**: Attempt to atomically claim an ActionFile. Returns `True` if claim succeeded, `False` if already claimed by another agent.

**Inputs**:
| Parameter | Type | Notes |
|-----------|------|-------|
| `action_file` | Path | Must be in `Needs_Action/` |

**Outputs**:
| Return | Condition |
|--------|-----------|
| `True` | File successfully moved to `In_Progress/<AGENT_ID>/` |
| `False` | `FileNotFoundError` on rename (another agent claimed it first) |

**Side effects**:
- Moves file to `In_Progress/<AGENT_ID>/<filename>`.
- Updates file YAML front-matter: `status: in_progress`, `claimed_by: <AGENT_ID>`, `claimed_at: <ISO8601>`.
- Starts heartbeat thread for this file.

**Errors**:
| Exception | Condition |
|-----------|-----------|
| `DomainMismatchError` | File `domain` field does not match `AGENT_DOMAIN` |

---

### `ClaimManager.release(action_file: Path, outcome: str) -> None`

**Description**: Move a completed/failed ActionFile to its final destination.

**Inputs**:
| Parameter | Type | Notes |
|-----------|------|-------|
| `action_file` | Path | Must be in `In_Progress/<AGENT_ID>/` |
| `outcome` | str | One of: `done`, `pending_approval`, `error` |

**Side effects**:
- Moves file to `Done/`, `Pending_Approval/`, or `Logs/` based on `outcome`.
- Updates YAML: `status: <outcome>`, `completed_at: <ISO8601>`.
- Stops heartbeat thread for this file.

---

### `ClaimManager.reclaim_stale(vault_path: Path) -> list[Path]`

**Description**: Find and reclaim stale `In_Progress/` files. Called by watchdog on each loop iteration.

**Returns**: List of files that were reclaimed (moved back to `Needs_Action/`).

**Stale condition**: `now - heartbeat_mtime > CLAIM_TTL_MINUTES * 60`

---

## Heartbeat Protocol

- File: `In_Progress/<AGENT_ID>/.heartbeat`
- Content: `str(time.time())`
- Write interval: `HEARTBEAT_INTERVAL` seconds (default 30)
- Written by: background thread started on `try_claim()`, stopped on `release()`

---

## File State Machine

```
Needs_Action/<file>.md
    │
    │  try_claim() ← os.rename() atomic
    ▼
In_Progress/<agent_id>/<file>.md   (.heartbeat updated every 30s)
    │
    ├─── release(outcome="done") ──────────────────→ Done/<file>.md
    ├─── release(outcome="pending_approval") ──────→ Pending_Approval/<file>.md
    ├─── release(outcome="error") ─────────────────→ Logs/<file>.md
    │
    └─── [stale: heartbeat expired]
              reclaim_stale() ← os.rename() back
              ▼
         Needs_Action/<file>.md   (retry on next loop)
```
