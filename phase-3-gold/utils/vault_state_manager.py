#!/usr/bin/env python3
"""
Vault State Manager - File Operations for Invoice Approval Workflow

Manages vault file operations including:
- Moving files from /Approved/ to /Done/
- Appending invoice confirmation details to markdown files
- Updating YAML front-matter with confirmation metadata
- Atomic file writes to prevent corruption

All operations use atomic write patterns (temp file + rename).
"""

import os
import shutil
import yaml
import tempfile
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class VaultStateError(Exception):
    """Base exception for vault state management errors"""
    pass


def move_to_done(file_path: str | Path, vault_root: Optional[str] = None) -> Path:
    """
    Move file from /Approved/ to /Done/ preserving filename.

    T072: Implement move_to_done() in vault_state_manager.py -
          move file from AI_Employee_Vault/Approved/ to AI_Employee_Vault/Done/
          preserving filename

    Args:
        file_path: Path to file in /Approved/ directory
        vault_root: Root vault directory (defaults to AI_Employee_Vault)

    Returns:
        Path to file in /Done/ directory

    Raises:
        VaultStateError: If move operation fails
        FileNotFoundError: If source file doesn't exist
    """
    file_path = Path(file_path)

    if vault_root is None:
        vault_root = os.path.join(os.getcwd(), "AI_Employee_Vault")

    vault_root = Path(vault_root)

    # Verify source file exists
    if not file_path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    # Construct destination path
    done_dir = vault_root / "Done"
    done_dir.mkdir(parents=True, exist_ok=True)

    destination = done_dir / file_path.name

    try:
        # T072: Move file preserving filename
        shutil.move(str(file_path), str(destination))
        logger.info(f"File moved: {file_path.name} → /Done/")
        return destination

    except Exception as e:
        error_msg = f"Failed to move file to /Done/: {e}"
        logger.error(error_msg)
        raise VaultStateError(error_msg) from e


def append_invoice_number(
    file_content: str,
    invoice_number: str,
    confirmed_at: str
) -> str:
    """
    Append confirmation section to markdown body.

    T073: Implement append_invoice_number() - read file content, append
          "\\n\\n## Confirmation\\n\\n**Odoo Invoice Number**: INV/2026/0002\\n**Confirmed At**: {ISO_timestamp}"

    Args:
        file_content: Current markdown body content
        invoice_number: Odoo invoice number (e.g., "INV/2026/0002")
        confirmed_at: ISO timestamp of confirmation

    Returns:
        Updated markdown content with confirmation section appended
    """
    # T073: Append confirmation section
    confirmation_section = f"""

## Confirmation

**Odoo Invoice Number**: {invoice_number}
**Confirmed At**: {confirmed_at}
**Status**: Posted in Odoo

This invoice has been successfully confirmed and is now officially recorded in the accounting system.
"""

    updated_content = file_content.strip() + confirmation_section

    logger.debug(f"Appended invoice number {invoice_number} to file content")
    return updated_content


def update_yaml_metadata(
    metadata: Dict[str, Any],
    confirmed_at: str,
    invoice_number: str,
    odoo_invoice_status: str = "posted"
) -> Dict[str, Any]:
    """
    Update YAML front-matter fields with confirmation data.

    T074: Implement update_yaml_metadata() - update YAML front-matter fields
          (confirmed_at, odoo_invoice_status='posted', approval_status='confirmed')

    Args:
        metadata: Original metadata dictionary
        confirmed_at: ISO timestamp of confirmation
        invoice_number: Odoo invoice number
        odoo_invoice_status: Invoice status in Odoo (default: 'posted')

    Returns:
        Updated metadata dictionary
    """
    # Create a copy to avoid mutating original
    updated = metadata.copy()

    # T074: Update confirmation fields
    updated['confirmed_at'] = confirmed_at
    updated['odoo_invoice_status'] = odoo_invoice_status
    updated['approval_status'] = 'confirmed'
    updated['invoice_number'] = invoice_number

    logger.debug(f"Updated YAML metadata with confirmation details for invoice {invoice_number}")
    return updated


def write_updated_file(
    file_path: str | Path,
    metadata: Dict[str, Any],
    body: str
) -> None:
    """
    Reconstruct file with updated YAML + markdown body, write to /Done/ directory.

    T075: Implement write_updated_file() - reconstruct file with updated YAML +
          updated markdown body, write to /Done/ directory

    T076: Add atomic file write logic - write to temporary file first, then rename
          (prevents corruption on crash)

    Args:
        file_path: Target file path in /Done/ directory
        metadata: Updated YAML front-matter dictionary
        body: Updated markdown body content

    Raises:
        VaultStateError: If write operation fails
    """
    file_path = Path(file_path)

    try:
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Reconstruct file content with YAML front-matter
        yaml_content = yaml.dump(metadata, default_flow_style=False, sort_keys=False)

        full_content = f"""---
{yaml_content.strip()}
---

{body.strip()}
"""

        # T076: Atomic write - write to temp file first, then rename
        temp_fd, temp_path = tempfile.mkstemp(
            dir=str(file_path.parent),
            prefix=f".{file_path.name}",
            suffix=".tmp"
        )

        try:
            # Write to temporary file
            with os.fdopen(temp_fd, 'w', encoding='utf-8') as f:
                f.write(full_content)
                f.flush()
                os.fsync(f.fileno())  # Force write to disk

            # Atomic rename
            os.replace(temp_path, str(file_path))

            logger.info(f"File written atomically: {file_path.name}")

        except Exception as e:
            # Clean up temp file on error
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise

    except Exception as e:
        error_msg = f"Failed to write updated file {file_path.name}: {e}"
        logger.error(error_msg)
        raise VaultStateError(error_msg) from e


def update_approval_file_with_confirmation(
    approved_file_path: str | Path,
    invoice_number: str,
    confirmed_at: Optional[str] = None,
    vault_root: Optional[str] = None
) -> Path:
    """
    Complete workflow: move file to /Done/, append invoice number, update YAML.

    Combines T072-T076 into single high-level operation.

    Args:
        approved_file_path: Path to file in /Approved/ directory
        invoice_number: Odoo invoice number (e.g., "INV/2026/0002")
        confirmed_at: ISO timestamp (defaults to current UTC time)
        vault_root: Root vault directory (optional)

    Returns:
        Path to updated file in /Done/ directory

    Raises:
        VaultStateError: If any operation fails
    """
    if confirmed_at is None:
        confirmed_at = datetime.utcnow().isoformat() + "Z"

    approved_file_path = Path(approved_file_path)

    try:
        # Read original file
        with open(approved_file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse YAML front-matter and body
        parts = content.split('---', 2)
        if len(parts) < 3:
            raise VaultStateError(f"Invalid file format - missing YAML front-matter: {approved_file_path.name}")

        yaml_block = parts[1].strip()
        original_body = parts[2].strip()

        # Parse metadata
        metadata = yaml.safe_load(yaml_block)

        # Update metadata (T074)
        updated_metadata = update_yaml_metadata(
            metadata=metadata,
            confirmed_at=confirmed_at,
            invoice_number=invoice_number,
            odoo_invoice_status="posted"
        )

        # Append invoice number to body (T073)
        updated_body = append_invoice_number(
            file_content=original_body,
            invoice_number=invoice_number,
            confirmed_at=confirmed_at
        )

        # Move to /Done/ (T072)
        done_file_path = move_to_done(approved_file_path, vault_root)

        # Write updated file atomically (T075-T076)
        write_updated_file(
            file_path=done_file_path,
            metadata=updated_metadata,
            body=updated_body
        )

        logger.info(
            f"Approval file updated successfully: {approved_file_path.name} → "
            f"{done_file_path} (invoice: {invoice_number})"
        )

        return done_file_path

    except Exception as e:
        error_msg = f"Failed to update approval file with confirmation: {e}"
        logger.error(error_msg)
        raise VaultStateError(error_msg) from e


if __name__ == "__main__":
    # Test harness
    import sys

    if len(sys.argv) > 2:
        test_file = sys.argv[1]
        invoice_num = sys.argv[2]

        logging.basicConfig(level=logging.INFO)

        try:
            result = update_approval_file_with_confirmation(
                approved_file_path=test_file,
                invoice_number=invoice_num
            )
            print(f"Success! File updated: {result}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        print("Usage: python vault_state_manager.py <approved_file_path> <invoice_number>")
