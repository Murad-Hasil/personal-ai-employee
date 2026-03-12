"""Tests for ClaimManager — claim, release, reclaim, heartbeat."""
import os
import time
from pathlib import Path
import pytest


def _write_action_file(path: Path, domain: str = "local") -> None:
    path.write_text(
        f"---\ntask_type: email_triage\ndomain: {domain}\nstatus: pending\n---\n\nTest\n"
    )


def test_try_claim_succeeds(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    monkeypatch.setenv("AGENT_DOMAIN", "local")
    from orchestrator.claim_manager import ClaimManager
    cm = ClaimManager(vault_dir)
    f = vault_dir / "Needs_Action" / "task001.md"
    _write_action_file(f)
    assert cm.try_claim(f) is True
    assert (vault_dir / "In_Progress" / "local" / "task001.md").exists()


def test_try_claim_second_returns_false(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    from orchestrator.claim_manager import ClaimManager
    cm1 = ClaimManager(vault_dir)
    cm2 = ClaimManager(vault_dir)
    f = vault_dir / "Needs_Action" / "task002.md"
    _write_action_file(f)
    assert cm1.try_claim(f) is True
    assert cm2.try_claim(f) is False


def test_release_done_moves_to_done(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    from orchestrator.claim_manager import ClaimManager
    cm = ClaimManager(vault_dir)
    f = vault_dir / "Needs_Action" / "task003.md"
    _write_action_file(f)
    cm.try_claim(f)
    claimed = vault_dir / "In_Progress" / "local" / "task003.md"
    cm.release(claimed, "done")
    assert (vault_dir / "Done" / "task003.md").exists()


def test_release_pending_approval(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    from orchestrator.claim_manager import ClaimManager
    cm = ClaimManager(vault_dir)
    f = vault_dir / "Needs_Action" / "task004.md"
    _write_action_file(f)
    cm.try_claim(f)
    claimed = vault_dir / "In_Progress" / "local" / "task004.md"
    cm.release(claimed, "pending_approval")
    assert (vault_dir / "Pending_Approval" / "task004.md").exists()


def test_heartbeat_file_written(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    monkeypatch.setenv("HEARTBEAT_INTERVAL", "1")
    from orchestrator.claim_manager import ClaimManager
    cm = ClaimManager(vault_dir)
    f = vault_dir / "Needs_Action" / "task005.md"
    _write_action_file(f)
    cm.try_claim(f)
    time.sleep(1.5)
    hb = vault_dir / "In_Progress" / "local" / ".heartbeat"
    assert hb.exists()
    claimed = vault_dir / "In_Progress" / "local" / "task005.md"
    cm.release(claimed, "done")


def test_reclaim_stale(vault_dir, monkeypatch):
    monkeypatch.setenv("AGENT_ID", "local")
    monkeypatch.setenv("CLAIM_TTL_MINUTES", "0")
    from orchestrator.claim_manager import ClaimManager
    cm = ClaimManager(vault_dir)
    # Place file directly in In_Progress (simulating crashed agent)
    stale = vault_dir / "In_Progress" / "local" / "stale001.md"
    _write_action_file(stale)
    time.sleep(1)
    reclaimed = cm.reclaim_stale(vault_dir)
    assert any("stale001.md" in str(p) for p in reclaimed)
    assert (vault_dir / "Needs_Action" / "stale001.md").exists()
