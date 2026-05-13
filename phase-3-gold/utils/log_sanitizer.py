"""
Log Sanitizer

Prevents credentials from appearing in log output.
Registers as a logging.Filter on the root logger.

Author: AI Employee (Phase 3 Gold)
"""

import os
import logging


def _build_credential_set() -> list[str]:
    """Collect credential values to scrub from logs."""
    creds = []
    for key in ("ODOO_PASSWORD", "ODOO_USER"):
        val = os.environ.get(key, "")
        if val and len(val) > 3:
            creds.append(val)
    return creds


_CREDENTIALS: list[str] = _build_credential_set()


def sanitize(msg: str) -> str:
    """Replace credential substrings in msg with '***'."""
    for cred in _CREDENTIALS:
        if cred in msg:
            msg = msg.replace(cred, "***")
    return msg


class SanitizingFilter(logging.Filter):
    """logging.Filter that scrubs credentials from every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = sanitize(str(record.msg))
        if record.args:
            try:
                record.args = tuple(
                    sanitize(str(a)) if isinstance(a, str) else a
                    for a in (record.args if isinstance(record.args, tuple) else (record.args,))
                )
            except Exception:
                pass
        return True


def get_sanitizing_filter() -> SanitizingFilter:
    """Return a configured SanitizingFilter instance."""
    return SanitizingFilter()
