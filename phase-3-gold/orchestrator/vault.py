"""Vault utilities for reading/writing Markdown files with YAML front-matter."""
import os
from pathlib import Path
from typing import Any, Dict, Optional
import frontmatter
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Vault:
    """Helper class for vault operations."""
    
    def __init__(self, vault_path: Optional[str] = None):
        """Initialize vault with path from env var or parameter."""
        self.vault_path = Path(vault_path or os.getenv("VAULT_PATH", "AI_Employee_Vault"))
        if not self.vault_path.exists():
            raise ValueError(f"Vault path does not exist: {self.vault_path}")
    
    def read_with_frontmatter(self, file_path: str) -> tuple[Dict[str, Any], str]:
        """
        Read a Markdown file and extract YAML front-matter and body.
        
        Returns:
            tuple: (metadata dict, content string)
        """
        full_path = self.vault_path / file_path if not Path(file_path).is_absolute() else Path(file_path)
        
        if not full_path.exists():
            return {}, ""
        
        with open(full_path, 'r', encoding='utf-8') as f:
            post = frontmatter.load(f)
            return dict(post.metadata), post.content
    
    def write_with_frontmatter(self, file_path: str, metadata: Dict[str, Any], content: str) -> None:
        """
        Write a Markdown file with YAML front-matter and body.
        
        Args:
            file_path: Relative path within vault or absolute path
            metadata: Dict of YAML front-matter fields
            content: Markdown body content
        """
        full_path = self.vault_path / file_path if not Path(file_path).is_absolute() else Path(file_path)
        
        # Ensure directory exists
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        post = frontmatter.Post(content, **metadata)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(frontmatter.dumps(post))
    
    def read_file(self, file_path: str) -> str:
        """Read a file from the vault."""
        full_path = self.vault_path / file_path if not Path(file_path).is_absolute() else Path(file_path)
        
        if not full_path.exists():
            return ""
        
        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def write_file(self, file_path: str, content: str) -> None:
        """Write content to a file in the vault."""
        full_path = self.vault_path / file_path if not Path(file_path).is_absolute() else Path(file_path)
        
        # Ensure directory exists
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def file_exists(self, file_path: str) -> bool:
        """Check if a file exists in the vault."""
        full_path = self.vault_path / file_path if not Path(file_path).is_absolute() else Path(file_path)
        return full_path.exists()
    
    def list_files(self, directory: str, pattern: str = "*") -> list[Path]:
        """List files in a vault directory matching a pattern."""
        dir_path = self.vault_path / directory if not Path(directory).is_absolute() else Path(directory)
        
        if not dir_path.exists():
            return []
        
        return list(dir_path.glob(pattern))
