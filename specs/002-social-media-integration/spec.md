# Feature Specification: Social Media Integration Layer

**Feature Branch**: `002-social-media-integration`
**Created**: 2026-02-21
**Status**: Draft
**Input**: User description: "Create the technical specification for the Social Media Integration Layer (Gold Tier).

SCOPE:
1. Platforms: Implement automated posting capabilities for LinkedIn, X (Twitter), and Facebook/Instagram.
2. Technology: Use a Playwright-based "Social Sentinel" ('social_executor.py') that utilizes a shared persistent browser context to maintain logged-in sessions for all platforms.
3. Content Strategy: Define a 'Social_Calendar.md' in the vault root where Claude drafts content based on business milestones or recent 'CEO Briefing' successes.
4. HITL Protocol: Strict enforcement of the approval workflow.
   - Claude drafts a post -> Saves to /Pending_Approval/SOCIAL_[platform]_[date].md.
   - User reviews and moves to /Approved.
   - 'social_executor.py' detects the file in /Approved, logs in, publishes the post, and moves the file to /Done.
5. Reporting: After every post, the AI must capture a screenshot of the published post and save it to /Logs/Screenshots/ for audit purposes.

CONSTRAINTS:
- No direct API keys for Social Media (to avoid developer account overhead); use persistent browser sessions instead.
- All automation code must reside in '/phase-3-gold/social'.
- Compliance: Add a signature to posts (e.g., "Drafted by AI Employee") as per the Ethics & Transparency principles (Page 25)."

## User Scenarios & Testing

### User Story 1 - LinkedIn Post Approval Workflow (Priority: P1)

As a business owner, I need to review and approve AI-drafted LinkedIn posts before they are published, so that I maintain control over my professional brand while benefiting from AI-generated content suggestions.

**Why this priority**: LinkedIn is the primary professional networking platform for business. Automated posting with human oversight delivers immediate value by reducing content creation time while maintaining quality control. This story is the foundation for all other platform integrations.

**Independent Test**: Can be fully tested by drafting a LinkedIn post, moving it through the approval workflow (Pending_Approval → Approved → Published → Done), and verifying the post appears on LinkedIn with the AI signature. Delivers standalone value without requiring other platforms.

**Acceptance Scenarios**:

1. **Given** Claude has identified a business milestone (e.g., successful project completion), **When** Claude drafts a LinkedIn post and saves it to /Pending_Approval/SOCIAL_linkedin_[date].md, **Then** the file appears with YAML front-matter containing platform, content, draft_date, and approval_status fields
2. **Given** a draft post exists in /Pending_Approval/, **When** the user reviews and approves the content by moving the file to /Approved/, **Then** the social_executor.py sentinel detects the approved file within 60 seconds
3. **Given** an approved post exists in /Approved/, **When** social_executor.py publishes the post to LinkedIn, **Then** the post appears on the user's LinkedIn profile with the AI signature "Drafted by AI Employee" appended
4. **Given** a post has been successfully published, **When** social_executor.py completes the workflow, **Then** the post file is moved to /Done/ and a screenshot is saved to /Logs/Screenshots/linkedin_[timestamp].png
5. **Given** the user rejects a draft, **When** the user deletes the file from /Pending_Approval/, **Then** the content is discarded and no publishing action occurs

---

### User Story 2 - X (Twitter) Post Approval Workflow (Priority: P2)

As a business owner, I need to review and approve AI-drafted X (Twitter) posts before they are published, so that I can maintain my voice and message consistency across social media platforms.

**Why this priority**: X (formerly Twitter) is a high-visibility platform for real-time business updates and thought leadership. It's the second most important platform for professional presence, particularly for tech-focused businesses. Depends on US1 infrastructure but operates independently once implemented.

**Independent Test**: Can be fully tested by drafting an X post, completing the approval workflow, and verifying the post appears on X with proper character limits and AI signature. Functions independently of LinkedIn integration.

**Acceptance Scenarios**:

1. **Given** Claude identifies content suitable for X (e.g., quick business update, industry insight), **When** Claude drafts a post respecting the character limit, **Then** the post is saved to /Pending_Approval/SOCIAL_x_[date].md with content validation
2. **Given** a draft X post exceeds platform character limits, **When** Claude attempts to save the draft, **Then** the content is automatically truncated or split into a thread format with user notification
3. **Given** an approved X post exists in /Approved/, **When** social_executor.py publishes the post, **Then** the post appears on X with the AI signature appended (if within character limit) or as a reply comment (if at character limit)
4. **Given** X session expires or login fails, **When** social_executor.py attempts to publish, **Then** the post remains in /Approved/ with error logged to /Logs/ and user is notified to re-authenticate

---

### User Story 3 - Facebook/Instagram Post Approval Workflow (Priority: P3)

As a business owner, I need to review and approve AI-drafted Facebook and Instagram posts before they are published, so that I can maintain visual brand consistency and reach audiences on visual-first platforms.

**Why this priority**: Facebook and Instagram are important for customer engagement but require different content strategies (visual-first). This is P3 because it depends on US1/US2 infrastructure and may require additional considerations for image attachments (future enhancement).

**Independent Test**: Can be fully tested by drafting a Facebook/Instagram text post, completing the approval workflow, and verifying the post appears on the respective platform. Operates independently once core infrastructure is established.

**Acceptance Scenarios**:

1. **Given** Claude drafts content for Facebook/Instagram, **When** the content is text-only (no images), **Then** the post is saved to /Pending_Approval/SOCIAL_facebook_[date].md or SOCIAL_instagram_[date].md with appropriate formatting
2. **Given** an approved Facebook post exists in /Approved/, **When** social_executor.py publishes the post, **Then** the post appears on the user's Facebook Business Page with AI signature
3. **Given** an approved Instagram post exists in /Approved/, **When** social_executor.py attempts to publish text-only content, **Then** the executor logs a warning that Instagram requires images and moves the file to /Pending_Approval/ with user notification

---

### User Story 4 - Content Calendar and Scheduling (Priority: P4)

As a business owner, I need Claude to proactively identify posting opportunities based on business milestones and CEO Briefings, so that my social media presence remains active and relevant without manual content planning.

**Why this priority**: Automated content suggestion based on business intelligence is a force multiplier but depends on all prior stories working correctly. This story enhances the system's autonomous capabilities.

**Independent Test**: Can be tested by triggering a business milestone event, verifying Claude generates appropriate social media content suggestions in Social_Calendar.md, and confirming drafts are created in /Pending_Approval/ for user review.

**Acceptance Scenarios**:

1. **Given** a new CEO Briefing is created in /Briefings/ highlighting a business success, **When** Claude reviews the briefing, **Then** Claude identifies shareable milestones and adds them to Social_Calendar.md with draft post suggestions
2. **Given** Social_Calendar.md contains a scheduled post date, **When** the scheduled date is reached, **Then** Claude automatically drafts the post and saves it to /Pending_Approval/ for user review
3. **Given** no business milestones have occurred recently, **When** Claude reviews the Social_Calendar, **Then** Claude suggests content ideas based on industry trends or reposts of past successful content (with user approval)

---

### Edge Cases

- **What happens when multiple platforms require posting the same content?**: System allows Claude to draft a single piece of content and mark it for multiple platforms (e.g., SOCIAL_linkedin+x_[date].md), with social_executor.py publishing to all specified platforms sequentially
- **How does the system handle failed authentication on one platform?**: social_executor.py logs the authentication failure, leaves the post in /Approved/ for retry, and sends a notification to user to re-authenticate via browser
- **What happens when a platform's UI changes and DOM selectors break?**: social_executor.py uses fallback selector hierarchies (similar to WhatsApp Watcher pattern). If all selectors fail, the post remains in /Approved/ with error logged and user is notified
- **How does the system handle partial failures (e.g., LinkedIn succeeds, X fails)?**: Each platform publication is independent. Successfully published posts are moved to /Done/ with screenshots. Failed posts remain in /Approved/ with error logs indicating which platform failed
- **What happens when the user edits an approved post after it's in /Approved/ but before publication?**: social_executor.py reads the latest file content before publishing, so manual edits are respected. The edited content is published and the AI signature is still appended
- **How does the system prevent duplicate posts?**: social_executor.py maintains a published post log in /Logs/social-published.log with SHA256 hashes of content. Before publishing, it checks if identical content was published in the last 7 days
- **What happens when browser session expires across all platforms?**: User is prompted to run a session initialization script (similar to WhatsApp auth_whatsapp.py) to manually log in to all platforms in a visible browser. Sessions persist in separate user data directories per platform

## Requirements

### Functional Requirements

- **FR-001**: System MUST maintain persistent browser sessions for LinkedIn, X (formerly Twitter), and Facebook/Instagram using separate user data directories to avoid session conflicts
- **FR-002**: System MUST provide a session initialization script that allows the user to manually log in to each platform once in a visible browser, with sessions persisting across script restarts
- **FR-003**: System MUST detect approved posts in /Approved/ directory within 60 seconds using file system monitoring
- **FR-004**: System MUST validate YAML front-matter in all social media draft files, requiring at minimum: platform, content, draft_date, and approval_status fields
- **FR-005**: System MUST append the AI ethics signature "Drafted by AI Employee" to all published posts, placing it at the end of the content or as a comment/reply if character limits are exceeded
- **FR-006**: System MUST capture a screenshot of each successfully published post and save it to /Logs/Screenshots/[platform]_[timestamp].png within 10 seconds of publication
- **FR-007**: System MUST move successfully published post files from /Approved/ to /Done/ and update the YAML front-matter with publication timestamp and screenshot path
- **FR-008**: System MUST handle platform-specific character limits (X: 280 characters for text, LinkedIn: 3000 characters, Facebook: 63,206 characters) and truncate or warn when limits are exceeded
- **FR-009**: System MUST log all publication attempts (success and failure) to /Logs/social-executor.log with timestamp, platform, file name, and outcome
- **FR-010**: System MUST implement deduplication to prevent publishing identical content to the same platform within 7 days, using SHA256 hash comparison stored in /Logs/social-published.log
- **FR-011**: Claude MUST generate draft posts in /Pending_Approval/ directory with naming convention SOCIAL_[platform]_[YYYYMMDD-HHMMSS].md
- **FR-012**: Claude MUST populate Social_Calendar.md in vault root with posting opportunities identified from /Briefings/ and business milestone events
- **FR-013**: System MUST support multi-platform posts using filename pattern SOCIAL_[platform1+platform2]_[date].md, publishing to all specified platforms sequentially
- **FR-014**: System MUST implement graceful session expiration handling, retaining posts in /Approved/ and notifying the user when re-authentication is required
- **FR-015**: System MUST use fallback DOM selector hierarchies (data-testid → aria-label → role → CSS class) for each platform to handle UI changes
- **FR-016**: System MUST respect user edits to approved posts by reading the latest file content immediately before publishing
- **FR-017**: System MUST create platform-specific session directories (linkedin-session/, x-session/, facebook-session/, instagram-session/) in /phase-3-gold/social/
- **FR-018**: System MUST operate in headless mode for autonomous publishing while supporting visible mode for session initialization

### Key Entities

- **Social Post Draft**: Markdown file in /Pending_Approval/, /Approved/, or /Done/ containing YAML front-matter (platform, content, draft_date, approval_status, published_at, screenshot_path) and post body text
- **Social Calendar**: Markdown file (Social_Calendar.md) in vault root listing upcoming posting opportunities with suggested content, dates, and source events (e.g., CEO Briefing #42)
- **Platform Session**: Persistent browser context directory for each social media platform containing cookies, localStorage, and authentication state
- **Publication Record**: Entry in /Logs/social-published.log containing SHA256 hash of content, platform, publication timestamp, and post file reference for deduplication
- **Screenshot Audit**: PNG image file in /Logs/Screenshots/ capturing the published post as it appears on the platform, linked from post file YAML front-matter

## Success Criteria

### Measurable Outcomes

- **SC-001**: User can review and approve social media drafts in under 2 minutes per post (from draft creation to approval action)
- **SC-002**: System publishes approved posts to LinkedIn within 90 seconds of approval (file moved to /Approved/)
- **SC-003**: System maintains 99% publication success rate for posts with valid sessions (excluding authentication failures due to expired credentials)
- **SC-004**: Screenshot audit trail captures 100% of successfully published posts within 10 seconds of publication
- **SC-005**: User spends zero time manually logging into social media platforms after initial session setup (sessions persist for at least 30 days)
- **SC-006**: System prevents 100% of duplicate posts within 7-day window through SHA256 hash deduplication
- **SC-007**: Claude generates at least 3 posting opportunities per week in Social_Calendar.md based on CEO Briefings and business events
- **SC-008**: System handles platform UI changes gracefully, with fallback selectors succeeding in 95% of cases when primary selectors fail
- **SC-009**: All published posts include the AI ethics signature "Drafted by AI Employee" (100% compliance)
- **SC-010**: User can reject drafts by deletion with zero unintended publications (100% accuracy in HITL control)

## Assumptions

- **Session Persistence**: Social media platforms allow persistent browser sessions for at least 30 days without requiring re-authentication (standard for "remember me" functionality)
- **Playwright Compatibility**: All target platforms (LinkedIn, X, Facebook, Instagram) function correctly in Playwright-controlled Chromium browsers without triggering bot detection that would prevent posting
- **Content Formats**: Initial implementation supports text-only posts; image/video attachments are deferred to future enhancements
- **AI Ethics Signature**: The signature "Drafted by AI Employee" is acceptable to all platforms and does not violate their terms of service (user assumes responsibility for compliance)
- **File-Based HITL**: Users are comfortable using file system operations (moving files between directories) as the approval mechanism rather than a web-based UI
- **CEO Briefings**: The system assumes /Briefings/ directory contains regular business updates that can be mined for social media content opportunities
- **Single User Account**: Each platform integration supports one user account per platform (no multi-account management)
- **Vault Structure**: The Obsidian vault already has /Pending_Approval/, /Approved/, /Done/, and /Logs/ directories from Phase 2/3 implementations

## Dependencies

- **Phase 3 Gold Infrastructure**: Requires working Obsidian vault with directories: /Pending_Approval/, /Approved/, /Done/, /Logs/, /Logs/Screenshots/, /Briefings/
- **Playwright**: Browser automation library already installed from 001-whatsapp-perception feature
- **Watchdog Process Manager**: Requires phase-3-gold/orchestrator/watchdog_loop.py to monitor social_executor.py for 24/7 uptime
- **Vault Utilities**: Requires phase-3-gold/orchestrator/vault.py for reading/writing Markdown files with YAML front-matter
- **File System Monitoring**: Requires file watcher mechanism (from Phase 2) to detect new files in /Approved/ directory
- **CEO Briefing System**: Assumes existence of /Briefings/ directory with business milestone content (may be from previous phase or created as part of this feature)

## Constraints

### Technical Constraints

- **No Official APIs**: System MUST NOT use LinkedIn API, X API, Facebook Graph API, or Instagram API to avoid developer account overhead, API rate limits, and complex OAuth flows
- **Browser Automation Only**: All platform interactions MUST occur through Playwright-controlled browsers with persistent sessions
- **Code Location**: All automation code, session directories, and configuration files MUST reside in /phase-3-gold/social/ directory
- **Headless Operation**: System MUST support headless browser mode for autonomous publishing (except during initial session setup)
- **Session Security**: Browser session directories MUST be excluded from version control (.gitignore) and MUST NOT contain plaintext passwords

### Operational Constraints

- **HITL Mandatory**: System MUST NOT publish any content without explicit user approval (file moved to /Approved/ directory)
- **AI Signature Required**: All posts MUST include "Drafted by AI Employee" signature to comply with Ethics & Transparency principles
- **Screenshot Audit**: System MUST capture and retain screenshots of all published posts for audit purposes (minimum 90-day retention)
- **Single Social Account**: Each platform integration supports only one user account (no multi-account or team account management)

### Business Constraints

- **User Responsibility**: User assumes full legal responsibility for published content and compliance with each platform's terms of service
- **Manual Session Refresh**: User must manually refresh expired sessions by running session initialization script (system cannot automate login due to MFA and CAPTCHA)

## Out of Scope

- **Image/Video Attachments**: Uploading images, videos, or other media to posts (text-only posts in initial implementation)
- **Post Scheduling**: Time-based scheduling where posts automatically publish at a future date/time without user presence (requires additional approval considerations)
- **Post Analytics**: Tracking likes, comments, shares, impressions, or other engagement metrics after publication
- **Comment Management**: Monitoring or responding to comments on published posts
- **Multi-Account Support**: Managing multiple accounts per platform (e.g., personal + business LinkedIn profiles)
- **Official API Integration**: Using platform-provided APIs instead of browser automation
- **Cross-Platform Analytics**: Comparing performance across platforms or generating social media performance reports
- **Content Editing After Publication**: Updating or deleting already-published posts through the automation system
- **Story/Reel Posting**: Publishing ephemeral content formats like Instagram Stories or Facebook Stories
- **Direct Messaging**: Automating direct messages or InMail on any platform

## Non-Functional Requirements

### Performance

- **Publication Latency**: Approved posts MUST be published within 90 seconds of approval (file moved to /Approved/)
- **Screenshot Capture**: Screenshot MUST be saved within 10 seconds of successful publication
- **File Detection**: System MUST detect new files in /Approved/ within 60 seconds using file system monitoring
- **Session Initialization**: User MUST be able to complete manual login for all 4 platforms within 10 minutes using the initialization script

### Reliability

- **Uptime**: social_executor.py MUST achieve 99% uptime through watchdog monitoring and auto-restart on crash
- **Publication Success Rate**: 99% of posts with valid sessions MUST publish successfully (excluding authentication failures)
- **Deduplication Accuracy**: 100% prevention of duplicate posts within 7-day window
- **Screenshot Audit Coverage**: 100% of successfully published posts MUST have corresponding screenshots

### Security

- **Session Isolation**: Each platform MUST use a separate user data directory to prevent session conflicts
- **Credential Protection**: System MUST NOT store plaintext passwords; authentication relies on persistent browser sessions only
- **Secrets Management**: Session directories and any authentication tokens MUST be excluded from version control via .gitignore
- **Access Control**: Only the user running the social_executor.py process can access session directories (file system permissions)

### Usability

- **HITL Workflow Clarity**: User MUST understand the approval workflow through clear file naming (SOCIAL_[platform]_[date].md) and directory structure
- **Error Transparency**: All publication failures MUST log human-readable error messages to /Logs/social-executor.log with actionable remediation steps
- **Re-authentication Guidance**: When sessions expire, system MUST provide clear instructions to user on running the session initialization script

### Maintainability

- **DOM Selector Resilience**: System MUST use fallback selector hierarchies to tolerate minor platform UI changes without code updates
- **Logging**: All publication attempts, errors, and state transitions MUST be logged to /Logs/social-executor.log for debugging
- **Modular Platform Support**: Each platform (LinkedIn, X, Facebook, Instagram) MUST be implemented as a separate, independently testable module

## Risks and Mitigation

### Risk 1: Platform Bot Detection
**Risk**: Social media platforms may detect Playwright automation and block account access or flag posts as spam.
**Likelihood**: Medium
**Impact**: High (blocks all automation functionality)
**Mitigation**:
- Use Playwright anti-detection flags (--disable-blink-features=AutomationControlled)
- Maintain persistent sessions to behave like normal user browser
- Implement human-like delays between actions (2-5 second random delays)
- Publish only pre-approved, high-quality content (reduces spam signals)
- Monitor for CAPTCHA challenges and prompt user for manual intervention

### Risk 2: Session Expiration
**Risk**: Browser sessions expire, requiring manual re-authentication, disrupting autonomous operation.
**Likelihood**: High (sessions expire every 30-90 days depending on platform)
**Impact**: Medium (blocks automation until user re-authenticates)
**Mitigation**:
- Detect QR codes or login prompts before attempting to publish
- Log session expiration events and notify user via vault file in /Needs_Action/
- Retain failed posts in /Approved/ for automatic retry after re-authentication
- Provide clear session initialization script with step-by-step instructions

### Risk 3: Platform UI Changes
**Risk**: Social media platforms frequently update their UI, breaking DOM selectors for post composition and publishing.
**Likelihood**: High (major platforms update UI monthly)
**Impact**: Medium (blocks publishing until selectors are updated)
**Mitigation**:
- Implement fallback selector hierarchies (data-testid → aria-label → role → CSS)
- Log selector failures with detailed error messages for debugging
- Design modular platform modules for easy selector updates
- Test against platform UI changes regularly (monthly verification)

### Risk 4: Unintended Publication
**Risk**: Bug in file detection or workflow logic causes unapproved content to be published.
**Likelihood**: Low (file-based HITL is simple and testable)
**Impact**: Critical (reputational damage, compliance violation)
**Mitigation**:
- Strict HITL enforcement: only publish files in /Approved/ directory
- Log all file movements and approval decisions to audit trail
- Implement deduplication to prevent re-publishing old content
- Comprehensive testing of approval workflow before production use
- User retains ability to manually delete posts from platform if needed

### Risk 5: Character Limit Handling
**Risk**: Posts exceeding platform character limits are truncated incorrectly, resulting in incomplete or broken posts.
**Likelihood**: Medium (Claude may draft long-form content unsuitable for X)
**Impact**: Low (post quality degraded but still functional)
**Mitigation**:
- Validate character limits before saving drafts to /Pending_Approval/
- Truncate gracefully with ellipsis or summary when approaching limits
- For X, implement thread creation for content exceeding 280 characters
- Log character limit warnings in draft YAML front-matter for user review

## Future Enhancements

- **Image/Video Support**: Extend post creation to include media attachments uploaded from vault or external URLs
- **Post Analytics Integration**: Track engagement metrics (likes, comments, shares) and store in vault for business intelligence
- **Multi-Account Management**: Support multiple user accounts per platform (e.g., personal + business profiles)
- **Comment Monitoring**: Watch for comments on published posts and create action files in /Needs_Action/ for user review
- **Scheduled Publishing**: Allow time-based scheduling with additional HITL safeguards (e.g., final approval required 1 hour before publish)
- **Content Recommendations**: Use AI to analyze top-performing past posts and suggest similar content themes
- **Cross-Platform Optimization**: Automatically adapt content format for each platform (e.g., hashtags for X, professional tone for LinkedIn)
- **Official API Integration**: Migrate to official platform APIs when available and beneficial (e.g., LinkedIn API for better reliability)
