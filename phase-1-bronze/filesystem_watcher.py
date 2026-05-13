"""filesystem_watcher.py — entry point to start the File System Sentinel.

Monitors DROP_FOLDER_PATH for new files and routes them to the Obsidian vault.

Usage:
    uv run python filesystem_watcher.py

Stop:
    Ctrl-C  or  kill -SIGTERM <pid>
"""
from sentinels.file_system_sentinel import main

if __name__ == "__main__":
    main()
