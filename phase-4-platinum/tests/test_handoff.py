"""Integration test: full cloud → local handoff scenario."""
import os
from pathlib import Path
import pytest


def _write_email_action(path: Path) -> None:
    path.write_text(
        "---\ntask_type: email_triage\ndomain: cloud\nstatus: pending\n"
        "source: test@example.com\ncreated_at: 2026-03-11T00:00:00Z\n---\n\n"
        "An email from alice@example.com asking for a project status update.\n"
    )


def test_cloud_to_local_handoff(vault_dir, mock_brain, monkeypatch):
    """Full handoff: Cloud claims email → drafts reply → Local executes."""
    # Step 1: Write cloud action file
    action = vault_dir / "Needs_Action" / "email_001.md"
    _write_email_action(action)

    # Step 2: Cloud agent claims and triages
    monkeypatch.setenv("AGENT_ID", "cloud")
    monkeypatch.setenv("AGENT_DOMAIN", "cloud")
    from orchestrator.claim_manager import ClaimManager
    from orchestrator.domain_manager import DomainManager
    from skills.triage_email import triage_email

    cm_cloud = ClaimManager(vault_dir)
    dm_cloud = DomainManager()
    assert dm_cloud.is_mine(action)
    assert cm_cloud.try_claim(action)

    claimed = vault_dir / "In_Progress" / "cloud" / "email_001.md"
    triage_email(claimed, mock_brain, vault_dir)
    # Cloud's work is done — triage_email wrote the handoff to Pending_Approval/ directly
    cm_cloud.release(claimed, "done")

    # Step 3: Verify handoff file in Pending_Approval
    handoff = vault_dir / "Pending_Approval" / "email_001.md"
    assert handoff.exists(), "Cloud must write to Pending_Approval/"
    from utils.frontmatter_utils import read_frontmatter
    fm = read_frontmatter(handoff)
    assert fm.get("domain") == "local"
    assert fm.get("task_type") == "email_reply_execute"

    # Step 4: Human moves to Approved
    approved = vault_dir / "Approved" / "email_001.md"
    import shutil
    shutil.copy(handoff, approved)

    # Step 5: Local agent executes (placeholder skill)
    monkeypatch.setenv("AGENT_ID", "local")
    monkeypatch.setenv("AGENT_DOMAIN", "local")
    from importlib import reload
    import orchestrator.claim_manager as cm_mod
    reload(cm_mod)

    # Simulate local agent picking up from Approved (via Needs_Action trigger)
    trigger = vault_dir / "Needs_Action" / "email_001_execute.md"
    trigger.write_text(
        "---\ntask_type: email_reply_execute\ndomain: local\n"
        "status: pending\n---\n\nSend the approved reply.\n"
    )
    cm_local = cm_mod.ClaimManager(vault_dir)
    assert cm_local.try_claim(trigger)
    claimed_local = vault_dir / "In_Progress" / "local" / "email_001_execute.md"
    cm_local.release(claimed_local, "done")
    assert (vault_dir / "Done" / "email_001_execute.md").exists()
