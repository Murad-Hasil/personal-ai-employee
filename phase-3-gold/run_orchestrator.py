#!/usr/bin/env python3
"""
Phase 3 Gold Tier - Enhanced Orchestrator Entry Point

This orchestrator extends Phase 2's 7-step Ralph Wiggum loop with:
- Business intelligence (revenue tracking)
- CEO briefing generation
- Enhanced file-movement completion strategy
- Odoo accounting sync (optional)
- Structured audit logging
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

from orchestrator.vault import Vault
from orchestrator.business_intelligence import (
    load_business_goals,
    load_transactions,
    update_dashboard_revenue
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main orchestrator loop - Phase 3 enhanced version."""
    logger.info("=== Phase 3 Gold Tier Orchestrator Starting ===")
    
    try:
        # Initialize vault
        vault_path = os.getenv("VAULT_PATH", "AI_Employee_Vault")
        vault = Vault(vault_path)
        logger.info(f"Vault initialized: {vault.vault_path}")
        
        # STEP 1: Business Intelligence Update
        logger.info("Step 1: Loading business goals and transactions")
        goals = load_business_goals(vault)
        transactions = load_transactions(vault)
        
        logger.info(f"Loaded {len(transactions)} transactions")
        logger.info(f"Quarterly target: ${goals.get('quarterly_target', 0):,.2f}")
        logger.info(f"Annual target: ${goals.get('annual_target', 0):,.2f}")
        
        # STEP 2: Update Dashboard with Revenue Tracking
        logger.info("Step 2: Updating Dashboard with revenue tracking")
        update_dashboard_revenue(vault, goals, transactions)
        logger.info("✓ Dashboard updated with revenue status")
        
        # STEP 3: Check if CEO Briefing should be generated
        from datetime import datetime
        from orchestrator.utils import should_generate_briefing
        from orchestrator.ceo_briefing import generate_briefing

        current_datetime = datetime.now()
        if should_generate_briefing(current_datetime, vault.vault_path):
            logger.info("Monday 8 AM detected - generating CEO briefing")
            briefing_file = generate_briefing(vault, current_datetime)
            logger.info(f"✓ CEO briefing generated: {briefing_file}")
        
        # STEP 4: Run Enhanced Loop for tasks in /Needs_Action
        from orchestrator.enhanced_loop import run_enhanced_loop

        needs_action_tasks = vault.list_files("Needs_Action", "*.md")
        logger.info(f"Found {len(needs_action_tasks)} tasks in /Needs_Action")

        if needs_action_tasks:
            logger.info("Starting enhanced loop with file-movement completion strategy")
            run_enhanced_loop(vault)
        
        # STEP 5: Odoo Sync (if enabled)
        # (Odoo integration implemented in Phase 7 - US3)
        odoo_enabled = os.getenv("ODOO_ENABLED", "false").lower() == "true"
        if odoo_enabled:
            logger.info("Odoo sync would happen here")
            # Odoo sync implemented in Phase 7
        
        logger.info("=== Phase 3 Orchestrator Cycle Complete ===")
        
    except Exception as e:
        logger.error(f"Orchestrator error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
