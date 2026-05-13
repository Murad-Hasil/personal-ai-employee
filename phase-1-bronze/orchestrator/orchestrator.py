"""orchestrator.py — master loop entry point (Phase 1, ≤200 lines).

Ralph Wiggum loop: Watch → Read → Decide → Gate → Act → Write

Run once on-demand:
    uv run python run_orchestrator.py
    # or: uv run python -m orchestrator.orchestrator

Dry-run (no vault changes):
    DRY_RUN=true uv run python run_orchestrator.py
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from orchestrator import actions, brain, hitl
from orchestrator.vault import Vault


def run() -> None:  # noqa: PLR0912
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

    vault_path_str = os.environ.get("VAULT_PATH", "").strip()
    if not vault_path_str:
        raise EnvironmentError(
            "VAULT_PATH is not set. Copy .env.example to .env and fill in VAULT_PATH."
        )

    vault = Vault(vault_path_str)
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    # ── WATCH ──────────────────────────────────────────────────────────
    vault.log("orchestrator", "watch", "none", "loop started", "INFO")
    tasks = vault.list_pending_tasks()

    if not tasks:
        vault.log(
            "orchestrator", "watch", "none", "no tasks found — exiting", "INFO"
        )
        print("[INFO] orchestrator | STEP: watch | FILE: none | MSG: no tasks found — exiting")
        return

    task = tasks[0]
    vault.log(
        "orchestrator",
        "watch",
        task.name,
        f"{len(tasks)} pending task(s) found",
        "INFO",
    )
    print(
        f"[INFO] orchestrator | STEP: watch | FILE: {task.name} | "
        f"MSG: {len(tasks)} pending task(s) found"
    )

    # ── READ ───────────────────────────────────────────────────────────
    content = vault.read_task(task)
    vault.log(
        "orchestrator",
        "read",
        task.name,
        f"task loaded, {len(content)} bytes",
        "INFO",
    )
    print(
        f"[INFO] orchestrator | STEP: read | FILE: {task.name} | "
        f"MSG: task loaded, {len(content)} bytes"
    )

    # ── DECIDE ─────────────────────────────────────────────────────────
    try:
        decision = brain.reason(content)
    except json.JSONDecodeError as exc:
        vault.log("orchestrator", "decide", task.name, f"malformed JSON: {exc}", "WARN")
        print(f"[WARN] orchestrator | STEP: decide | FILE: {task.name} | MSG: malformed JSON: {exc}")
        return
    except Exception as exc:  # noqa: BLE001
        vault.log("orchestrator", "decide", task.name, f"brain error: {exc}", "ERROR")
        print(f"[ERROR] orchestrator | STEP: decide | FILE: {task.name} | MSG: brain error: {exc}")
        return

    if decision.get("confidence") == "low":
        vault.log(
            "orchestrator", "decide", task.name, "confidence=low — leaving task", "WARN"
        )
        print(f"[WARN] orchestrator | STEP: decide | FILE: {task.name} | MSG: confidence=low — leaving task")
        return

    vault.log(
        "orchestrator",
        "decide",
        task.name,
        f"decision={decision['action']} confidence={decision['confidence']}",
        "INFO",
    )
    print(
        f"[INFO] orchestrator | STEP: decide | FILE: {task.name} | "
        f"MSG: decision={decision['action']} confidence={decision['confidence']}"
    )

    # ── GATE ───────────────────────────────────────────────────────────
    if hitl.is_sensitive(decision):
        vault.log(
            "orchestrator", "gate", task.name, "HITL required — not supported in Phase 1", "WARN"
        )
        print(f"[WARN] orchestrator | STEP: gate | FILE: {task.name} | MSG: HITL required — not supported in Phase 1")
        return

    # ── ACT ────────────────────────────────────────────────────────────
    if dry_run:
        vault.log(
            "orchestrator",
            "act",
            task.name,
            f"DRY_RUN: would execute {decision['action']}",
            "INFO",
        )
        print(
            f"[INFO] orchestrator | STEP: act | FILE: {task.name} | "
            f"MSG: DRY_RUN: would execute {decision['action']}"
        )
        return

    result = actions.execute(decision, task, vault)
    vault.log("orchestrator", "act", task.name, result, "INFO")
    print(f"[INFO] orchestrator | STEP: act | FILE: {task.name} | MSG: {result}")

    # ── WRITE ──────────────────────────────────────────────────────────
    pending = len(vault.list_pending_tasks())
    done_dir = Path(vault_path_str) / "Done"
    done_count = len(list(done_dir.glob("*"))) if done_dir.exists() else 0
    vault.update_dashboard(pending, done_count)
    vault.log(
        "orchestrator",
        "write",
        "dashboard",
        f"Dashboard.md updated (pending={pending}, done={done_count})",
        "INFO",
    )
    print(
        f"[INFO] orchestrator | STEP: write | FILE: dashboard | "
        f"MSG: Dashboard.md updated (pending={pending}, done={done_count})"
    )


if __name__ == "__main__":
    run()
