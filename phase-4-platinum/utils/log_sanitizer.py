"""Credential-scrubbing logging filter for Phase 4 Platinum."""
import re
import logging
import os

_SECRET_PATTERNS = [
    re.compile(r'(sk-[A-Za-z0-9_-]{20,})', re.IGNORECASE),
    re.compile(r'(gsk_[A-Za-z0-9_-]{20,})', re.IGNORECASE),
    re.compile(r'(Bearer\s+[A-Za-z0-9_\-\.]{10,})', re.IGNORECASE),
    re.compile(r'(password["\s:=]+[^\s,\'"]{4,})', re.IGNORECASE),
    re.compile(r'(api[_-]?key["\s:=]+[^\s,\'"]{4,})', re.IGNORECASE),
]

_ENV_SECRETS = [
    "ANTHROPIC_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY",
    "ODOO_PASSWORD", "VAULT_SYNC_REMOTE",
]


def _scrub(text: str) -> str:
    """Replace known secret patterns with [REDACTED]."""
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    for key in _ENV_SECRETS:
        value = os.getenv(key, "")
        if value and len(value) > 4:
            text = text.replace(value, "[REDACTED]")
    return text


class _SanitizingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _scrub(str(record.msg))
        record.args = tuple(
            _scrub(str(a)) if isinstance(a, str) else a
            for a in (record.args or ())
        )
        return True


def get_sanitizing_filter() -> logging.Filter:
    """Return a logging filter that scrubs credentials from log messages."""
    return _SanitizingFilter()
