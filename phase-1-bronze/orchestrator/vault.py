"""Vault — all file I/O for the AI Employee vault (Phase 1)."""
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path


class Vault:
    """Encapsulates all read/write operations on the Obsidian-style vault."""

    def __init__(self, vault_path: str) -> None:
        self.path = Path(vault_path)
        if not self.path.exists():
            raise FileNotFoundError(
                f"VAULT_PATH does not exist: {vault_path}\n"
                "Run `uv run python orchestrator/vault_setup.py` first."
            )

    # ------------------------------------------------------------------
    # Task queries
    # ------------------------------------------------------------------

    def list_pending_tasks(self) -> list[Path]:
        """Return non-sidecar files in Needs_Action/ sorted FIFO by arrived_at."""
        needs_action = self.path / "Needs_Action"
        if not needs_action.exists():
            return []

        tasks = [
            p for p in needs_action.iterdir()
            if p.is_file() and not p.name.endswith(".meta.md")
        ]

        def _sort_key(p: Path) -> float:
            sidecar = needs_action / (p.name + ".meta.md")
            if sidecar.exists():
                try:
                    content = sidecar.read_text(encoding="utf-8")
                    for line in content.splitlines():
                        if line.startswith("arrived_at:"):
                            ts_str = line.split(":", 1)[1].strip()
                            dt = datetime.fromisoformat(
                                ts_str.replace("Z", "+00:00")
                            )
                            return dt.timestamp()
                except Exception:
                    pass
            return p.stat().st_mtime

        tasks.sort(key=_sort_key)
        return tasks

    def read_task(self, path: Path) -> str:
        """Read task file + sidecar and return combined context string."""
        task_content = path.read_text(encoding="utf-8")
        sidecar_path = path.parent / (path.name + ".meta.md")
        sidecar_content = (
            sidecar_path.read_text(encoding="utf-8")
            if sidecar_path.exists()
            else "(no metadata sidecar found)"
        )
        return (
            f"TASK FILE: {path.name}\n\n"
            f"{task_content}\n\n"
            f"METADATA:\n{sidecar_content}"
        )

    # ------------------------------------------------------------------
    # Task lifecycle
    # ------------------------------------------------------------------

    def complete_task(self, path: Path, decision: dict) -> None:
        """Append outcome note, update sidecar status, move both to Done/."""
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        outcome_section = (
            "\n\n---\n\n"
            "## AI Employee Outcome\n\n"
            f"**Processed at**: {now_utc}\n"
            f"**Decision**: {decision.get('action', 'unknown')}\n"
            f"**Confidence**: {decision.get('confidence', 'unknown')}\n\n"
            f"{decision.get('outcome_note', '')}\n"
        )
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(outcome_section)

        sidecar_path = path.parent / (path.name + ".meta.md")
        if sidecar_path.exists():
            content = sidecar_path.read_text(encoding="utf-8")
            content = content.replace("status: Pending", "status: Done", 1)
            content = content.replace("status: In_Progress", "status: Done", 1)
            sidecar_path.write_text(content, encoding="utf-8")

        done_dir = self.path / "Done"
        os.makedirs(done_dir, exist_ok=True)

        shutil.move(str(path), str(done_dir / path.name))
        if sidecar_path.exists():
            shutil.move(str(sidecar_path), str(done_dir / sidecar_path.name))

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------

    def update_dashboard(self, pending: int, done: int) -> None:
        """Atomically overwrite Dashboard.md with current counts."""
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        content = (
            "# AI Employee Dashboard\n\n"
            f"**Last Updated**: {now_utc}\n\n"
            "## Status\n\n"
            "| Metric | Value |\n"
            "|--------|-------|\n"
            f"| Pending Tasks | {pending} |\n"
            f"| Completed Tasks | {done} |\n"
            f"| Last Loop Run | {now_utc} |\n"
            "| Last Briefing | Never |\n\n"
            "## Bank Balance\n\n"
            "> 💰 **Not connected** — update manually or connect accounting integration in Phase 3.\n\n"
            "## Pending Messages\n\n"
            "> 📬 **Not connected** — Email/LinkedIn integration available in Phase 2.\n\n"
            "## Active Projects\n\n"
            "> *(Update manually in Business_Goals.md — Brain reads this for context)*\n"
        )
        dashboard = self.path / "Dashboard.md"
        tmp = self.path / "Dashboard.tmp.md"
        tmp.write_text(content, encoding="utf-8")
        with open(tmp, "r+b") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, dashboard)

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------

    def log(
        self,
        script: str,
        step: str,
        file: str,
        msg: str,
        level: str = "INFO",
    ) -> None:
        """Append one log line to watcher.log or loop.log."""
        logs_dir = self.path / "Logs"
        os.makedirs(logs_dir, exist_ok=True)
        log_file = (
            logs_dir / "watcher.log"
            if "sentinel" in script
            else logs_dir / "loop.log"
        )
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = (
            f"[{now_utc}] [{level}] {script} | "
            f"STEP: {step} | FILE: {file} | MSG: {msg}\n"
        )
        with open(log_file, "a", encoding="utf-8") as fh:
            fh.write(line)
