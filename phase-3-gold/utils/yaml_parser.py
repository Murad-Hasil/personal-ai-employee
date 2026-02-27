#!/usr/bin/env python3
"""
YAML Parser - Metadata Extraction from Approval Files

Extracts Odoo Invoice ID, Task ID, and other metadata from YAML front-matter
in invoice approval request files.

File format:
```
---
type: invoice_approval
odoo_invoice_id: 42
task_id: "TASK-123"
client_name: "Acme Corp"
amount: 1200.00
odoo_invoice_url: "http://localhost:8069/..."
---
# Markdown content
```
"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


class YAMLParsingError(Exception):
    """Raised when YAML front-matter parsing fails"""
    pass


class ValidationError(Exception):
    """Raised when required fields are missing or invalid"""
    pass


def parse_approval_file(file_path: str | Path) -> Tuple[Dict[str, Any], str]:
    """
    Parse approval file and extract YAML front-matter and markdown body.

    T059: Implement parse_approval_file() - read file content, split front-matter
          from markdown body using '---' delimiters

    Args:
        file_path: Path to the approval file

    Returns:
        Tuple of (metadata dict, markdown body)

    Raises:
        YAMLParsingError: If file format is invalid or parsing fails
        FileNotFoundError: If file does not exist
    """
    file_path = Path(file_path)

    try:
        # Read file content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # T059: Split front-matter from markdown body using '---' delimiters
        parts = content.split('---', 2)

        # Validate structure
        if len(parts) < 3:
            raise YAMLParsingError(
                f"Invalid file format - expected YAML front-matter delimited by '---': {file_path.name}"
            )

        # Extract components
        yaml_block = parts[1].strip()
        markdown_body = parts[2].strip()

        # Parse YAML block
        metadata = extract_metadata(yaml_block, file_path.name)

        logger.debug(f"Successfully parsed approval file: {file_path.name}")
        return metadata, markdown_body

    except FileNotFoundError:
        logger.error(f"Approval file not found: {file_path}")
        raise

    except yaml.YAMLError as e:
        # T064: Catch YAML parsing errors
        error_msg = f"YAML parsing failed for {file_path.name}: {str(e)}"
        logger.error(error_msg)
        raise YAMLParsingError(error_msg) from e

    except Exception as e:
        # T064: Catch malformed front-matter, missing delimiters
        error_msg = f"Failed to parse approval file {file_path.name}: {str(e)}"
        logger.error(error_msg)
        raise YAMLParsingError(error_msg) from e


def extract_metadata(yaml_content: str, filename: str = "unknown") -> Dict[str, Any]:
    """
    Parse YAML block and return dict with all front-matter fields.

    T060: Implement extract_metadata() - parse YAML block with pyyaml,
          return dict with all front-matter fields

    T061: Add validation - verify required fields present
          (odoo_invoice_id, task_id, client_name, amount, odoo_invoice_url)

    Args:
        yaml_content: YAML string content
        filename: Filename for error messages

    Returns:
        Dictionary with parsed metadata

    Raises:
        YAMLParsingError: If YAML is malformed
        ValidationError: If required fields are missing
    """
    try:
        # T060: Parse YAML block with pyyaml
        metadata = yaml.safe_load(yaml_content)

        if not isinstance(metadata, dict):
            raise YAMLParsingError(f"Invalid YAML structure - expected dict, got {type(metadata)}")

        # T061: Verify required fields present
        required_fields = [
            'odoo_invoice_id',
            'task_id',
            'client_name',
            'amount',
            'odoo_invoice_url'
        ]

        missing_fields = [field for field in required_fields if field not in metadata]

        if missing_fields:
            raise ValidationError(
                f"Missing required fields in {filename}: {', '.join(missing_fields)}"
            )

        logger.debug(f"Metadata extracted - invoice_id: {metadata.get('odoo_invoice_id')}")
        return metadata

    except yaml.YAMLError as e:
        raise YAMLParsingError(f"YAML parsing error in {filename}: {str(e)}") from e


def get_odoo_invoice_id(metadata: Dict[str, Any]) -> int:
    """
    Extract and validate odoo_invoice_id field (must be positive integer).

    T062: Implement get_odoo_invoice_id() - extract and validate odoo_invoice_id
          field (must be positive integer)

    Args:
        metadata: Parsed metadata dictionary

    Returns:
        Odoo invoice ID as integer

    Raises:
        ValidationError: If invoice_id is invalid or missing
    """
    invoice_id = metadata.get('odoo_invoice_id')

    if invoice_id is None:
        raise ValidationError("odoo_invoice_id field is missing")

    try:
        invoice_id = int(invoice_id)
    except (ValueError, TypeError) as e:
        raise ValidationError(f"odoo_invoice_id must be an integer, got: {invoice_id}") from e

    # T062: Validate positive integer
    if invoice_id <= 0:
        raise ValidationError(f"odoo_invoice_id must be positive, got: {invoice_id}")

    return invoice_id


def get_task_id(metadata: Dict[str, Any]) -> str:
    """
    Extract task_id field from YAML (links vault task to Odoo invoice).

    T063: Implement get_task_id() - extract task_id field from YAML
          (links vault task to Odoo invoice)

    Args:
        metadata: Parsed metadata dictionary

    Returns:
        Task ID as string

    Raises:
        ValidationError: If task_id is invalid or missing
    """
    task_id = metadata.get('task_id')

    if task_id is None:
        raise ValidationError("task_id field is missing")

    # Convert to string and validate non-empty
    task_id_str = str(task_id).strip()

    if not task_id_str:
        raise ValidationError("task_id cannot be empty")

    return task_id_str


def parse_approval_file_safe(file_path: str | Path) -> Dict[str, Any]:
    """
    Parse approval file with error handling, return structured error dict on failure.

    T064: Add error handling in parse_approval_file() - catch YAML parsing errors,
          malformed front-matter, missing delimiters, return structured error dict

    Args:
        file_path: Path to the approval file

    Returns:
        Dictionary with either:
        - success: {status: 'success', metadata: {...}, body: "..."}
        - failure: {status: 'error', error_type: "...", error_message: "...", file_path: "..."}
    """
    try:
        metadata, body = parse_approval_file(file_path)

        # Validate invoice_id and task_id
        invoice_id = get_odoo_invoice_id(metadata)
        task_id = get_task_id(metadata)

        return {
            'status': 'success',
            'metadata': metadata,
            'body': body,
            'odoo_invoice_id': invoice_id,
            'task_id': task_id,
            'file_path': str(file_path)
        }

    except FileNotFoundError:
        return {
            'status': 'error',
            'error_type': 'file_not_found',
            'error_message': f"File not found: {file_path}",
            'file_path': str(file_path)
        }

    except YAMLParsingError as e:
        return {
            'status': 'error',
            'error_type': 'yaml_parsing_error',
            'error_message': str(e),
            'file_path': str(file_path)
        }

    except ValidationError as e:
        return {
            'status': 'error',
            'error_type': 'validation_error',
            'error_message': str(e),
            'file_path': str(file_path)
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_type': 'unknown_error',
            'error_message': f"Unexpected error: {str(e)}",
            'file_path': str(file_path)
        }


if __name__ == "__main__":
    # Test harness
    import sys

    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        result = parse_approval_file_safe(test_file)

        print(f"Parse result: {result['status']}")
        if result['status'] == 'success':
            print(f"Invoice ID: {result['odoo_invoice_id']}")
            print(f"Task ID: {result['task_id']}")
            print(f"Client: {result['metadata'].get('client_name')}")
        else:
            print(f"Error: {result['error_message']}")
    else:
        print("Usage: python yaml_parser.py <approval_file.md>")
