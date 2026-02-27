"""orchestrator.py — Phase 2 Ralph Wiggum master loop.

Watch → Read → Plan → Decide → Gate → Act → Write

On-demand: run once per invocation.
Dry-run: DRY_RUN=true skips Act step.
"""
import json
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

from orchestrator import actions, brain, hitl, planner
from orchestrator.vault import Vault


def _process_approval_signals(vault: Vault, signal_offset: int) -> int:
    """Read new approval signals, execute or cancel approved actions."""
    signals, new_offset = vault.read_approval_signals(signal_offset)
    for line in signals:
        if not line:
            continue
        parts = line.split(":", 2)
        if len(parts) < 2:
            continue
        status, filename = parts[0], parts[1]
        approved_dir = vault.path / "Approved"
        approval_file = approved_dir / filename
        if status == "APPROVED" and approval_file.exists():
            _execute_approved_action(approval_file, vault)
        elif status == "REJECTED":
            rejected_file = vault.path / "Rejected" / filename
            if rejected_file.exists():
                vault.log("orchestrator", "gate", filename, "action cancelled by rejection")
                print(f"[INFO] orchestrator | STEP: gate | FILE: {filename} | MSG: action cancelled")
        elif status == "APPROVED" and not approval_file.exists():
            vault.log("orchestrator", "gate", filename, "APPROVED signal but file not found in Approved/", "WARN")
    return new_offset


def _execute_approved_action(approval_file: Path, vault: Vault) -> None:
    """Parse an approval file and execute the approved action."""
    content = approval_file.read_text(encoding="utf-8")
    decision = {"action": "send_email", "sensitive": True, "outcome_note": "Approved email send"}
    to = subject = body = thread_id = ""
    for line in content.splitlines():
        if line.startswith("to:"):
            to = line[3:].strip()
        elif line.startswith("subject:"):
            subject = line[8:].strip()
        elif line.startswith("thread_id:") and "null" not in line:
            thread_id = line[10:].strip()
    # Extract body from markdown (between **Body**: and ---)
    if "**Body**:" in content:
        body_start = content.index("**Body**:") + 9
        body_end = content.find("\n---", body_start)
        body = content[body_start:body_end].strip() if body_end != -1 else content[body_start:].strip()
    decision["tool_params"] = {"to": to, "subject": subject, "body": body, "thread_id": thread_id}
    result = actions.execute(decision, approval_file, vault)
    vault.log("orchestrator", "act", approval_file.name, result)
    print(f"[INFO] orchestrator | STEP: act | FILE: {approval_file.name} | MSG: {result}")


def run() -> None:  # noqa: PLR0912
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")
    vault_path_str = os.environ.get("VAULT_PATH", "").strip()
    if not vault_path_str:
        raise EnvironmentError("VAULT_PATH is not set.")
    vault = Vault(vault_path_str)
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    # ── WATCH ──────────────────────────────────────────────────────────────
    vault.log("orchestrator", "watch", "none", "loop started")

    # Process any pending approval signals first
    signal_offset = _process_approval_signals(vault, 0)

    tasks = vault.list_pending_tasks()
    if not tasks:
        vault.log("orchestrator", "watch", "none", "no tasks found — exiting")
        print("[INFO] orchestrator | STEP: watch | FILE: none | MSG: no tasks found — exiting")
        _write_dashboard(vault)
        return

    task = tasks[0]
    vault.log("orchestrator", "watch", task.name, f"{len(tasks)} pending task(s) found")
    print(f"[INFO] orchestrator | STEP: watch | FILE: {task.name} | MSG: {len(tasks)} pending task(s) found")

    # ── READ ───────────────────────────────────────────────────────────────
    content = vault.read_task(task)
    vault.log("orchestrator", "read", task.name, f"task loaded, {len(content)} bytes")
    print(f"[INFO] orchestrator | STEP: read | FILE: {task.name} | MSG: task loaded, {len(content)} bytes")

    # ── PLAN ───────────────────────────────────────────────────────────────
    plan = None
    if vault.plan_exists(task.name):
        plan_path = vault.path / "Plans" / f"PLAN_{task.name}"
        plan_text = plan_path.read_text(encoding="utf-8")
        # Extract confidence from front-matter
        conf = "high"
        for line in plan_text.splitlines():
            if line.startswith("confidence:"):
                conf = line.split(":", 1)[1].strip()
            if line.startswith("requires_hitl:"):
                requires = line.split(":", 1)[1].strip() == "true"
        plan = {"confidence": conf, "requires_hitl": requires if "requires" in dir() else False}
        vault.log("orchestrator", "plan", task.name, f"existing plan found, confidence={conf}")
    else:
        try:
            plan = planner.generate_plan(content, task.name, vault)
        except Exception as exc:  # noqa: BLE001
            vault.log("orchestrator", "plan", task.name, f"planning failed: {exc}", "ERROR")
            print(f"[ERROR] orchestrator | STEP: plan | FILE: {task.name} | MSG: planning failed: {exc}")
            return

    if plan.get("confidence") == "low":
        vault.log("orchestrator", "plan", task.name, "confidence=low — leaving task for manual review", "WARN")
        print(f"[WARN] orchestrator | STEP: plan | FILE: {task.name} | MSG: confidence=low — leaving for manual review")
        _write_dashboard(vault)
        return

    vault.log("orchestrator", "plan", task.name,
              f"plan ready: confidence={plan.get('confidence')}, requires_hitl={plan.get('requires_hitl')}")
    print(f"[INFO] orchestrator | STEP: plan | FILE: {task.name} | MSG: confidence={plan.get('confidence')}, requires_hitl={plan.get('requires_hitl')}")

    # ── DECIDE ─────────────────────────────────────────────────────────────
    try:
        decision = brain.reason(content, plan)
    except (json.JSONDecodeError, ValueError) as exc:
        vault.log("orchestrator", "decide", task.name, f"malformed decision: {exc}", "WARN")
        return
    except Exception as exc:  # noqa: BLE001
        vault.log("orchestrator", "decide", task.name, f"brain error: {exc}", "ERROR")
        print(f"[ERROR] orchestrator | STEP: decide | FILE: {task.name} | MSG: brain error: {exc}")
        return

    if decision.get("confidence") == "low":
        vault.log("orchestrator", "decide", task.name, "confidence=low — leaving task", "WARN")
        _write_dashboard(vault)
        return

    vault.log("orchestrator", "decide", task.name,
              f"decision={decision['action']} confidence={decision.get('confidence')}")
    print(f"[INFO] orchestrator | STEP: decide | FILE: {task.name} | MSG: decision={decision['action']}")

    # ── GATE ───────────────────────────────────────────────────────────────
    if hitl.is_sensitive(plan) or decision.get("sensitive"):
        approval_path = hitl.write_approval_request(plan, task, decision, vault)
        vault.log("orchestrator", "gate", task.name,
                  f"sensitive action — approval request written: {approval_path.name}", "WARN")
        print(f"[WARN] orchestrator | STEP: gate | FILE: {task.name} | MSG: approval request written")
        _write_dashboard(vault)
        return

    # ── ACT ────────────────────────────────────────────────────────────────
    if dry_run:
        vault.log("orchestrator", "act", task.name, f"DRY_RUN: would execute {decision['action']}")
        print(f"[INFO] orchestrator | STEP: act | FILE: {task.name} | MSG: DRY_RUN: would execute {decision['action']}")
        _write_dashboard(vault)
        return

    result = actions.execute(decision, task, vault)
    vault.log("orchestrator", "act", task.name, result)
    print(f"[INFO] orchestrator | STEP: act | FILE: {task.name} | MSG: {result}")

    # ── WRITE ──────────────────────────────────────────────────────────────
    _write_dashboard(vault)


def _write_dashboard(vault: Vault) -> None:
    """Update Dashboard.md with current vault state."""
    pending = len(vault.list_pending_tasks())
    pending_approvals = len(vault.list_pending_approvals())
    done_dir = vault.path / "Done"
    done = len(list(done_dir.glob("*.md"))) if done_dir.exists() else 0
    log_path = vault.path / "Logs" / "loop.log"
    recent_activity: list[str] = []
    failures: list[str] = []
    if log_path.exists():
        lines = log_path.read_text(encoding="utf-8").splitlines()
        for line in reversed(lines):
            if "[INFO]" in line and len(recent_activity) < 5:
                recent_activity.insert(0, line[:120])
            if "[ERROR]" in line and len(failures) < 5:
                failures.insert(0, line[:120])
    vault.update_dashboard_v2(pending, pending_approvals, done, recent_activity, failures)
    vault.log("orchestrator", "write", "dashboard",
              f"Dashboard.md updated (pending={pending}, approvals={pending_approvals}, done={done})")
    print(f"[INFO] orchestrator | STEP: write | FILE: dashboard | MSG: Dashboard.md updated (pending={pending}, approvals={pending_approvals}, done={done})")


if __name__ == "__main__":
    run()
