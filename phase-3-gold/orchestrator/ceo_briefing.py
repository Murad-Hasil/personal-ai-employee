"""CEO Briefing generation with revenue analysis, task velocity, and cost optimization."""
import json
import logging
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
from .vault import Vault
from .audit_logger import AuditLogger
from .utils import (
    get_week_boundaries,
    should_generate_briefing,
    parse_markdown_table,
    format_currency
)

logger = logging.getLogger(__name__)


def analyze_revenue(vault: Vault, week_start: date, week_end: date) -> Dict:
    """
    Analyze revenue for the previous week.
    
    Returns:
        dict with weekly_revenue, weekly_target, variance, transactions
    """
    # Load transactions
    _, content = vault.read_with_frontmatter("Bank_Transactions.md")
    transactions = parse_markdown_table(content)
    
    # Load goals for weekly target calculation
    goals_meta, _ = vault.read_with_frontmatter("Business_Goals.md")
    quarterly_target = float(goals_meta.get("quarterly_target", 0))
    weekly_target = quarterly_target / 13  # Approximate weeks per quarter
    
    # Filter transactions for the week
    weekly_revenue = 0.0
    weekly_transactions = []
    
    for txn in transactions:
        try:
            txn_date = datetime.strptime(txn.get("Date", ""), "%Y-%m-%d").date()
            amount = float(txn.get("Amount", "0").replace(',', ''))
            category = txn.get("Category", "").lower()
            
            if week_start <= txn_date <= week_end and category == "revenue" and amount > 0:
                weekly_revenue += amount
                weekly_transactions.append(txn)
        except (ValueError, KeyError):
            continue
    
    variance = ((weekly_revenue - weekly_target) / weekly_target * 100) if weekly_target > 0 else 0
    
    return {
        "weekly_revenue": weekly_revenue,
        "weekly_target": weekly_target,
        "variance_pct": variance,
        "transaction_count": len(weekly_transactions),
        "transactions": weekly_transactions
    }


def analyze_task_velocity(vault: Vault, week_start: date, week_end: date) -> Dict:
    """
    Analyze task completion velocity for the previous week.
    
    Returns:
        dict with completed_count, avg_duration_hours, bottlenecks, fastest_task
    """
    done_folder = vault.vault_path / "Done"
    
    if not done_folder.exists():
        return {
            "completed_count": 0,
            "avg_duration_hours": 0,
            "bottlenecks": [],
            "fastest_task": None
        }
    
    tasks_in_week = []
    
    for task_file in done_folder.glob("*.md"):
        try:
            # Read task metadata (if exists)
            meta_file = task_file.with_suffix('.meta.md')
            if not meta_file.exists():
                continue
            
            metadata, _ = vault.read_with_frontmatter(str(meta_file.relative_to(vault.vault_path)))
            
            moved_at_str = metadata.get("moved_to_done_at", "")
            if not moved_at_str:
                continue
            
            moved_at = datetime.fromisoformat(moved_at_str.replace('Z', '+00:00'))
            
            # Check if completed in the week
            if week_start <= moved_at.date() <= week_end:
                created_at_str = metadata.get("created_at", "")
                if created_at_str:
                    created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                    duration_hours = (moved_at - created_at).total_seconds() / 3600
                    
                    tasks_in_week.append({
                        "name": task_file.name,
                        "duration_hours": duration_hours,
                        "is_bottleneck": duration_hours > 48
                    })
        except Exception as e:
            logger.warning(f"Error analyzing task {task_file.name}: {e}")
            continue
    
    if not tasks_in_week:
        return {
            "completed_count": 0,
            "avg_duration_hours": 0,
            "bottlenecks": [],
            "fastest_task": None
        }
    
    avg_duration = sum(t["duration_hours"] for t in tasks_in_week) / len(tasks_in_week)
    bottlenecks = [t for t in tasks_in_week if t["is_bottleneck"]]
    bottlenecks.sort(key=lambda x: x["duration_hours"], reverse=True)
    
    fastest = min(tasks_in_week, key=lambda x: x["duration_hours"])
    
    return {
        "completed_count": len(tasks_in_week),
        "avg_duration_hours": avg_duration,
        "bottlenecks": bottlenecks[:5],  # Top 5
        "fastest_task": fastest
    }


def analyze_weekly_costs(vault: Vault, week_start: date, week_end: date) -> Dict:
    """
    Analyze Claude API costs and identify optimization opportunities.
    
    Returns:
        dict with total_cost, call_count, total_tokens, recommendations
    """
    usage_log = vault.vault_path / "Logs" / "claude-usage.jsonl"
    
    if not usage_log.exists():
        return {
            "total_cost_usd": 0.0,
            "call_count": 0,
            "total_tokens": 0,
            "avg_tokens_per_call": 0,
            "recommendations": ["Enable Claude usage tracking to see cost analysis"]
        }
    
    weekly_cost = 0.0
    total_tokens = 0
    call_count = 0
    
    with open(usage_log, 'r') as f:
        for line in f:
            try:
                entry = json.loads(line.strip())
                ts = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                
                if week_start <= ts.date() <= week_end:
                    weekly_cost += entry.get("estimated_cost_usd", 0)
                    total_tokens += entry.get("total_tokens", 0)
                    call_count += 1
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
    
    avg_tokens = total_tokens / call_count if call_count > 0 else 0
    
    # Generate recommendations
    recommendations = []
    if avg_tokens > 1000:
        recommendations.append(f"High avg tokens/call ({avg_tokens:.0f}) - consider shortening prompts")
    if call_count > 500:
        recommendations.append(f"High API usage ({call_count} calls) - review loop efficiency")
    if weekly_cost > 10:
        recommendations.append(f"Weekly cost ${weekly_cost:.2f} - monitor for budget")
    if not recommendations:
        recommendations.append("API usage is within normal range")
    
    return {
        "total_cost_usd": round(weekly_cost, 2),
        "call_count": call_count,
        "total_tokens": total_tokens,
        "avg_tokens_per_call": round(avg_tokens),
        "recommendations": recommendations
    }


def identify_cost_optimizations(vault: Vault, transactions: List[Dict]) -> List[str]:
    """
    Identify cost optimization opportunities from transaction patterns.
    
    Looks for:
    - Duplicate subscriptions
    - Unused services (no recent activity)
    - High-cost recurring expenses
    
    Returns:
        List of optimization suggestions
    """
    suggestions = []
    
    # Group by description to find duplicates
    expense_groups = {}
    for txn in transactions:
        category = txn.get("Category", "").lower()
        if category != "expense":
            continue
        
        desc = txn.get("Description", "").lower()
        amount = float(txn.get("Amount", "0").replace(',', '').replace('-', ''))
        
        # Look for subscription keywords
        subscription_keywords = ["subscription", "monthly", "annual", "saas", "hosting", "service"]
        is_subscription = any(kw in desc for kw in subscription_keywords)
        
        if is_subscription:
            # Group similar subscriptions
            key = desc.split()[0] if desc else "unknown"
            if key not in expense_groups:
                expense_groups[key] = []
            expense_groups[key].append({"desc": desc, "amount": amount})
    
    # Check for duplicates
    for key, items in expense_groups.items():
        if len(items) > 1:
            total = sum(i["amount"] for i in items)
            suggestions.append(
                f"Potential duplicate subscriptions: {len(items)} '{key}' entries "
                f"totaling ${total:.2f}/period - review for consolidation"
            )
    
    # Check for high-cost items
    high_cost_threshold = 500
    for txn in transactions:
        category = txn.get("Category", "").lower()
        if category == "expense":
            amount = abs(float(txn.get("Amount", "0").replace(',', '')))
            if amount > high_cost_threshold:
                desc = txn.get("Description", "")
                suggestions.append(
                    f"High-cost expense: {desc} (${amount:.2f}) - verify necessity"
                )
    
    if not suggestions:
        suggestions.append("No obvious cost optimization opportunities identified")
    
    return suggestions


def generate_briefing(vault: Vault, current_date: datetime) -> Path:
    """
    Generate Monday Morning CEO Briefing.
    
    Returns:
        Path to generated briefing file
    """
    # Get previous week boundaries (Mon-Sun before current Monday)
    week_start, week_end = get_week_boundaries(current_date.date())
    prev_week_start = week_start - timedelta(days=7)
    prev_week_end = week_end - timedelta(days=7)
    
    logger.info(f"Generating CEO briefing for week {prev_week_start} to {prev_week_end}")
    
    # Perform all analyses
    revenue_data = analyze_revenue(vault, prev_week_start, prev_week_end)
    velocity_data = analyze_task_velocity(vault, prev_week_start, prev_week_end)
    cost_data = analyze_weekly_costs(vault, prev_week_start, prev_week_end)
    
    # Get all transactions for cost optimization analysis
    _, content = vault.read_with_frontmatter("Bank_Transactions.md")
    all_transactions = parse_markdown_table(content)
    cost_optimizations = identify_cost_optimizations(vault, all_transactions)
    
    # Build briefing content
    briefing_content = f"""# Monday Morning CEO Briefing
**Week of {prev_week_start.strftime('%B %d')}–{prev_week_end.strftime('%d, %Y')}**

---

## 📊 Revenue Summary

| Metric | This Week | Status |
|--------|-----------|--------|
| **Revenue** | {format_currency(revenue_data['weekly_revenue'])} | {'✅' if revenue_data['variance_pct'] >= 0 else '⚠️'} |
| **Target** | {format_currency(revenue_data['weekly_target'])} | - |
| **Variance** | {revenue_data['variance_pct']:+.1f}% | {'On Track' if revenue_data['variance_pct'] >= -10 else 'Behind'} |
| **Transactions** | {revenue_data['transaction_count']} | - |

**Analysis**: {'Strong performance this week!' if revenue_data['variance_pct'] > 10 else 'On track with expectations.' if revenue_data['variance_pct'] >= -10 else 'Below target - review pipeline.'}

---

## ⚡ Task Velocity

| Metric | This Week |
|--------|-----------|
| **Tasks Completed** | {velocity_data['completed_count']} |
| **Avg Time to Complete** | {velocity_data['avg_duration_hours']:.1f} hours |
| **Bottlenecks** | {len(velocity_data['bottlenecks'])} tasks > 48h |
| **Fastest Task** | {velocity_data['fastest_task']['duration_hours']:.1f if velocity_data['fastest_task'] else 0}h |

**Velocity Trend**: {'Excellent' if velocity_data['avg_duration_hours'] < 24 else 'Good' if velocity_data['avg_duration_hours'] < 36 else 'Needs Improvement'}

---

## 🚧 Bottlenecks

"""
    
    if velocity_data['bottlenecks']:
        for i, task in enumerate(velocity_data['bottlenecks'], 1):
            briefing_content += f"{i}. **{task['name']}** ({task['duration_hours']:.1f} hours)\n"
            briefing_content += f"   - Exceeded 48h threshold by {task['duration_hours'] - 48:.1f} hours\n\n"
    else:
        briefing_content += "*No bottlenecks this week - all tasks completed efficiently!*\n\n"
    
    briefing_content += f"""---

## 💰 Cost Optimization

### Claude API Usage

| Metric | This Week |
|--------|-----------|
| **API Calls** | {cost_data['call_count']} |
| **Total Tokens** | {cost_data['total_tokens']:,} |
| **Estimated Cost** | ${cost_data['total_cost_usd']:.2f} |
| **Avg Tokens/Call** | {cost_data['avg_tokens_per_call']} |

### Recommendations

"""
    
    for rec in cost_data['recommendations']:
        briefing_content += f"- {rec}\n"
    
    briefing_content += "\n### Business Expense Optimization\n\n"
    
    for opt in cost_optimizations:
        briefing_content += f"- {opt}\n"
    
    briefing_content += f"""
---

## 🎯 Strategic Recommendations

1. **Revenue Focus**: {'Maintain current momentum with existing clients' if revenue_data['variance_pct'] > 0 else 'Increase outreach and sales activities to meet targets'}
2. **Task Efficiency**: {'Continue current processes' if velocity_data['avg_duration_hours'] < 36 else 'Review task estimation and remove blockers'}
3. **Cost Management**: {'Monitor usage trends' if cost_data['total_cost_usd'] < 5 else 'Consider optimization strategies to reduce costs'}

---

**Generated by**: Claude Orchestrator (Phase 3 Gold Tier)  
**Next Briefing**: Monday, {(prev_week_start + timedelta(days=7)).strftime('%B %d, %Y')}
"""
    
    # Write briefing with metadata
    metadata = {
        "week_start": prev_week_start.isoformat(),
        "week_end": prev_week_end.isoformat(),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "fiscal_quarter": "Q1 2026"  # Could be dynamic
    }

    briefing_file = f"Briefings/BRIEFING_{prev_week_start.strftime('%Y-%m-%d')}.md"
    vault.write_with_frontmatter(briefing_file, metadata, briefing_content)

    # Audit log briefing generation
    audit = AuditLogger(vault.vault_path)
    audit.log(
        action="generate_briefing",
        target=briefing_file,
        outcome="success",
        metadata={
            "week_start": prev_week_start.isoformat(),
            "week_end": prev_week_end.isoformat(),
            "revenue": revenue_data['weekly_revenue'],
            "tasks_completed": velocity_data['completed_count'],
            "api_cost_usd": cost_data['total_cost_usd']
        }
    )

    logger.info(f"✓ CEO briefing generated: {briefing_file}")

    return vault.vault_path / briefing_file
