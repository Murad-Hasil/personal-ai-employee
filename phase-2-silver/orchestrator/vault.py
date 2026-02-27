"""vault.py — Vault I/O class for Phase 2 (Silver Tier).

Extends Phase 1 pattern with: write_plan, list_pending_approvals,
read_approval_signals, update_dashboard_v2.
"""
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path


class Vault:
    """Encapsulates all file I/O operations against the Obsidian vault."""

    def __init__(self, vault_path: str) -> None:
        self.path = Path(vault_path)
        if not self.path.exists():
            raise FileNotFoundError(
                f"Vault not found at {vault_path}. Run vault_setup.py first."
            )

    # ── Logging ─────────────────────────────────────────────────────────────

    def log(self, script: str, step: str, file: str, msg: str, level: str = "INFO") -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        log_file = "watcher.log" if "sentinel" in script else "loop.log"
        log_path = self.path / "Logs" / log_file
        os.makedirs(log_path.parent, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] [{level}] {script} | STEP: {step} | FILE: {file} | MSG: {msg}\n")
            fh.flush()

    # ── Task operations ──────────────────────────────────────────────────────

    def list_pending_tasks(self) -> list[Path]:
        needs_action = self.path / "Needs_Action"
        if not needs_action.exists():
            return []
        files = [
            f for f in needs_action.glob("*.*")
            if not f.name.endswith(".meta.md") and not f.name.startswith("APPROVAL_")
            and f.suffix == ".md"
        ]
        return sorted(files, key=lambda f: f.stat().st_mtime)

    def read_task(self, path: Path) -> str:
        content = path.read_text(encoding="utf-8")
        sidecar = path.parent / (path.name + ".meta.md")
        meta = sidecar.read_text(encoding="utf-8") if sidecar.exists() else ""
        return f"TASK FILE: {path.name}\n\n{content}\n\nMETADATA:\n{meta}"

    def complete_task(self, path: Path, decision: dict) -> None:
        outcome = decision.get("outcome_note", "Completed by AI Employee.")
        with open(path, "a", encoding="utf-8") as fh:
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            fh.write(f"\n\n## AI Employee Outcome\n\n**Completed at**: {ts}\n**Action**: {decision.get('action')}\n**Note**: {outcome}\n")
        sidecar = path.parent / (path.name + ".meta.md")
        if sidecar.exists():
            text = sidecar.read_text(encoding="utf-8")
            sidecar.write_text(text.replace("status: Pending", "status: Done"), encoding="utf-8")
        done_dir = self.path / "Done"
        os.makedirs(done_dir, exist_ok=True)
        shutil.move(str(path), str(done_dir / path.name))
        if sidecar.exists():
            shutil.move(str(sidecar), str(done_dir / sidecar.name))

    # ── Phase 2: Plan operations ─────────────────────────────────────────────

    def write_plan(self, plan_name: str, content: str) -> None:
        """Atomic write to /Plans/{plan_name}.md. Creates /Plans/ if absent."""
        plans_dir = self.path / "Plans"
        os.makedirs(plans_dir, exist_ok=True)
        target = plans_dir / plan_name
        tmp = plans_dir / (plan_name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)

    def plan_exists(self, task_name: str) -> bool:
        return (self.path / "Plans" / f"PLAN_{task_name}").exists()

    # ── Phase 2: Approval operations ─────────────────────────────────────────

    def list_pending_approvals(self) -> list[Path]:
        needs_action = self.path / "Needs_Action"
        if not needs_action.exists():
            return []
        return sorted(needs_action.glob("APPROVAL_*.md"), key=lambda f: f.stat().st_mtime)

    def approval_request_exists(self, task_name: str) -> Path | None:
        for f in self.list_pending_approvals():
            if task_name in f.name:
                return f
        approved = self.path / "Approved"
        if approved.exists():
            for f in approved.glob(f"APPROVAL_*{task_name}*"):
                return f
        return None

    def read_approval_signals(self, last_offset: int) -> tuple[list[str], int]:
        """Read new lines from /Logs/approval-signals.log since last_offset."""
        sig_log = self.path / "Logs" / "approval-signals.log"
        if not sig_log.exists():
            return [], last_offset
        with open(sig_log, "r", encoding="utf-8") as fh:
            fh.seek(last_offset)
            new_lines = [line.rstrip() for line in fh if line.strip()]
            new_offset = fh.tell()
        return new_lines, new_offset

    # ── Phase 2: Dashboard ───────────────────────────────────────────────────

    def update_dashboard_v2(
        self,
        pending: int,
        pending_approvals: int,
        done: int,
        recent_activity: list[str],
        failures: list[str],
    ) -> None:
        """Atomic dashboard write with approval count, recent activity, failures."""
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        activity_md = "\n".join(f"- {a}" for a in recent_activity[-5:]) or "- None"
        failures_md = "\n".join(f"- {f}" for f in failures[-5:]) or "- None"
        content = (
            f"# AI Employee Dashboard\n\n"
            f"**Updated**: {ts}\n\n"
            f"## Status\n\n"
            f"| Metric | Count |\n|--------|-------|\n"
            f"| Pending Tasks | {pending} |\n"
            f"| Pending Approvals | {pending_approvals} |\n"
            f"| Completed | {done} |\n\n"
            f"## Recent Activity\n\n{activity_md}\n\n"
            f"## Failures\n\n{failures_md}\n"
        )
        target = self.path / "Dashboard.md"
        tmp = self.path / "Dashboard.tmp.md"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(content)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, target)
        except OSError as exc:
            self.log("orchestrator", "write", "Dashboard.md", f"dashboard update failed: {exc}", "ERROR")
