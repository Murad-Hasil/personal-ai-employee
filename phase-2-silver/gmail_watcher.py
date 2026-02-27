"""gmail_watcher.py — entry point to start the Gmail Watcher Sentinel.

Monitors Gmail for Important+Unread emails and routes them to the vault.

Usage:
    uv run python gmail_watcher.py

Stop:
    Ctrl-C  or  kill -SIGTERM <pid>
"""
from sentinels.gmail_watcher_sentinel import main

if __name__ == "__main__":
    main()
