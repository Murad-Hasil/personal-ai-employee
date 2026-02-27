#!/usr/bin/env python3
"""
Watchdog process for monitoring and auto-restarting sentinels.

This module has been refactored to comply with the 200-line constitution limit.
The functionality is now split across:
- orchestrator/sentinel_monitor.py: SentinelMonitor class
- orchestrator/watchdog_loop.py: Main watchdog loop and state management

This file serves as the main entry point for the watchdog process.
"""
import os
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add phase-3-gold to path
sys.path.insert(0, str(Path(__file__).parent))

from orchestrator.watchdog_loop import run_watchdog_loop

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("watchdog.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point for watchdog."""
    vault_path = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))

    if not vault_path.exists():
        logger.error(f"Vault path does not exist: {vault_path}")
        sys.exit(1)

    run_watchdog_loop(vault_path)


if __name__ == "__main__":
    main()
