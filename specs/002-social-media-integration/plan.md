# Implementation Plan: Social Media Integration Layer

**Branch**: `002-social-media-integration` | **Date**: 2026-02-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-social-media-integration/spec.md`

**Note**: This plan covers Phase 3 Gold Tier - Social Media Integration Layer with automated posting to LinkedIn, X (Twitter), and Facebook/Instagram using Playwright browser automation.

## Summary

Implement an autonomous social media posting system that leverages persistent browser sessions (via Playwright) to publish AI-drafted content across LinkedIn, X, Facebook, and Instagram. The system enforces strict HITL approval workflows where Claude drafts posts based on business milestones (from CEO Briefings and Business_Goals.md), saves them to `/Pending_Approval/`, waits for user approval (file moved to `/Approved/`), and executes publication via a dedicated `social_executor.py` sentinel. Every published post includes an AI ethics signature ("Drafted by AI Employee") and generates a screenshot audit trail saved to `/Logs/Screenshots/`. All automation code resides in `/phase-3-gold/social/`.

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12`)
**Primary Dependencies**:
  - `playwright` (browser automation with anti-detection flags)
  - `watchdog` (file system monitoring for /Approved folder)
  - `pyyaml` (YAML front-matter parsing)
  - `python-dotenv` (environment variable management)
  - `anthropic` (Claude SDK for content generation via Agent Skills)

**Storage**:
  - Obsidian Vault Markdown files with YAML front-matter (post drafts, calendar)
  - Persistent browser session directories (cookies, localStorage) per platform
  - Audit logs (text files): `/Logs/social-executor.log`, `/Logs/social-published.log`
  - Screenshot images (PNG): `/Logs/Screenshots/[platform]_[timestamp].png`

**Testing**:
  - Manual testing: Session initialization, HITL approval workflow, live platform publishing
  - Unit tests: YAML parsing, character limit validation, deduplication logic
  - Integration tests: File detection, screenshot capture, error handling

**Target Platform**: Linux server (WSL2 or native), headless Chromium via Playwright

**Project Type**: Single project (Python sentinel with modular platform handlers)

**Performance Goals**:
  - Detect approved posts within 60 seconds (file system watcher)
  - Publish posts within 90 seconds of approval (end-to-end latency)
  - Capture screenshots within 10 seconds of successful publication

**Constraints**:
  - NO official APIs (LinkedIn API, X API, Facebook Graph API) - browser automation only
  - ALL code must reside in `/phase-3-gold/social/` directory
  - MUST maintain separate browser session directories per platform (prevent session conflicts)
  - MUST append "Drafted by AI Employee" signature to 100% of posts
  - MUST capture screenshot of every successfully published post

**Scale/Scope**:
  - 4 platforms: LinkedIn, X (formerly Twitter), Facebook, Instagram
  - Single user account per platform
  - Text-only posts initially (image/video deferred to future enhancement)
  - Estimated 3-10 posts per week based on CEO Briefing cadence

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Four-Layer Architecture ✅ PASS

**Brain (Claude)**:
- Claude generates post drafts via Agent Skill (`generate_social_post.py`) based on CEO Briefings and Business_Goals.md
- Claude identifies posting opportunities and maintains Social_Calendar.md
- All content strategy and decision-making resides in Claude prompts

**Memory (Obsidian Vault)**:
- Post drafts stored in `/Pending_Approval/`, `/Approved/`, `/Done/` as Markdown with YAML front-matter
- Social_Calendar.md in vault root tracks upcoming opportunities
- Logs and screenshots in `/Logs/` and `/Logs/Screenshots/`

**Senses (Python Watchers)**:
- `social_executor.py` uses `watchdog` to monitor `/Approved/` folder
- Watcher detects file creation events, relays to execution logic (no decisions)

**Hands (MCP Tools)**:
- Social posting is a sensitive action (external communication)
- Requires HITL approval via file-based workflow before execution
- Playwright browser actions are discrete, auditable operations

**Rationale**: Architecture cleanly separates content generation (Brain), approval state (Memory), event detection (Senses), and platform execution (Hands).

### II. Local-First Data Sovereignty ✅ PASS

- All post drafts, calendar, logs, and screenshots reside in local `/AI_Employee_Vault/`
- Persistent browser sessions stored locally in `/phase-3-gold/social/[platform]-session/`
- No cloud dependency for core functionality (social platforms themselves are external services, not data storage)

**Rationale**: Vault remains authoritative source of truth for all AI-managed content and audit trails.

### III. Secrets Hygiene ✅ PASS

- No API keys required (using browser automation instead of official APIs)
- Browser session cookies and tokens stored in session directories
- Session directories added to `.gitignore` in `/phase-3-gold/social/.gitignore`
- No plaintext passwords; authentication relies on persistent browser sessions managed by Playwright

**Rationale**: Session directories contain authentication state but no extractable passwords. They are properly excluded from version control.

### IV. Human-in-the-Loop (HITL) Safety Gate ✅ PASS

**Workflow**:
1. Brain writes draft → `/Pending_Approval/SOCIAL_[platform]_[date].md`
2. Human reviews → moves file to `/Approved/` or deletes (rejection)
3. `social_executor.py` watcher detects file in `/Approved/`
4. Executor publishes ONLY if file is in `/Approved/`
5. Published file moved to `/Done/` with timestamp and screenshot link

**Enforcement**:
- `social_executor.py` monitors ONLY `/Approved/` directory (no other paths)
- No code path bypasses approval requirement
- Error recovery (e.g., failed publish) retains file in `/Approved/` for manual retry

**Rationale**: Social media posts are external communications that represent the user's professional brand and business identity - strict HITL is NON-NEGOTIABLE.

### V. Modular Agent Skills ✅ PASS

**Skills**:
- `generate_social_post.py`: Accepts (briefing_content, platform, goal) → returns (post_text, YAML metadata)
- `suggest_calendar_entries.py`: Accepts (briefing_path) → returns (list of posting opportunities with dates)
- `publish_to_linkedin.py`: Accepts (post_content, session_dir) → returns (success, screenshot_path)
- `publish_to_x.py`: Accepts (post_content, session_dir) → returns (success, screenshot_path)
- `publish_to_facebook.py`: Accepts (post_content, session_dir) → returns (success, screenshot_path)
- `publish_to_instagram.py`: Accepts (post_content, session_dir) → returns (success, screenshot_path)

Each platform publisher is independently testable with mocked browser contexts.

**Rationale**: Platform-specific publishing logic is isolated into separate modules for independent testing and easy maintenance when UI changes occur.

### VI. Ralph Wiggum Autonomous Loop ✅ PASS

**Loop Implementation**:
1. **Watch**: `social_executor.py` detects file created in `/Approved/` (watchdog event)
2. **Read**: Executor reads Markdown file, parses YAML front-matter (platform, content, etc.)
3. **Decide**: Executor validates character limits, checks deduplication log, selects platform publisher
4. **[HITL GATE]**: File presence in `/Approved/` constitutes approval (gate already passed)
5. **Act**: Platform-specific publisher navigates browser, posts content, appends AI signature, captures screenshot
6. **Write**: Executor updates YAML (published_at, screenshot_path), moves file to `/Done/`, logs to `/Logs/social-executor.log`
7. **Loop**: Return to Watch (continuous monitoring)

**Error Handling**:
- Session expiration → log error, keep file in `/Approved/`, write notification to `/Needs_Action/SESSION_EXPIRED_[platform].md`
- DOM selector failure → try fallback selectors, log error if all fail, retain file in `/Approved/`
- Duplicate detection → log warning, move file to `/Done/` with "DUPLICATE_SKIPPED" status

**Rationale**: Loop follows canonical pattern with HITL gate respected and all outcomes written to vault for audit.

## Project Structure

### Documentation (this feature)

```text
specs/002-social-media-integration/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output: Playwright anti-detection, DOM selectors, session persistence
├── data-model.md        # Phase 1 output: Social post entity, calendar schema, publication record
├── quickstart.md        # Phase 1 output: Session initialization guide, first post workflow
├── contracts/           # Phase 1 output: social_executor.py interface, platform publisher API
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
phase-3-gold/
├── social/                           # NEW: Social media integration module
│   ├── __init__.py
│   ├── social_executor.py           # Main sentinel: monitors /Approved, orchestrates publishing
│   ├── session_init.py              # Interactive script: guides user through platform logins
│   ├── platforms/                    # Platform-specific publishers
│   │   ├── __init__.py
│   │   ├── base.py                  # Abstract base class: PlatformPublisher interface
│   │   ├── linkedin.py              # LinkedInPublisher: DOM selectors, post flow
│   │   ├── x_twitter.py             # XPublisher: character limits, thread handling
│   │   ├── facebook.py              # FacebookPublisher: business page posting
│   │   └── instagram.py             # InstagramPublisher: text validation (images required)
│   ├── skills/                       # Claude Agent Skills
│   │   ├── __init__.py
│   │   ├── generate_social_post.py  # Skill: draft posts from briefings
│   │   └── suggest_calendar_entries.py  # Skill: identify posting opportunities
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── post_parser.py           # Parse/validate YAML + Markdown post files
│   │   ├── deduplicator.py          # SHA256 hashing, 7-day window checking
│   │   ├── screenshot.py            # Playwright screenshot capture + save logic
│   │   └── selectors.py             # Fallback selector hierarchies per platform
│   ├── linkedin-session/            # Persistent browser context (gitignored)
│   ├── x-session/                   # Persistent browser context (gitignored)
│   ├── facebook-session/            # Persistent browser context (gitignored)
│   ├── instagram-session/           # Persistent browser context (gitignored)
│   └── .gitignore                   # Exclude *-session/ directories
│
├── orchestrator/                     # Existing orchestration layer
│   └── watchdog_loop.py             # MODIFY: Add social_executor.py to monitored sentinels
│
└── watchdog.py                       # MODIFY: Register social_executor.py

AI_Employee_Vault/                    # Existing vault structure
├── Pending_Approval/                 # NEW FILES: SOCIAL_*.md drafts created here
├── Approved/                         # User moves approved posts here
├── Done/                             # Published posts moved here with metadata
├── Logs/
│   ├── social-executor.log          # NEW: Publication attempts, errors, outcomes
│   ├── social-published.log         # NEW: Deduplication records (SHA256, timestamp)
│   └── Screenshots/                  # NEW: [platform]_[timestamp].png audit images
├── Briefings/                        # Existing: CEO Briefings (source content for posts)
├── Business_Goals.md                 # Existing: Strategic context for content generation
└── Social_Calendar.md                # NEW: Upcoming posting opportunities with draft suggestions
```

**Structure Decision**: Single project structure under `/phase-3-gold/social/` with modular platform publishers. Each platform is independently testable via abstract base class interface. Session directories are isolated per platform to prevent cookie/localStorage conflicts. Skills reside alongside sentinel code for easy integration with existing Agent Skills pattern.

## Complexity Tracking

> **No violations requiring justification**. All constitution checks pass.

---

## Phase 0: Research & Clarification

**Objective**: Resolve all technical unknowns to enable confident design decisions in Phase 1.

### Research Tasks

#### R1: Playwright Anti-Detection Configuration
**Question**: What Playwright flags and configuration prevent bot detection on LinkedIn, X, Facebook, and Instagram?

**Research Actions**:
1. Review Playwright documentation for stealth plugins and anti-detection flags
2. Research `--disable-blink-features=AutomationControlled` and User-Agent spoofing
3. Investigate persistent context vs. browser context differences
4. Find community examples of successful social media automation with Playwright

**Expected Outcome**:
- Documented Playwright launch arguments for each platform
- Browser context configuration (user agent, viewport, locale)
- Session persistence strategy (cookies, localStorage, IndexedDB)

---

#### R2: Platform-Specific DOM Selectors
**Question**: What are the current DOM selectors for posting UI elements on each platform?

**Research Actions**:
1. Manually inspect LinkedIn post composer (data-testid, aria-label, role attributes)
2. Manually inspect X (Twitter) post composer (selectors for tweet input, post button)
3. Manually inspect Facebook Business Page post flow (page selection, post input)
4. Manually inspect Instagram limitations (text-only not supported → requires image)

**Expected Outcome**:
- Fallback selector hierarchies documented for each platform:
  - LinkedIn: `[data-testid="share-box-input"]` → `[aria-label="Start a post"]` → `.share-box-input`
  - X: `[data-testid="tweetTextarea_0"]` → `[aria-label="Tweet text"]` → `.public-DraftEditor-content`
  - Facebook: `[aria-label="Write a post..."]` → `[role="textbox"][contenteditable]`
  - Instagram: Validation logic to detect text-only posts and reject with error

---

#### R3: Session Expiration Detection
**Question**: How do we detect when a social media session has expired before attempting to post?

**Research Actions**:
1. Identify common session expiration indicators (login page redirects, QR code prompts)
2. Research Playwright methods for page URL inspection and element presence checks
3. Design pre-flight validation: check for presence of post composer before proceeding

**Expected Outcome**:
- Pre-flight validation logic for each platform:
  - LinkedIn: Check for presence of "Start a post" input (indicates logged-in state)
  - X: Check for home timeline and compose button (not redirected to login)
  - Facebook: Check for page switcher and post input (active business page session)
  - Instagram: Check for logged-in navigation bar (not login screen)

---

#### R4: Character Limit Handling and Threading
**Question**: How should the system handle posts exceeding platform character limits?

**Research Actions**:
1. Document character limits per platform:
   - X: 280 characters (text), additional threads for longer content
   - LinkedIn: 3000 characters (rarely limiting)
   - Facebook: 63,206 characters (effectively unlimited)
   - Instagram: 2200 characters (requires image attachment)
2. Design truncation strategies:
   - X: Split into thread if >280 chars, or truncate with ellipsis + "(1/n)" pattern
   - Others: Log warning if approaching limits but unlikely to truncate

**Expected Outcome**:
- Character limit validation logic per platform
- Thread creation strategy for X (initial implementation: truncate + warning; future: thread)
- Warning messages in YAML front-matter when drafts approach limits

---

#### R5: Screenshot Capture Reliability
**Question**: What is the most reliable method to capture screenshots of published posts?

**Research Actions**:
1. Research Playwright screenshot methods: `page.screenshot()`, `element.screenshot()`
2. Identify stable post-publish indicators (e.g., "Post successful" toast, post permalink visible)
3. Design wait strategy: Wait for post to appear in feed, scroll to post, capture element screenshot

**Expected Outcome**:
- Screenshot capture workflow per platform:
  1. Wait for post-publish confirmation element (platform-specific selector)
  2. Wait additional 2-3 seconds for UI stabilization
  3. Scroll published post into view (if feed-based)
  4. Capture element screenshot (target: post container div)
  5. Save to `/Logs/Screenshots/[platform]_[timestamp].png`
  6. Return screenshot path for YAML metadata update

---

#### R6: Deduplication Hash Strategy
**Question**: How should we hash post content to prevent duplicate publishing within 7 days?

**Research Actions**:
1. Research SHA256 hashing libraries in Python (hashlib standard library)
2. Design hash input: Post content text only (exclude YAML metadata, timestamps)
3. Design deduplication log format: `/Logs/social-published.log` structure
   - Format: `[timestamp]|[platform]|[sha256_hash]|[post_file_path]`
   - Retention: Keep all records, filter by 7-day window at check time

**Expected Outcome**:
- `deduplicator.py` utility with:
  - `hash_content(post_text: str) -> str`: Returns SHA256 hash
  - `check_duplicate(platform: str, content_hash: str, window_days: int = 7) -> bool`
  - `log_publication(platform: str, content_hash: str, file_path: str) -> None`

---

### Research Deliverable: `research.md`

All findings from R1-R6 will be consolidated into `/specs/002-social-media-integration/research.md` with:
- **Decision**: What approach was chosen (e.g., Playwright anti-detection flags: `--disable-blink-features=AutomationControlled`)
- **Rationale**: Why chosen (e.g., widely used in community, prevents `navigator.webdriver` detection)
- **Alternatives Considered**: What else was evaluated (e.g., Puppeteer Stealth, Selenium)
- **Implementation Notes**: Code snippets, configuration examples, selector lists

---

## Phase 1: Design & Contracts

**Prerequisites**: `research.md` complete with all R1-R6 questions answered.

### D1: Data Model Design

**File**: `specs/002-social-media-integration/data-model.md`

**Entities**:

#### Entity 1: SocialPostDraft
```yaml
# File: /Pending_Approval/SOCIAL_linkedin_20260222-143025.md
---
platform: linkedin                    # Enum: linkedin | x | facebook | instagram | (multi: linkedin+x)
content: |
  Excited to share our Q1 milestone: $50K MRR achieved!
  This success was driven by our focus on customer success...
  Drafted by AI Employee
draft_date: 2026-02-22T14:30:25Z
approval_status: pending              # Enum: pending | approved | published | rejected | duplicate_skipped
published_at: null                    # ISO timestamp, set after publication
screenshot_path: null                 # Relative path, set after screenshot capture
content_hash: null                    # SHA256 hash, computed before publication
error_log: null                       # Error message if publication failed
---

# Post Content
[Content is also stored in YAML front-matter for easy parsing; body can include rich formatting for human review]
```

**Validation Rules**:
- `platform` MUST be one of: `linkedin`, `x`, `facebook`, `instagram`, or multi-platform `linkedin+x`
- `content` MUST include "Drafted by AI Employee" signature at the end
- `content` length MUST respect platform limits (validated before saving to /Pending_Approval):
  - X: ≤280 characters (or flag for threading)
  - LinkedIn: ≤3000 characters
  - Facebook/Instagram: ≤2200 characters (Instagram requires image)
- `draft_date` MUST be ISO 8601 format
- `approval_status` transitions: `pending` → `approved` (user action) → `published` (executor action)

**State Transitions**:
1. **Draft Creation**: Claude creates file in `/Pending_Approval/` with `approval_status: pending`
2. **User Approval**: User moves file to `/Approved/` (status remains `pending` until executor processes)
3. **Publication**: Executor updates `approval_status: published`, sets `published_at`, `screenshot_path`, `content_hash`
4. **Completion**: Executor moves file from `/Approved/` to `/Done/`
5. **Rejection**: User deletes file from `/Pending_Approval/` (no state transition, file discarded)
6. **Error**: Executor sets `approval_status: error`, populates `error_log`, retains in `/Approved/`

---

#### Entity 2: SocialCalendar
```markdown
# File: /AI_Employee_Vault/Social_Calendar.md

# Social Media Calendar

Last Updated: 2026-02-22

## Upcoming Opportunities

### 2026-02-25 | LinkedIn | Q1 Milestone Celebration
**Source**: CEO Briefing #42 (2026-02-22)
**Suggested Content**: "Excited to share Q1 milestone: $50K MRR! Our success was driven by..."
**Priority**: High
**Status**: Draft Created (SOCIAL_linkedin_20260222-143025.md in /Pending_Approval)

### 2026-02-27 | X + LinkedIn | New Feature Launch
**Source**: Business_Goals.md (Goal: "Launch AI-powered analytics dashboard by Q1")
**Suggested Content**: "Launching our AI-powered analytics dashboard today! Thread: 1/3..."
**Priority**: High
**Status**: Not Drafted

### 2026-03-01 | LinkedIn | Industry Thought Leadership
**Source**: Auto-generated (weekly cadence)
**Suggested Content**: "Reflections on AI in business automation - 3 lessons from our journey..."
**Priority**: Medium
**Status**: Not Drafted

## Published Archive

### 2026-02-20 | LinkedIn | Product Update
**Status**: Published
**Link**: /Done/SOCIAL_linkedin_20260220-091234.md
**Screenshot**: /Logs/Screenshots/linkedin_20260220T091520.png
```

**Schema**:
- **Opportunity Entry**: Date | Platform | Title | Source | Suggested Content | Priority | Status
- **Status Values**: Not Drafted | Draft Created ([filename]) | Published ([link])
- **Sources**: CEO Briefing #N, Business_Goals.md, Auto-generated (cadence)

---

#### Entity 3: PublicationRecord
```text
# File: /Logs/social-published.log

# Format: [ISO_TIMESTAMP]|[PLATFORM]|[SHA256_HASH]|[POST_FILE_PATH]
2026-02-20T09:15:20Z|linkedin|a3f5e8d9c2b1...|/Done/SOCIAL_linkedin_20260220-091234.md
2026-02-21T14:22:35Z|x|b7c3a1e4f8d6...|/Done/SOCIAL_x_20260221-142210.md
2026-02-22T16:45:12Z|facebook|c9e2b5f1a7d3...|/Done/SOCIAL_facebook_20260222-164401.md
```

**Schema**:
- Pipe-delimited fields for easy parsing
- Retained indefinitely (deduplication checks filter by 7-day window at runtime)
- Append-only (no deletions or modifications)

---

#### Entity 4: ScreenshotAudit
```text
# File: /Logs/Screenshots/linkedin_20260220T091520.png

Binary PNG image file containing screenshot of published post as it appears on platform.
Linked from SocialPostDraft YAML front-matter via `screenshot_path` field.
```

**Naming Convention**: `[platform]_[ISO_TIMESTAMP].png`
**Retention**: Minimum 90 days (user-configurable)
**Resolution**: Full viewport or post element (research.md will specify)

---

### D2: API Contracts

**File**: `specs/002-social-media-integration/contracts/`

#### Contract 1: `social_executor.py` Main Loop

```python
# contracts/social_executor_interface.py

from typing import Protocol
from pathlib import Path

class SocialExecutorProtocol(Protocol):
    """
    Main sentinel interface for monitoring /Approved and orchestrating publication.
    """

    def start_monitoring(self, vault_path: Path) -> None:
        """
        Initialize file system watcher on vault_path/Approved directory.
        Runs indefinitely until interrupted (Ctrl+C or watchdog shutdown).

        Args:
            vault_path: Absolute path to AI_Employee_Vault
        """
        ...

    def on_file_created(self, file_path: Path) -> None:
        """
        Event handler triggered when a new file is detected in /Approved.

        Workflow:
        1. Validate file matches SOCIAL_*.md pattern
        2. Parse YAML front-matter and content
        3. Check deduplication (7-day window)
        4. Select platform publisher(s) based on YAML platform field
        5. Execute publication via platform publisher
        6. Update YAML with published_at, screenshot_path, content_hash
        7. Move file from /Approved to /Done
        8. Log outcome to /Logs/social-executor.log

        Args:
            file_path: Absolute path to created file
        """
        ...

    def handle_error(self, file_path: Path, error: Exception) -> None:
        """
        Error recovery: log error, update YAML with error_log field, retain file in /Approved.

        Args:
            file_path: Path to post file that failed publication
            error: Exception raised during publication
        """
        ...
```

---

#### Contract 2: Platform Publisher Interface

```python
# contracts/platform_publisher_interface.py

from typing import Protocol, Tuple
from pathlib import Path

class PlatformPublisherProtocol(Protocol):
    """
    Abstract interface for platform-specific publishers.
    Each platform (LinkedIn, X, Facebook, Instagram) implements this interface.
    """

    platform_name: str  # e.g., "linkedin", "x", "facebook", "instagram"
    character_limit: int  # Platform-specific limit (280 for X, 3000 for LinkedIn, etc.)
    session_dir: Path  # Path to persistent browser session directory

    def validate_content(self, content: str) -> Tuple[bool, str]:
        """
        Validate post content meets platform requirements (character limit, format, etc.).

        Returns:
            (is_valid, error_message): True with empty string if valid, False with reason if invalid
        """
        ...

    def check_session_active(self) -> bool:
        """
        Pre-flight check: Verify user is logged in before attempting to post.

        Returns:
            True if logged in (post composer visible), False if session expired
        """
        ...

    def publish_post(self, content: str) -> Tuple[bool, Path]:
        """
        Execute post publication workflow:
        1. Navigate to platform homepage
        2. Locate post composer input
        3. Enter content (content already includes AI signature)
        4. Click publish/post button
        5. Wait for post-publish confirmation
        6. Capture screenshot of published post
        7. Save screenshot to /Logs/Screenshots/

        Returns:
            (success, screenshot_path): True + path if published, False + empty path if failed

        Raises:
            SessionExpiredError: If check_session_active() returns False
            DOMSelectorError: If all fallback selectors fail
            PublicationTimeoutError: If post confirmation not detected within 30 seconds
        """
        ...
```

---

#### Contract 3: Agent Skill - Generate Social Post

```python
# contracts/generate_social_post_interface.py

from typing import Protocol, Dict, Any
from pathlib import Path

class GenerateSocialPostProtocol(Protocol):
    """
    Claude Agent Skill: Generate social media post draft from source content.
    """

    def generate_post(
        self,
        source_type: str,  # "ceo_briefing" | "business_goal" | "manual_topic"
        source_path: Path | None,  # Path to Briefing or None for manual_topic
        platform: str,  # "linkedin" | "x" | "facebook" | "instagram"
        topic: str | None = None,  # Manual topic if source_type is "manual_topic"
    ) -> Dict[str, Any]:
        """
        Generate post content optimized for platform, based on source material.

        Returns:
            {
                "content": "Post text with AI signature appended",
                "platform": "linkedin",
                "draft_date": "2026-02-22T14:30:25Z",
                "source": "CEO Briefing #42",
                "suggested_filename": "SOCIAL_linkedin_20260222-143025.md"
            }

        Claude prompt context:
        - Read source_path content (CEO Briefing or Business_Goals.md)
        - Extract key milestones, achievements, or insights
        - Draft platform-appropriate content (tone, length, hashtags)
        - Append "Drafted by AI Employee" signature
        - Validate character limits
        - Return structured output for file creation
        """
        ...
```

---

### D3: Quickstart Guide

**File**: `specs/002-social-media-integration/quickstart.md`

```markdown
# Social Media Integration - Quickstart Guide

## Prerequisites

- Python 3.12 with `uv` package manager
- Obsidian vault initialized at `/AI_Employee_Vault/`
- Playwright installed: `uv pip install playwright && playwright install chromium`

---

## Step 1: Initialize Browser Sessions (One-Time Setup)

Run the interactive session initialization script:

```bash
cd phase-3-gold/social
python session_init.py
```

**What this does**:
1. Launches visible Chromium browser for each platform (LinkedIn, X, Facebook, Instagram)
2. Prompts you to log in manually (enter credentials, complete MFA)
3. Saves session cookies and localStorage to `[platform]-session/` directories
4. Verifies session persistence by reloading page in new context

**Expected Output**:
```
[LinkedIn] Opening browser for login...
[LinkedIn] Please log in to LinkedIn in the browser window.
[LinkedIn] Press Enter after logging in successfully...
[LinkedIn] ✅ Session saved to linkedin-session/
[LinkedIn] ✅ Session verified (re-login not required)

[X] Opening browser for login...
...
```

**Time Estimate**: 5-10 minutes for all 4 platforms

---

## Step 2: Create Your First Post Draft (Manual)

Create a test post file in `/AI_Employee_Vault/Pending_Approval/`:

**File**: `/AI_Employee_Vault/Pending_Approval/SOCIAL_linkedin_20260222-150000.md`

```yaml
---
platform: linkedin
content: |
  Testing the AI Employee social media integration!
  This is my first automated post.
  Drafted by AI Employee
draft_date: 2026-02-22T15:00:00Z
approval_status: pending
published_at: null
screenshot_path: null
content_hash: null
error_log: null
---

# First Test Post
This post will be published to LinkedIn after I move it to /Approved/.
```

---

## Step 3: Approve the Post

Move the file from `/Pending_Approval/` to `/Approved/`:

```bash
mv AI_Employee_Vault/Pending_Approval/SOCIAL_linkedin_20260222-150000.md \
   AI_Employee_Vault/Approved/
```

---

## Step 4: Start the Social Executor

Run the sentinel (in a separate terminal):

```bash
cd phase-3-gold/social
python social_executor.py --vault-path ../../AI_Employee_Vault
```

**Expected Output**:
```
[2026-02-22 15:00:15] INFO: Social Executor started
[2026-02-22 15:00:15] INFO: Monitoring /Approved for new posts...
[2026-02-22 15:00:20] INFO: Detected new file: SOCIAL_linkedin_20260222-150000.md
[2026-02-22 15:00:20] INFO: Platform: linkedin
[2026-02-22 15:00:21] INFO: Session active: True
[2026-02-22 15:00:21] INFO: Publishing to LinkedIn...
[2026-02-22 15:00:35] INFO: ✅ Post published successfully
[2026-02-22 15:00:38] INFO: Screenshot saved: /Logs/Screenshots/linkedin_20260222T150038.png
[2026-02-22 15:00:38] INFO: Moved file to /Done/SOCIAL_linkedin_20260222-150000.md
```

---

## Step 5: Verify the Published Post

1. **Check LinkedIn**: Open LinkedIn in your browser and verify the post appears in your feed
2. **Check Screenshot**: Open `/AI_Employee_Vault/Logs/Screenshots/linkedin_20260222T150038.png` to see audit trail
3. **Check File**: Open `/AI_Employee_Vault/Done/SOCIAL_linkedin_20260222-150000.md` and verify YAML updated:

```yaml
---
platform: linkedin
content: |
  Testing the AI Employee social media integration!
  This is my first automated post.
  Drafted by AI Employee
draft_date: 2026-02-22T15:00:00Z
approval_status: published
published_at: 2026-02-22T15:00:35Z
screenshot_path: /Logs/Screenshots/linkedin_20260222T150038.png
content_hash: a3f5e8d9c2b1f4a7e3d8c5b9a2f6e1d4
error_log: null
---
```

---

## Step 6: Integrate with Watchdog (Optional)

To run the social executor 24/7 alongside other sentinels:

Edit `phase-3-gold/orchestrator/watchdog_loop.py`:

```python
SENTINELS = [
    {
        "name": "whatsapp_watcher",
        "module": "sentinels.whatsapp_watcher",
        "restart_delay": 5,
    },
    {
        "name": "social_executor",  # ADD THIS
        "module": "social.social_executor",
        "restart_delay": 5,
    },
]
```

Then start the orchestrator:

```bash
cd phase-3-gold
python run_orchestrator.py
```

---

## Troubleshooting

### Session Expired
**Symptom**: Executor logs "Session expired" and retains file in /Approved
**Solution**: Re-run `python session_init.py` to refresh sessions

### DOM Selector Failed
**Symptom**: Executor logs "All selectors failed for post input"
**Solution**: Platform UI may have changed; check `research.md` for updated selectors and modify `platforms/linkedin.py`

### Duplicate Post Detected
**Symptom**: Executor logs "Duplicate content detected within 7 days"
**Solution**: This is expected behavior; file moved to /Done with `approval_status: duplicate_skipped`

---

## Next Steps

- **Automate Drafting**: Use Claude Agent Skill to generate posts from CEO Briefings
- **Multi-Platform Posts**: Create posts with `platform: linkedin+x` to publish to both platforms
- **Social Calendar**: Let Claude populate `/AI_Employee_Vault/Social_Calendar.md` with opportunities
```

---

### D4: Update Agent Context

Run the agent context update script to register new technologies:

```bash
.specify/scripts/bash/update-agent-context.sh claude
```

**Technologies to add** (in `CLAUDE.md` or equivalent):
- Playwright (browser automation with persistent sessions)
- Social media DOM selectors (LinkedIn, X, Facebook, Instagram)
- YAML front-matter parsing for post metadata
- SHA256 hashing for deduplication
- Watchdog file system monitoring for /Approved directory

---

## Phase 2: Task Generation

**Not covered in this plan** - Use `/sp.tasks` command after Phase 1 deliverables are complete.

---

## Summary of Deliverables

**Phase 0** (Research):
- ✅ `specs/002-social-media-integration/research.md`

**Phase 1** (Design):
- ✅ `specs/002-social-media-integration/data-model.md`
- ✅ `specs/002-social-media-integration/contracts/social_executor_interface.py`
- ✅ `specs/002-social-media-integration/contracts/platform_publisher_interface.py`
- ✅ `specs/002-social-media-integration/contracts/generate_social_post_interface.py`
- ✅ `specs/002-social-media-integration/quickstart.md`
- ✅ Agent context updated (CLAUDE.md)

**Next Command**: `/sp.tasks` to generate implementation tasks based on this plan.

---

## Risks and Open Questions

### Risk 1: Platform Bot Detection (HIGH)
**Mitigation**: Research.md will document anti-detection flags; initial testing required before production use.

### Risk 2: Session Expiration Frequency (MEDIUM)
**Mitigation**: Quickstart.md will include session refresh guidance; error handling retains posts in /Approved for retry.

### Risk 3: DOM Selector Brittleness (HIGH)
**Mitigation**: Fallback selector hierarchies (data-testid → aria-label → role → CSS); modular platform classes for easy updates.

---

**Branch**: `002-social-media-integration`
**Plan Complete**: Ready for `/sp.tasks` command
**Constitution Compliance**: ✅ All gates passed
