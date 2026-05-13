"""Top-level entry point — avoids circular import when running orchestrator.py directly.

Usage:
    uv run python run_orchestrator.py
    DRY_RUN=true uv run python run_orchestrator.py
"""
from orchestrator.orchestrator import run

if __name__ == "__main__":
    run()
