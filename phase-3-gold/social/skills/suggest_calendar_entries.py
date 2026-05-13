"""
Suggest Social Calendar Entries - Auto-draft social posts from CEO Briefings

This skill enables autonomous drafting of social media posts based on
milestones and achievements extracted from CEO Briefing documents.

The skill:
1. Monitors /AI_Employee_Vault/Briefings/ for new CEO Briefing files
2. Extracts shareable milestones (revenue, growth, product launches)
3. Drafts platform-appropriate posts with "Drafted by AI Employee" signature
4. Saves drafts to /Pending_Approval/ for human review
5. Updates Social_Calendar.md with new opportunities
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from skills.generate_social_post import generate_post


def extract_shareable_milestones(briefing_path: Path) -> List[Dict[str, str]]:
    """
    Extract shareable business milestones from CEO Briefing.

    Looks for:
    - Revenue/MRR achievements
    - Customer/user growth
    - Product launches
    - Partnership announcements
    - Team milestones

    Args:
        briefing_path: Path to CEO Briefing Markdown file

    Returns:
        List of milestone dictionaries with 'topic' and 'priority' keys
    """
    content = briefing_path.read_text(encoding='utf-8')
    milestones = []

    # Keywords indicating shareable achievements
    revenue_keywords = ['mrr', '$', 'revenue', 'arr', 'sales']
    growth_keywords = ['growth', 'customers', 'users', 'signups', 'onboarded']
    product_keywords = ['launched', 'released', 'shipped', 'deployed', 'beta']
    partnership_keywords = ['partnership', 'collaboration', 'integration', 'announced']
    team_keywords = ['hired', 'team', 'joined', 'expanded']

    lines = content.split('\n')

    for i, line in enumerate(lines):
        line_lower = line.lower()

        # Check for revenue milestones (high priority)
        if any(kw in line_lower for kw in revenue_keywords):
            if any(char.isdigit() for char in line):  # Has numbers
                milestones.append({
                    'topic': line.strip('- ').strip(),
                    'priority': 'high',
                    'category': 'revenue'
                })

        # Check for growth milestones (high priority)
        elif any(kw in line_lower for kw in growth_keywords):
            if any(char.isdigit() for char in line):  # Has numbers
                milestones.append({
                    'topic': line.strip('- ').strip(),
                    'priority': 'high',
                    'category': 'growth'
                })

        # Check for product launches (medium priority)
        elif any(kw in line_lower for kw in product_keywords):
            milestones.append({
                'topic': line.strip('- ').strip(),
                'priority': 'medium',
                'category': 'product'
            })

        # Check for partnerships (medium priority)
        elif any(kw in line_lower for kw in partnership_keywords):
            milestones.append({
                'topic': line.strip('- ').strip(),
                'priority': 'medium',
                'category': 'partnership'
            })

        # Check for team milestones (low priority)
        elif any(kw in line_lower for kw in team_keywords):
            milestones.append({
                'topic': line.strip('- ').strip(),
                'priority': 'low',
                'category': 'team'
            })

    return milestones


def suggest_platforms_for_milestone(milestone: Dict[str, str]) -> List[str]:
    """
    Suggest appropriate platforms for a given milestone.

    Args:
        milestone: Milestone dictionary with 'category' and 'priority'

    Returns:
        List of platform names (e.g., ['linkedin', 'x'])
    """
    category = milestone.get('category', '')
    priority = milestone.get('priority', 'low')

    # LinkedIn is good for all professional achievements
    platforms = ['linkedin']

    # High-priority milestones also go to X/Twitter
    if priority == 'high':
        platforms.append('x')

    # Product launches work well on all platforms
    if category == 'product':
        platforms.append('x')
        # platforms.append('facebook')  # Uncomment if Facebook is desired

    return platforms


def update_social_calendar(
    vault_dir: Path,
    milestones: List[Dict[str, str]],
    briefing_name: str
) -> None:
    """
    Update Social_Calendar.md with new posting opportunities.

    Args:
        vault_dir: Path to AI_Employee_Vault
        milestones: List of extracted milestones
        briefing_name: Name of source CEO Briefing file
    """
    calendar_path = vault_dir / "Social_Calendar.md"

    # Read existing calendar
    if calendar_path.exists():
        calendar_content = calendar_path.read_text(encoding='utf-8')
    else:
        # Create new calendar with schema
        calendar_content = """# Social Media Calendar

## Upcoming Opportunities

| Draft Date | Target Platform | Content Summary | Status | Source |
|------------|----------------|-----------------|--------|--------|

## Published Archive

| Published Date | Platform | Content Summary | Screenshot | Source |
|----------------|----------|-----------------|------------|--------|
"""

    # Find the "Upcoming Opportunities" table
    lines = calendar_content.split('\n')
    insert_index = None

    for i, line in enumerate(lines):
        if '## Upcoming Opportunities' in line:
            # Find the table header (skip header and separator rows)
            for j in range(i + 1, len(lines)):
                if lines[j].strip().startswith('|') and '---' in lines[j]:
                    insert_index = j + 1
                    break
            break

    if insert_index is None:
        print("[Calendar] Warning: Could not find Upcoming Opportunities table")
        return

    # Add new entries for each milestone
    for milestone in milestones:
        platforms = suggest_platforms_for_milestone(milestone)
        platform_str = ', '.join(platforms)

        draft_date = datetime.now().strftime("%Y-%m-%d")
        content_summary = milestone['topic'][:50] + '...' if len(milestone['topic']) > 50 else milestone['topic']

        new_row = f"| {draft_date} | {platform_str} | {content_summary} | Pending | {briefing_name} |"
        lines.insert(insert_index, new_row)
        insert_index += 1  # Move insert point down for next entry

    # Write updated calendar
    updated_content = '\n'.join(lines)
    calendar_path.write_text(updated_content, encoding='utf-8')

    print(f"[Calendar] Added {len(milestones)} opportunities to Social_Calendar.md")


def auto_draft_from_briefing(
    briefing_path: Path,
    vault_dir: Path,
    auto_draft: bool = True
) -> List[Path]:
    """
    Process a CEO Briefing and auto-draft social media posts.

    Workflow:
    1. Extract shareable milestones from briefing
    2. For each milestone, suggest appropriate platforms
    3. Draft posts using generate_social_post skill
    4. Save drafts to /Pending_Approval/
    5. Update Social_Calendar.md with new opportunities

    Args:
        briefing_path: Path to CEO Briefing file
        vault_dir: Path to AI_Employee_Vault
        auto_draft: If True, automatically create draft files (default: True)

    Returns:
        List of paths to created draft files
    """
    print(f"[Calendar] Processing CEO Briefing: {briefing_path.name}")

    # Step 1: Extract milestones
    milestones = extract_shareable_milestones(briefing_path)

    if not milestones:
        print("[Calendar] No shareable milestones found in briefing")
        return []

    print(f"[Calendar] Found {len(milestones)} shareable milestones")

    # Step 2: Update Social Calendar
    update_social_calendar(vault_dir, milestones, briefing_path.name)

    # Step 3: Auto-draft posts (if enabled)
    draft_paths = []

    if auto_draft:
        for milestone in milestones:
            platforms = suggest_platforms_for_milestone(milestone)

            for platform in platforms:
                try:
                    # Generate post
                    draft = generate_post(
                        source_type="manual_topic",
                        source_path=None,
                        platform=platform,
                        topic=milestone['topic'],
                        vault_dir=vault_dir
                    )

                    # Get path to saved draft
                    pending_dir = vault_dir / "Pending_Approval"
                    draft_path = pending_dir / draft['suggested_filename']

                    if draft_path.exists():
                        draft_paths.append(draft_path)
                        print(f"[Calendar] ✅ Created draft: {draft_path.name}")

                except Exception as e:
                    print(f"[Calendar] ❌ Failed to draft for {platform}: {e}")
                    continue

    print(f"[Calendar] Created {len(draft_paths)} draft posts")
    return draft_paths


def monitor_briefings(vault_dir: Path, last_check_file: Optional[Path] = None) -> List[Path]:
    """
    Monitor /Briefings/ directory for new CEO Briefing files.

    Args:
        vault_dir: Path to AI_Employee_Vault
        last_check_file: Optional path to file tracking last check timestamp

    Returns:
        List of new briefing file paths
    """
    briefings_dir = vault_dir / "Briefings"

    if not briefings_dir.exists():
        print("[Calendar] Warning: /Briefings/ directory does not exist")
        return []

    # Get last check timestamp
    if last_check_file and last_check_file.exists():
        last_check_ts = float(last_check_file.read_text().strip())
    else:
        # Default: check briefings from last 7 days
        last_check_ts = (datetime.now() - timedelta(days=7)).timestamp()

    # Find new briefings
    new_briefings = []

    for briefing_file in briefings_dir.glob("*.md"):
        # Check modification time
        file_mtime = briefing_file.stat().st_mtime

        if file_mtime > last_check_ts:
            new_briefings.append(briefing_file)

    # Update last check timestamp
    if last_check_file:
        last_check_file.write_text(str(datetime.now().timestamp()))

    return new_briefings


# Example usage
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Auto-draft social posts from CEO Briefings"
    )
    parser.add_argument(
        '--vault-path',
        type=Path,
        required=True,
        help="Path to AI_Employee_Vault"
    )
    parser.add_argument(
        '--briefing',
        type=Path,
        help="Specific CEO Briefing file to process (optional)"
    )
    parser.add_argument(
        '--monitor',
        action='store_true',
        help="Monitor /Briefings/ for new files"
    )

    args = parser.parse_args()
    vault_dir = args.vault_path

    if args.briefing:
        # Process specific briefing
        auto_draft_from_briefing(args.briefing, vault_dir)

    elif args.monitor:
        # Monitor for new briefings
        social_dir = Path(__file__).parent.parent
        last_check_file = social_dir / ".last_briefing_check"

        new_briefings = monitor_briefings(vault_dir, last_check_file)

        if new_briefings:
            print(f"[Calendar] Found {len(new_briefings)} new briefings")

            for briefing in new_briefings:
                auto_draft_from_briefing(briefing, vault_dir)
        else:
            print("[Calendar] No new briefings found")

    else:
        print("Error: Specify --briefing or --monitor")
        parser.print_help()
