"""Tests for vault sync gitignore enforcement."""
import subprocess
from pathlib import Path


def test_gitignore_blocks_env_file(tmp_path):
    """Verify .env is not staged after git add -A with .gitignore in place."""
    gitignore = Path(__file__).parent.parent / "sync" / ".gitignore.vault"

    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=tmp_path,
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path,
                   check=True, capture_output=True)

    (tmp_path / ".gitignore").write_text(gitignore.read_text())
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=secret")
    (tmp_path / "task.md").write_text("# Task\n\ntest")

    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True,
                   capture_output=True)

    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=tmp_path, capture_output=True, text=True, check=True
    )
    staged = result.stdout.strip().splitlines()

    assert ".env" not in staged, f".env must not be staged; staged: {staged}"
    assert "task.md" in staged, f"task.md must be staged; staged: {staged}"
