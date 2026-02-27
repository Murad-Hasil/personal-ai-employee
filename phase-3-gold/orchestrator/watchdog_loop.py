"""Watchdog loop and state management."""
import os
import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime
from .sentinel_monitor import SentinelMonitor

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from watchers.approval_listener import ApprovalListener
from .odoo_client import OdooClient

logger = logging.getLogger(__name__)


def load_watchdog_state(vault_path: Path) -> dict:
    """
    Load watchdog state from watchdog-state.json.

    Returns:
        dict with sentinel states
    """
    state_file = vault_path / "Logs" / "watchdog-state.json"

    if not state_file.exists():
        return {}

    try:
        with open(state_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to load watchdog state: {e}")
        return {}


def save_watchdog_state(vault_path: Path, monitors: dict) -> None:
    """
    Save watchdog state to watchdog-state.json.

    Args:
        vault_path: Path to vault
        monitors: Dict of SentinelMonitor instances
    """
    state_file = vault_path / "Logs" / "watchdog-state.json"
    state_file.parent.mkdir(parents=True, exist_ok=True)

    state = {}

    for name, monitor in monitors.items():
        try:
            pid = int(monitor.pid_file.read_text().strip()) if monitor.pid_file.exists() else None
        except (ValueError, OSError):
            pid = None

        state[name] = {
            "pid": pid,
            "pid_file": str(monitor.pid_file),
            "last_check": datetime.now().isoformat() + "Z",
            "restart_count": monitor.restart_count,
            "last_restart": monitor.last_restart.isoformat() + "Z" if monitor.last_restart else None,
            "crash_loop_disabled": monitor.crash_loop_disabled,
            "status": "running" if monitor.is_alive() else ("disabled" if monitor.crash_loop_disabled else "dead")
        }

    with open(state_file, 'w') as f:
        json.dump(state, f, indent=2)


def validate_vault_directories(vault_path: Path) -> None:
    """
    T104: Validate required vault directories exist, create if missing.

    Args:
        vault_path: Path to vault root

    Raises:
        RuntimeError: If directory creation fails
    """
    required_dirs = [
        vault_path / "Approved",
        vault_path / "Done",
        vault_path / "Needs_Action",
        vault_path / "Pending_Approval",
        vault_path / "Logs"
    ]

    for directory in required_dirs:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"✓ Vault directory verified: {directory.name}/")
        except Exception as e:
            error_msg = f"Failed to create vault directory {directory}: {e}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)


def health_check_odoo_connection() -> bool:
    """
    T105: Test Odoo connection and verify can read invoice status.

    Returns:
        bool: True if Odoo connection successful, False otherwise
    """
    try:
        client = OdooClient()
        logger.info("Testing Odoo connection...")

        # Attempt to authenticate
        client.authenticate()
        logger.info("✓ Odoo authentication successful")

        # Try a simple query to verify read permissions
        # Search for any invoice (limit 1) just to verify connectivity
        try:
            client.execute('account.move', 'search', [('move_type', '=', 'out_invoice')], {'limit': 1})
            logger.info("✓ Odoo read permissions verified")
        except Exception as e:
            logger.warning(f"Odoo connection OK but read test failed: {e}")
            # Still return True if authentication worked

        return True

    except Exception as e:
        logger.error(f"✗ Odoo connection failed: {e}")
        logger.error("Watchdog will continue, but invoice confirmation will fail until Odoo is available")
        return False


def run_watchdog_loop(vault_path: Path) -> None:
    """
    Run watchdog monitoring loop.

    Checks sentinels every 60 seconds, restarts if dead, detects crash loops.

    Args:
        vault_path: Path to vault
    """
    check_interval = int(os.getenv("WATCHDOG_CHECK_INTERVAL", "60"))

    logger.info(f"=== Watchdog Starting (check interval: {check_interval}s) ===")

    # T104: Startup validation - verify vault directories
    logger.info("Running startup validation...")
    try:
        validate_vault_directories(vault_path)
    except RuntimeError as e:
        logger.critical(f"Vault validation failed: {e}")
        return

    # T105: Startup health check - test Odoo connection
    logger.info("Running Odoo health check...")
    odoo_healthy = health_check_odoo_connection()
    if not odoo_healthy:
        logger.warning("Odoo health check failed - continuing anyway")

    # T103: Register approval_listener
    logger.info("Initializing Odoo invoice approval listener...")
    approval_listener = ApprovalListener(vault_root=str(vault_path))
    approval_observer = approval_listener.start()
    logger.info("✓ Approval listener started - monitoring /Approved/ directory")

    # Initialize sentinel monitors
    monitors = {
        "gmail_watcher": SentinelMonitor(
            name="gmail_watcher",
            pid_file=Path("/tmp/gmail_watcher.pid"),
            start_command=["python3", "../phase-2-silver/sentinels/gmail_watcher_sentinel.py"]
        ),
        "approval_watcher": SentinelMonitor(
            name="approval_watcher",
            pid_file=Path("/tmp/approval_watcher.pid"),
            start_command=["python3", "../phase-2-silver/sentinels/approval_watcher_sentinel.py"]
        ),
        "whatsapp_watcher": SentinelMonitor(
            name="whatsapp_watcher",
            pid_file=Path("/tmp/whatsapp_watcher.pid"),
            start_command=["uv", "run", "python", "sentinels/whatsapp_watcher.py"]
        )
    }

    logger.info("=== All watchers initialized - entering monitoring loop ===")

    try:
        while True:
            for name, monitor in monitors.items():
                if monitor.crash_loop_disabled:
                    continue

                # Health check
                if monitor.is_alive():
                    logger.debug(f"{name}: healthy")
                else:
                    logger.warning(f"{name}: DEAD - restarting")
                    monitor.restart()

                    # Check for crash loop
                    if monitor.is_crash_loop():
                        logger.critical(
                            f"{name}: CRASH LOOP DETECTED "
                            f"({monitor.CRASH_LOOP_THRESHOLD} restarts in "
                            f"{monitor.CRASH_LOOP_WINDOW}s) - disabling auto-restart"
                        )
                        monitor.crash_loop_disabled = True

            # Save state
            save_watchdog_state(vault_path, monitors)

            # Sleep until next check
            time.sleep(check_interval)

    except KeyboardInterrupt:
        logger.info("Watchdog shutdown requested")
        # T106: Graceful shutdown
        logger.info("Stopping approval listener...")
        approval_observer.stop()
        approval_observer.join()
        approval_listener.stop()
        logger.info("✓ Approval listener stopped gracefully")
    except Exception as e:
        logger.error(f"Watchdog error: {e}", exc_info=True)
        # Ensure cleanup on error
        try:
            approval_observer.stop()
            approval_observer.join()
            approval_listener.stop()
        except:
            pass
