"""Sentinel process monitoring module."""
import os
import time
import signal
import subprocess
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, List

logger = logging.getLogger(__name__)


class SentinelMonitor:
    """Monitor a single sentinel process."""

    # Crash loop detection
    CRASH_LOOP_THRESHOLD = 5  # restarts
    CRASH_LOOP_WINDOW = 600    # 10 minutes (seconds)

    def __init__(self, name: str, pid_file: Path, start_command: List[str]):
        """
        Initialize sentinel monitor.

        Args:
            name: Sentinel name (e.g., "gmail_watcher")
            pid_file: Path to PID file
            start_command: Command to start the sentinel
        """
        self.name = name
        self.pid_file = Path(pid_file)
        self.start_command = start_command
        self.restart_count = 0
        self.restart_times: List[datetime] = []
        self.last_restart: Optional[datetime] = None
        self.crash_loop_disabled = False

    def is_alive(self) -> bool:
        """
        Check if process is alive via PID file and /proc check.

        Returns:
            True if process is running, False otherwise
        """
        if not self.pid_file.exists():
            return False

        try:
            pid = int(self.pid_file.read_text().strip())

            # Check /proc/{pid} exists (Linux/WSL)
            proc_path = Path(f"/proc/{pid}")
            return proc_path.exists()

        except (ValueError, OSError) as e:
            logger.warning(f"{self.name}: Failed to check PID - {e}")
            return False

    def restart(self) -> None:
        """
        Restart the sentinel process.

        Steps:
        1. Send SIGTERM to old PID (if exists)
        2. Wait 5s, send SIGKILL if still alive
        3. Spawn new process
        4. Update restart count and timestamp
        """
        logger.info(f"{self.name}: Attempting restart...")

        # Clean up stale PID
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())

                # Send SIGTERM (graceful)
                try:
                    os.kill(pid, signal.SIGTERM)
                    logger.info(f"{self.name}: Sent SIGTERM to PID {pid}")
                    time.sleep(5)

                    # Check if still alive, send SIGKILL
                    if Path(f"/proc/{pid}").exists():
                        os.kill(pid, signal.SIGKILL)
                        logger.info(f"{self.name}: Sent SIGKILL to PID {pid} (zombie)")

                except ProcessLookupError:
                    logger.debug(f"{self.name}: Process {pid} already dead")

            except (ValueError, OSError) as e:
                logger.warning(f"{self.name}: Error killing old process - {e}")

            finally:
                self.pid_file.unlink(missing_ok=True)

        # Spawn new process
        try:
            process = subprocess.Popen(
                self.start_command,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            # Wait for PID file to be created (up to 10 seconds)
            for _ in range(20):
                if self.pid_file.exists():
                    break
                time.sleep(0.5)

            if not self.pid_file.exists():
                logger.error(f"{self.name}: PID file not created after restart")
                return

            new_pid = int(self.pid_file.read_text().strip())

            # Update restart tracking
            self.restart_count += 1
            self.last_restart = datetime.now()
            self.restart_times.append(self.last_restart)

            logger.info(
                f"{self.name}: Restarted successfully "
                f"(PID {new_pid}, restart count: {self.restart_count})"
            )

        except Exception as e:
            logger.error(f"{self.name}: Failed to restart - {e}")

    def is_crash_loop(self) -> bool:
        """
        Detect if sentinel is in crash loop.

        Crash loop: >5 restarts in 10 minutes

        Returns:
            True if in crash loop, False otherwise
        """
        if len(self.restart_times) < self.CRASH_LOOP_THRESHOLD:
            return False

        # Get last N restart times
        recent_restarts = self.restart_times[-self.CRASH_LOOP_THRESHOLD:]

        # Check if all within window
        oldest = recent_restarts[0]
        newest = recent_restarts[-1]

        window_seconds = (newest - oldest).total_seconds()

        return window_seconds < self.CRASH_LOOP_WINDOW
