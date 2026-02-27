"""approval_watcher_sentinel.py — Approval/Rejection folder watcher (Phase 2).

Monitors /Approved/ and /Rejected/ for file moves (human decisions).
Appends APPROVED/REJECTED signals to /Logs/approval-signals.log.

Run: uv run python approval_watcher.py  |  Stop: Ctrl-C
"""
import os
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


def _append_signal(log_path: Path, signal_line: str) -> None:
    os.makedirs(log_path.parent, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(signal_line + "\n")
        fh.flush()


class ApprovalHandler(FileSystemEventHandler):
    """Detects files moved or created in /Approved/ and /Rejected/."""

    def __init__(self, approved_dir: Path, rejected_dir: Path, signal_log: Path) -> None:
        super().__init__()
        self._approved = str(approved_dir)
        self._rejected = str(rejected_dir)
        self._signal_log = signal_log

    def _handle(self, path: str) -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        basename = Path(path).name
        if not basename.endswith(".md"):
            return
        if path.startswith(self._approved):
            line = f"APPROVED:{basename}:{ts}"
            _append_signal(self._signal_log, line)
            print(f"[INFO] approval_watcher | STEP: signal | FILE: {basename} | MSG: APPROVED")
        elif path.startswith(self._rejected):
            line = f"REJECTED:{basename}:{ts}"
            _append_signal(self._signal_log, line)
            print(f"[INFO] approval_watcher | STEP: signal | FILE: {basename} | MSG: REJECTED")

    def on_moved(self, event) -> None:
        if event.is_directory:
            return
        self._handle(event.dest_path)

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        self._handle(event.src_path)


def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")
    vault_path_str = os.environ.get("VAULT_PATH", "").strip()
    if not vault_path_str:
        raise EnvironmentError("VAULT_PATH is not set.")
    vault = Path(vault_path_str)
    approved_dir = vault / "Approved"
    rejected_dir = vault / "Rejected"
    signal_log = vault / "Logs" / "approval-signals.log"
    os.makedirs(approved_dir, exist_ok=True)
    os.makedirs(rejected_dir, exist_ok=True)
    os.makedirs(signal_log.parent, exist_ok=True)

    handler = ApprovalHandler(approved_dir, rejected_dir, signal_log)
    observer = Observer()
    observer.schedule(handler, str(approved_dir), recursive=False)
    observer.schedule(handler, str(rejected_dir), recursive=False)

    def _shutdown(signum, frame):
        observer.stop()
        observer.join()

    signal.signal(signal.SIGTERM, _shutdown)
    observer.start()
    print(f"[INFO] approval_watcher | STEP: init | FILE: none | MSG: watching Approved/ and Rejected/")
    try:
        while observer.is_alive():
            observer.join(timeout=1.0)
    except KeyboardInterrupt:
        observer.stop()
        observer.join()
        print("[INFO] approval_watcher stopped cleanly.")


if __name__ == "__main__":
    main()
