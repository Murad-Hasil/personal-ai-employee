"""
Generate Social Post - Claude Agent Skill for content generation

This skill enables Claude to draft social media posts from various sources:
- CEO Briefings (milestones, achievements, metrics)
- Business Goals (objectives, completed items)
- Manual topics (user-specified content)

The skill formats content appropriately for each platform and automatically
appends the required "Drafted by AI Employee" signature.
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def generate_post(
    source_type: str,
    source_path: Optional[Path],
    platform: str,
    topic: Optional[str] = None,
    vault_dir: Optional[Path] = None
) -> Dict[str, Any]:
    """
    Generate social media post draft from source content.

    Args:
        source_type: Type of source ("ceo_briefing", "business_goal", "manual_topic")
        source_path: Path to source file (Briefing or Business_Goals.md), or None for manual_topic
        platform: Target platform ("linkedin", "x", "facebook", "instagram")
        topic: Manual topic text (required if source_type is "manual_topic")
        vault_dir: Path to AI_Employee_Vault (optional, for saving draft)

    Returns:
        Dictionary with:
            - content: Post text with AI signature appended
            - platform: Platform name
            - draft_date: ISO timestamp
            - source: Source description
            - suggested_filename: Filename for saving to /Pending_Approval/
    """
    # Platform-specific configuration
    platform_config = {
        'linkedin': {
            'char_limit': 3000,
            'tone': 'professional',
            'hashtags': False
        },
        'x': {
            'char_limit': 280,
            'tone': 'concise',
            'hashtags': True
        },
        'facebook': {
            'char_limit': 2200,
            'tone': 'friendly',
            'hashtags': False
        },
        'instagram': {
            'char_limit': 2200,
            'tone': 'visual',
            'hashtags': True,
            'requires_image': True
        }
    }

    config = platform_config.get(platform.lower())
    if not config:
        raise ValueError(f"Invalid platform: {platform}")

    # AI signature (required by constitution)
    AI_SIGNATURE = "\n\nDrafted by AI Employee"

    # Extract source content
    source_content = ""
    source_description = ""

    if source_type == "ceo_briefing" and source_path:
        # Parse CEO Briefing for milestones and achievements
        source_content = _extract_from_ceo_briefing(source_path)
        source_description = f"CEO Briefing ({source_path.name})"

    elif source_type == "business_goal" and source_path:
        # Parse Business Goals for completed objectives
        source_content = _extract_from_business_goals(source_path)
        source_description = f"Business_Goals.md"

    elif source_type == "manual_topic" and topic:
        # Use provided topic directly
        source_content = topic
        source_description = "Manual topic"

    else:
        raise ValueError(f"Invalid source_type or missing source_path/topic")

    # Generate platform-appropriate content
    # NOTE: In a real implementation, this would call Claude API to generate
    # intelligent content. For MVP, we use template-based generation.

    if platform.lower() == 'linkedin':
        post_content = _format_linkedin_content(source_content, config['char_limit'])

    elif platform.lower() == 'x':
        post_content = _format_x_content(source_content, config['char_limit'])

    elif platform.lower() in ['facebook', 'instagram']:
        post_content = _format_facebook_content(source_content, config['char_limit'])

    else:
        # Fallback: use source content as-is
        post_content = source_content

    # Append AI signature
    full_content = post_content + AI_SIGNATURE

    # Check if content + signature exceeds limit
    if len(full_content) > config['char_limit']:
        # Truncate content to make room for signature
        max_content_length = config['char_limit'] - len(AI_SIGNATURE) - 3  # -3 for "..."
        post_content = post_content[:max_content_length] + "..."
        full_content = post_content + AI_SIGNATURE

    # Generate suggested filename
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    suggested_filename = f"SOCIAL_{platform.lower()}_{timestamp}.md"

    # Prepare result
    result = {
        'content': full_content,
        'platform': platform.lower(),
        'draft_date': datetime.now().isoformat(),
        'source': source_description,
        'suggested_filename': suggested_filename
    }

    # Optionally save draft to /Pending_Approval/
    if vault_dir:
        _save_draft_to_vault(result, vault_dir)

    return result


def _extract_from_ceo_briefing(briefing_path: Path) -> str:
    """
    Extract key milestones and achievements from CEO Briefing.

    Args:
        briefing_path: Path to CEO Briefing Markdown file

    Returns:
        Extracted content suitable for social media
    """
    # Read briefing file
    content = briefing_path.read_text(encoding='utf-8')

    # In a real implementation, this would use Claude API to intelligently
    # extract shareable milestones. For MVP, we extract first substantial paragraph.

    # Simple extraction: get first 500 characters after "## " header
    lines = content.split('\n')
    extracted = []

    for i, line in enumerate(lines):
        if line.startswith('##') and i + 1 < len(lines):
            # Found header, get next non-empty lines
            for j in range(i + 1, min(i + 10, len(lines))):
                if lines[j].strip() and not lines[j].startswith('#'):
                    extracted.append(lines[j].strip())

    content_text = ' '.join(extracted[:3])  # First 3 paragraphs

    return content_text if content_text else "Recent business achievements and milestones."


def _extract_from_business_goals(goals_path: Path) -> str:
    """
    Extract completed or in-progress objectives from Business_Goals.md.

    Args:
        goals_path: Path to Business_Goals.md file

    Returns:
        Extracted content suitable for social media
    """
    content = goals_path.read_text(encoding='utf-8')

    # Look for completed goals (lines with [X] or [x])
    lines = content.split('\n')
    completed = [line for line in lines if '[x]' in line.lower() or '[X]' in line]

    if completed:
        # Use first completed goal
        goal_text = completed[0].replace('[x]', '').replace('[X]', '').strip('- ').strip()
        return f"Excited to share: {goal_text}"

    # Fallback: generic message
    return "Making progress on our business objectives."


def _format_linkedin_content(source: str, char_limit: int) -> str:
    """Format content for LinkedIn (professional tone)."""
    # Professional introduction
    intro = "Excited to share"

    # Combine
    content = f"{intro}: {source}"

    # Ensure within character limit (leaving room for signature)
    max_length = char_limit - 30  # Reserve for signature
    if len(content) > max_length:
        content = content[:max_length - 3] + "..."

    return content


def _format_x_content(source: str, char_limit: int) -> str:
    """Format content for X/Twitter (concise, hashtags)."""
    # Very concise for 280 char limit
    max_length = char_limit - 30  # Reserve for signature

    content = source[:max_length - 3]

    # Add hashtag if room
    if len(content) < max_length - 20:
        content += " #BusinessUpdate"

    return content


def _format_facebook_content(source: str, char_limit: int) -> str:
    """Format content for Facebook/Instagram (friendly tone)."""
    # Friendly introduction
    intro = "Great news"

    content = f"{intro}! {source}"

    # Ensure within character limit
    max_length = char_limit - 30
    if len(content) > max_length:
        content = content[:max_length - 3] + "..."

    return content


def _save_draft_to_vault(draft: Dict[str, Any], vault_dir: Path) -> Path:
    """
    Save draft post to /Pending_Approval/ directory.

    Args:
        draft: Draft post data from generate_post()
        vault_dir: Path to AI_Employee_Vault

    Returns:
        Path to saved draft file
    """
    pending_dir = vault_dir / "Pending_Approval"
    pending_dir.mkdir(parents=True, exist_ok=True)

    draft_path = pending_dir / draft['suggested_filename']

    # Create YAML front-matter
    yaml_frontmatter = f"""---
platform: {draft['platform']}
content: |
  {draft['content']}
draft_date: {draft['draft_date']}
approval_status: pending
published_at: null
screenshot_path: null
content_hash: null
error_log: null
source: {draft['source']}
---

# Social Media Post Draft

**Platform**: {draft['platform'].title()}
**Source**: {draft['source']}
**Status**: Pending approval

## Content Preview

{draft['content']}

---

*Move this file to /Approved/ to publish, or delete to discard.*
"""

    draft_path.write_text(yaml_frontmatter, encoding='utf-8')

    return draft_path


# Example usage (can be called from Claude prompts)
if __name__ == "__main__":
    # Example: Generate LinkedIn post from manual topic
    result = generate_post(
        source_type="manual_topic",
        source_path=None,
        platform="linkedin",
        topic="We've successfully completed our Q1 objectives, achieving $50K MRR and onboarding 100 new customers!"
    )

    print("Generated Post:")
    print("="*60)
    print(result['content'])
    print("="*60)
    print(f"Filename: {result['suggested_filename']}")
    print(f"Source: {result['source']}")
