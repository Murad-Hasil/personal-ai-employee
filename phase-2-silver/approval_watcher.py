"""approval_watcher.py — entry point to start the Approval Watcher Sentinel.

Monitors /Approved/ and /Rejected/ for human file move decisions.

Usage:
    uv run python approval_watcher.py

Stop:
    Ctrl-C  or  kill -SIGTERM <pid>
"""
from sentinels.approval_watcher_sentinel import main

if __name__ == "__main__":
    main()
