"""run_orchestrator.py — top-level entry point for Phase 2 orchestrator.

Avoids circular import: 'orchestrator/' package vs orchestrator.py file.

Run:
    uv run python run_orchestrator.py
Dry-run:
    DRY_RUN=true uv run python run_orchestrator.py
"""
from orchestrator.orchestrator import run

if __name__ == "__main__":
    run()
