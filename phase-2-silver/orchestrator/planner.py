"""planner.py — Planning Agent Skill (Phase 2).

Calls Claude with a planning system prompt to generate a structured plan
for every task in /Needs_Action. Writes PLAN_{task}.md to /Plans/ atomically.

Usage (in orchestrator loop):
    plan = planner.generate_plan(task_content, task.name, vault)
"""
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

_LOW_CONFIDENCE_FALLBACK = {
    "task_summary": "Could not parse plan — manual review required.",
    "steps": ["Review task manually"],
    "sensitive_actions": [],
    "confidence": "low",
    "requires_hitl": False,
}


def load_planner_prompt() -> str:
    return (Path(__file__).parent / "prompts" / "planner.md").read_text(encoding="utf-8")


def _build_plan_markdown(task_name: str, plan: dict) -> str:
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    steps_md = "\n".join(f"{i+1}. {s}" for i, s in enumerate(plan.get("steps", [])))
    sensitive_md = "\n".join(f"- {s}" for s in plan.get("sensitive_actions", [])) or "None"
    return (
        f"---\ntask_file: {task_name}\nplanned_at: {ts}\n"
        f"confidence: {plan.get('confidence', 'low')}\n"
        f"requires_hitl: {'true' if plan.get('requires_hitl') else 'false'}\nstatus: draft\n---\n\n"
        f"## Task Summary\n\n{plan.get('task_summary', '')}\n\n"
        f"## Proposed Steps\n\n{steps_md}\n\n"
        f"## Sensitive Actions\n\n{sensitive_md}\n\n"
        f"## Confidence: {plan.get('confidence', 'low')}\n"
    )


def generate_plan(task_content: str, task_name: str, vault) -> dict:
    """Call Claude planner, write PLAN_{task_name} to /Plans/, return plan dict."""
    client = anthropic.Anthropic()
    try:
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=1024,
            system=load_planner_prompt(),
            messages=[{"role": "user", "content": task_content}],
        )
        raw = response.content[0].text.strip()
        plan = json.loads(raw)
    except json.JSONDecodeError as exc:
        vault.log("orchestrator", "plan", task_name, f"malformed plan JSON: {exc}", "WARN")
        plan = _LOW_CONFIDENCE_FALLBACK
    except Exception as exc:  # noqa: BLE001
        vault.log("orchestrator", "plan", task_name, f"planner error: {exc}", "ERROR")
        raise

    plan_md = _build_plan_markdown(task_name, plan)
    vault.write_plan(f"PLAN_{task_name}", plan_md)
    vault.log("orchestrator", "plan", task_name,
              f"plan written: confidence={plan.get('confidence')}, requires_hitl={plan.get('requires_hitl')}")
    return plan
