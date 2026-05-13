"""Audit logging and Claude API usage tracking."""
import json
import os
from datetime import datetime
from pathlib import Path
from functools import wraps
from typing import Any, Dict, Optional, Callable
from dotenv import load_dotenv

load_dotenv()


class AuditLogger:
    """JSON Lines audit logger for external actions."""
    
    # Rotation threshold: 100MB
    ROTATION_THRESHOLD_MB = 100
    MAX_ARCHIVES = 10
    
    def __init__(self, vault_path: Path):
        """Initialize audit logger with vault path."""
        self.vault_path = Path(vault_path)
        self.log_file = self.vault_path / "Logs" / "audit.jsonl"
        self.enabled = os.getenv("AUDIT_ENABLED", "true").lower() == "true"
        
        # Ensure log directory exists
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log(
        self,
        action: str,
        target: str,
        outcome: str,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log an audit entry to audit.jsonl.
        
        Args:
            action: Action type (send_email, odoo_journal_entry, complete_task, etc.)
            target: Resource acted upon (email address, file path, record ID)
            outcome: "success" | "failed" | "pending"
            error: Optional error message (null if success)
            metadata: Optional dict with action-specific details
        """
        if not self.enabled:
            return
        
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": action,
            "actor": "claude-orchestrator",
            "target": target,
            "outcome": outcome,
            "error": error,
            "metadata": metadata or {}
        }
        
        # Rotate if needed before writing
        self.rotate_if_needed()
        
        # Append entry
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    
    def rotate_if_needed(self) -> None:
        """Rotate audit.jsonl if it exceeds 100MB threshold."""
        if not self.log_file.exists():
            return
        
        size_mb = self.log_file.stat().st_size / (1024 * 1024)
        
        if size_mb < self.ROTATION_THRESHOLD_MB:
            return
        
        # Rotate: audit.jsonl → audit.jsonl.1, audit.jsonl.1 → audit.jsonl.2, etc.
        for i in range(self.MAX_ARCHIVES - 1, 0, -1):
            old_file = self.vault_path / "Logs" / f"audit.jsonl.{i}"
            new_file = self.vault_path / "Logs" / f"audit.jsonl.{i + 1}"
            
            if old_file.exists():
                if i == self.MAX_ARCHIVES - 1:
                    # Delete oldest archive
                    old_file.unlink()
                else:
                    old_file.rename(new_file)
        
        # Move current log to .1
        archive_file = self.vault_path / "Logs" / "audit.jsonl.1"
        self.log_file.rename(archive_file)
        
        # Create new log file and log rotation event
        self.log_file.touch()
        self.log(
            action="log_rotation",
            target="audit.jsonl",
            outcome="success",
            metadata={"rotated_size_mb": round(size_mb, 2)}
        )


def track_claude_usage(vault_path: Path) -> Callable:
    """
    Decorator to track Claude API token usage.
    
    Usage:
        @track_claude_usage(vault_path)
        def call_claude(...):
            response = client.messages.create(...)
            return response
    
    Args:
        vault_path: Path to the Obsidian vault
    
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            response = func(*args, **kwargs)
            
            # Extract usage from response
            if hasattr(response, 'usage') and hasattr(response, 'model'):
                usage_log = Path(vault_path) / "Logs" / "claude-usage.jsonl"
                usage_log.parent.mkdir(parents=True, exist_ok=True)
                
                # Calculate cost (Sonnet 4.5 pricing)
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens
                
                # Pricing: $3/M input, $15/M output
                input_cost = (input_tokens / 1_000_000) * 3.00
                output_cost = (output_tokens / 1_000_000) * 15.00
                estimated_cost = input_cost + output_cost
                
                usage_entry = {
                    "timestamp": datetime.utcnow().isoformat() + "Z",
                    "model": response.model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": input_tokens + output_tokens,
                    "estimated_cost_usd": round(estimated_cost, 4)
                }
                
                with open(usage_log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(usage_entry) + "\n")
            
            return response
        
        return wrapper
    return decorator
