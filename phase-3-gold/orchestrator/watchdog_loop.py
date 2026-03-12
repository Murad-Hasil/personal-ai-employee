"""Watchdog loop — orchestrates all watchers and sentinels."""
import os
import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime
from .sentinel_monitor import SentinelMonitor

sys.path.append(str(Path(__file__).parent.parent))

from watchers.approval_listener import ApprovalListener
from watchers.invoice_request_watcher import start_invoice_request_watcher
from .odoo_client import OdooClient
from orchestrator.startup_validator import validate_startup
from utils.log_sanitizer import get_sanitizing_filter

logger = logging.getLogger(__name__)


def load_watchdog_state(vault_path: Path) -> dict:
    """Load watchdog state from Logs/watchdog-state.json."""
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
    """Persist sentinel health state to Logs/watchdog-state.json."""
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
            "status": "running" if monitor.is_alive() else (
                "disabled" if monitor.crash_loop_disabled else "dead"
            ),
        }
    with open(state_file, 'w') as f:
        json.dump(state, f, indent=2)


def run_watchdog_loop(vault_path: Path) -> None:
    """
    Main orchestration loop.

    Startup sequence:
    1. Register SanitizingFilter on root logger (no credentials in logs)
    2. validate_startup() — exits cleanly on any failure
    3. Start InvoiceRequestWatcher on /Needs_Action/
    4. Start ApprovalListener on /Approved/
    5. Monitor sentinels in a timed loop

    Args:
        vault_path: Path to AI_Employee_Vault
    """
    # Step 1: Credential-safe logging (must be first)
    logging.getLogger().addFilter(get_sanitizing_filter())

    check_interval = int(os.getenv("WATCHDOG_CHECK_INTERVAL", "60"))
    logger.info(f"=== Watchdog Starting (check interval: {check_interval}s) ===")

    # Step 2: Startup validation — exits on failure, writes STARTUP_ERROR.md
    validate_startup(vault_path)

    # Step 3: Invoice request watcher on /Needs_Action/
    invoice_observer = start_invoice_request_watcher(str(vault_path))
    logger.info("[STARTUP] InvoiceRequestWatcher active on /Needs_Action/")

    # Step 4: Approval listener on /Approved/
    approval_listener = ApprovalListener(vault_root=str(vault_path))
    approval_observer = approval_listener.start()
    logger.info("✓ ApprovalListener active on /Approved/")

    # Step 5: Sentinel monitors
    monitors = {
        "gmail_watcher": SentinelMonitor(
            name="gmail_watcher",
            pid_file=Path("/tmp/gmail_watcher.pid"),
            start_command=["python3", "../phase-2-silver/sentinels/gmail_watcher_sentinel.py"],
        ),
        "approval_watcher": SentinelMonitor(
            name="approval_watcher",
            pid_file=Path("/tmp/approval_watcher.pid"),
            start_command=["python3", "../phase-2-silver/sentinels/approval_watcher_sentinel.py"],
        ),
        "whatsapp_watcher": SentinelMonitor(
            name="whatsapp_watcher",
            pid_file=Path("/tmp/whatsapp_watcher.pid"),
            start_command=["uv", "run", "python", "sentinels/whatsapp_watcher.py"],
        ),
    }

    logger.info("=== All watchers initialized - entering monitoring loop ===")

    try:
        while True:
            for name, monitor in monitors.items():
                if monitor.crash_loop_disabled:
                    continue
                if monitor.is_alive():
                    logger.debug(f"{name}: healthy")
                else:
                    logger.warning(f"{name}: DEAD — restarting")
                    monitor.restart()
                    if monitor.is_crash_loop():
                        logger.critical(
                            f"{name}: CRASH LOOP — disabling auto-restart"
                        )
                        monitor.crash_loop_disabled = True

            save_watchdog_state(vault_path, monitors)
            time.sleep(check_interval)

    except KeyboardInterrupt:
        logger.info("Watchdog shutdown requested")
    except Exception as e:
        logger.error(f"Watchdog error: {e}", exc_info=True)
    finally:
        logger.info("Stopping watchers...")
        try:
            invoice_observer.stop()
            invoice_observer.join()
        except Exception:
            pass
        try:
            approval_observer.stop()
            approval_observer.join()
            approval_listener.stop()
        except Exception:
            pass
        logger.info("✓ Shutdown complete")
