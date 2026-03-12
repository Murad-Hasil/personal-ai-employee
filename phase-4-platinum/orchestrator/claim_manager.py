"""Claim-by-Move coordination protocol for Platinum agents."""
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..utils.frontmatter_utils import read_frontmatter, write_frontmatter
except ImportError:
    from utils.frontmatter_utils import read_frontmatter, write_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)


class _HeartbeatThread(threading.Thread):
    """Writes a Unix timestamp to .heartbeat every interval seconds."""

    def __init__(self, heartbeat_file: Path, interval: int) -> None:
        super().__init__(daemon=True)
        self._file = heartbeat_file
        self._interval = interval
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._file.write_text(str(time.time()))
            except Exception as exc:
                logger.warning("Heartbeat write failed: %s", exc)
            self._stop_event.wait(self._interval)

    def stop(self) -> None:
        self._stop_event.set()
        self.join(timeout=2)


class ClaimManager:
    """Atomic task claiming with heartbeat liveness detection."""

    def __init__(self, vault_path: Path) -> None:
        self._vault = vault_path
        self._agent_id = os.getenv("AGENT_ID", "local")
        self._ttl = int(os.getenv("CLAIM_TTL_MINUTES", "30")) * 60
        self._hb_interval = int(os.getenv("HEARTBEAT_INTERVAL", "30"))
        self._hb_threads: dict[str, _HeartbeatThread] = {}
        self._in_progress = vault_path / "In_Progress" / self._agent_id
        self._in_progress.mkdir(parents=True, exist_ok=True)

    def try_claim(self, action_file: Path) -> bool:
        """Atomically claim action_file by moving it to In_Progress/<agent_id>/.

        Returns True on success, False if already claimed.
        """
        dest = self._in_progress / action_file.name
        try:
            os.rename(action_file, dest)
        except FileNotFoundError:
            return False
        write_frontmatter(dest, {
            "status": "in_progress",
            "claimed_by": self._agent_id,
            "claimed_at": datetime.now(timezone.utc).isoformat(),
        })
        hb_file = self._in_progress / ".heartbeat"
        thread = _HeartbeatThread(hb_file, self._hb_interval)
        thread.start()
        self._hb_threads[action_file.name] = thread
        logger.info("Claimed: %s", action_file.name)
        return True

    def release(self, action_file: Path, outcome: str) -> None:
        """Move action_file to its final destination based on outcome."""
        destinations = {
            "done": self._vault / "Done",
            "pending_approval": self._vault / "Pending_Approval",
            "error": self._vault / "Logs",
        }
        dest_dir = destinations.get(outcome, self._vault / "Logs")
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / action_file.name
        write_frontmatter(action_file, {
            "status": outcome,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        try:
            os.rename(action_file, dest)
        except Exception as exc:
            logger.error("release() rename failed: %s", exc)
        thread = self._hb_threads.pop(action_file.name, None)
        if thread:
            thread.stop()
        logger.info("Released: %s → %s", action_file.name, outcome)

    def reclaim_stale(self, vault_path: Path) -> list:
        """Find and reclaim stale In_Progress files from ALL agents."""
        reclaimed = []
        in_progress_root = vault_path / "In_Progress"
        if not in_progress_root.exists():
            return reclaimed
        hb_path = self._in_progress / ".heartbeat"
        hb_age = time.time() - hb_path.stat().st_mtime if hb_path.exists() else float("inf")
        for agent_dir in in_progress_root.iterdir():
            if not agent_dir.is_dir():
                continue
            for md_file in agent_dir.glob("*.md"):
                if hb_age < self._ttl:
                    continue
                dest = vault_path / "Needs_Action" / md_file.name
                try:
                    os.rename(md_file, dest)
                    reclaimed.append(dest)
                    logger.warning("Reclaimed stale task: %s", md_file.name)
                except Exception as exc:
                    logger.error("Reclaim failed for %s: %s", md_file.name, exc)
        return reclaimed
