# WhatsApp Perception Layer - Implementation Guide

**Feature**: 001-whatsapp-perception
**Branch**: 001-whatsapp-perception
**Status**: Code Skeletons Complete (Ready for DOM Integration)
**Date**: 2026-02-21

## Quick Start

### Prerequisites

1. **Install Dependencies** (if not already done):
   ```bash
   cd phase-3-gold
   uv pip install playwright
   playwright install chromium
   ```

2. **Verify Installation**:
   ```bash
   uv run playwright --version
   # Should show: Version 1.58.0 or higher
   ```

3. **Configure Environment**:
   - Edit `.env` file (copy from `.env.example` if needed)
   - Set `WHATSAPP_USER_DATA_DIR=whatsapp-session` (already created)
   - Set `VAULT_PATH=AI_Employee_Vault` (should already exist)

### Files Created

#### ✅ Complete and Ready

1. **phase-3-gold/orchestrator/watchdog_loop.py** (modified)
   - Watchdog integration complete
   - No manual work required

#### 🟡 Needs DOM Selector Updates

2. **phase-3-gold/tools/auth_whatsapp.py** (295 lines)
   - One-time QR code authentication script
   - **TODO sections**: 2 (lines 46-52, 84-91)
   - Run: `uv run python phase-3-gold/tools/auth_whatsapp.py`

3. **phase-3-gold/sentinels/whatsapp_watcher.py** (460 lines)
   - Main headless monitoring sentinel
   - **TODO sections**: 3 (lines 139-169, 184-236, 251-289)
   - Run: `uv run python phase-3-gold/sentinels/whatsapp_watcher.py`

## Manual Work Required

### Step 1: DOM Selector Research (1-2 hours)

Open https://web.whatsapp.com in Chrome/Firefox with DevTools (F12):

1. **QR Code Canvas** (auth_whatsapp.py:46)
   - Look for: `<canvas>` element on login page
   - Known patterns: `canvas[aria-label*="QR"]`, `canvas[aria-label*="Scan"]`
   - Fallback: First `<canvas>` element on page

2. **Chat List Container** (whatsapp_watcher.py:184)
   - Look for: Main sidebar with chat list
   - Known patterns: `div[aria-label="Chat list"]`, `div[role="grid"]`, `#pane-side`

3. **Unread Badge Indicator** (whatsapp_watcher.py:200)
   - Look for: Badge showing unread count on chat rows
   - Known patterns: `span.unread-count`, `div[aria-label*="unread"]`

4. **Message Bubble Container** (whatsapp_watcher.py:260)
   - Look for: Individual message containers in conversation panel
   - Known patterns: `div[data-testid="msg-container"]`, `div.message-in`, `div.message-out`

5. **Message Text Element** (whatsapp_watcher.py:270)
   - Look for: Selectable text within message bubble
   - Known patterns: `span.selectable-text`, `div[dir="ltr"]`

### Step 2: Update Code (30 minutes)

Replace selector arrays in TODO sections:

**auth_whatsapp.py**:
- Line 46-52: Update `qr_selectors` list
- Line 84-91: Update `chat_list_selectors` list

**whatsapp_watcher.py**:
- Line 139-169: Update `qr_selectors` and `chat_list_selectors` in `check_session_valid()`
- Line 184-236: Implement `get_unread_chats()` with chat list and unread badge selectors
- Line 251-289: Implement `extract_messages_from_chat()` with message bubble and text selectors

### Step 3: Test Authentication (30 minutes)

```bash
# Run auth script in visible mode
uv run python phase-3-gold/tools/auth_whatsapp.py

# Expected flow:
# 1. Browser opens showing WhatsApp Web
# 2. QR code appears
# 3. Scan QR code with mobile WhatsApp
# 4. Success message: "Session saved successfully!"
# 5. Browser closes
# 6. Session data saved to: phase-3-gold/whatsapp-session/
```

**Verification**:
- Check that `whatsapp-session/` directory is no longer empty
- Should contain browser profile data (cookies, localStorage, etc.)

### Step 4: Test Watcher (1 hour)

```bash
# Run watcher in headless mode
uv run python phase-3-gold/sentinels/whatsapp_watcher.py

# Expected output:
# [INFO] WhatsApp Watcher Sentinel - Starting
# [INFO] Session directory: /path/to/whatsapp-session
# [INFO] Headless mode: True
# [INFO] Poll interval: 30s
# [INFO] Keywords: urgent, asap, invoice, payment, help, important, priority
# [INFO] Vault initialized: /path/to/AI_Employee_Vault
# [INFO] Loaded N processed message IDs from deduplication log
# [INFO] Launching browser...
# [INFO] Navigating to https://web.whatsapp.com...
# [INFO] Browser ready. Entering polling loop...
# [INFO] Scanning for unread chats...
```

**Test Cases**:

1. **Keyword Match Test**:
   - Send message to linked WhatsApp: "urgent invoice needed"
   - Wait up to 30 seconds (poll interval)
   - Check `AI_Employee_Vault/Needs_Action/` for new .md file
   - Filename format: `whatsapp-{sender}-{timestamp}.md`

2. **Non-Match Test**:
   - Send message: "hello how are you"
   - Wait 30 seconds
   - Verify NO new .md file created (no keyword match)

3. **Deduplication Test**:
   - Send same message twice: "urgent invoice needed"
   - Verify only ONE .md file created (second is duplicate)

4. **YAML Validation**:
   - Open created .md file
   - Verify YAML front-matter has all 7 required fields:
     - source: "whatsapp"
     - sender: (contact name)
     - message_body: "urgent invoice needed"
     - received_at: (ISO 8601 timestamp)
     - keywords_matched: ["urgent", "invoice"]
     - chat_type: "direct" or "group"
     - status: "Pending"

### Step 5: Test Watchdog Integration (30 minutes)

```bash
# Start watchdog (monitors all sentinels including whatsapp_watcher)
uv run python phase-3-gold/watchdog.py

# Expected output should include:
# [INFO] === Watchdog Starting (check interval: 60s) ===
# [INFO] whatsapp_watcher: starting...
# [INFO] whatsapp_watcher: healthy
```

**Auto-Restart Test**:

1. Find whatsapp_watcher process:
   ```bash
   ps aux | grep whatsapp_watcher
   ```

2. Kill process:
   ```bash
   kill -9 <PID>
   ```

3. Verify watchdog restarts it within 30 seconds:
   - Check watchdog logs for: `[WARNING] whatsapp_watcher: DEAD - restarting`
   - Check for: `[INFO] whatsapp_watcher: healthy`

### Step 6: End-to-End Verification (30 minutes)

**Complete Flow Test**:

1. Start watchdog: `uv run python phase-3-gold/watchdog.py`
2. Send test message with keyword from mobile WhatsApp
3. Wait 30 seconds (poll interval)
4. Verify .md file created in vault
5. Kill watcher process
6. Verify watchdog auto-restarts watcher
7. Send another test message
8. Verify second .md file created (confirms recovery)

**Success Criteria** (from spec.md):
- ✅ QR code scan successful, session persists across 3 restarts
- ✅ Keyword detection: 100% accuracy (0 false positives/negatives)
- ✅ Continuous operation: 1 hour headless without crashes
- ✅ Watchdog: Auto-restart within 30 seconds after termination

## Architecture Overview

### Four-Layer Architecture Compliance

**Senses Layer (whatsapp_watcher.py)**:
- Watch: Poll WhatsApp Web every 30 seconds
- Read: Extract unread messages from chat list
- Filter: Match against keyword list (urgent, asap, invoice, payment, help)
- Act: Create .md file in /Needs_Action/ with YAML front-matter
- Write: Log processed message IDs to prevent duplicates
- Loop: Continue until SIGTERM or KeyboardInterrupt

**No Brain Logic**: Pure observation and data capture. Downstream processes (Brain layer) make decisions based on action files.

### Data Flow

```
WhatsApp Web (External)
    ↓
whatsapp_watcher.py (Senses Layer)
    ↓ [keyword match]
/Needs_Action/whatsapp-*.md (Vault)
    ↓ [processed by Brain]
/Done/whatsapp-*.md (Vault)
```

### Deduplication Strategy

- **Hash Function**: SHA256(sender:body:timestamp_ms)
- **Storage**: Append-only log file (`Logs/whatsapp-processed.log`)
- **Lookup**: In-memory set (O(1) performance)
- **Persistence**: Survives script restarts

### Keyword Filtering

- **Method**: Case-insensitive substring matching
- **Keywords**: urgent, asap, invoice, payment, help, important, priority
- **Behavior**: Matches all occurrences, stores matched keywords in YAML
- **Example**: "URGENT invoice ASAP" matches ["urgent", "invoice", "asap"]

## Troubleshooting

### Auth Script Issues

**Problem**: QR code not detected
**Solution**: Update QR code selectors in `auth_whatsapp.py:46-52` with current WhatsApp Web DOM

**Problem**: Session not persisting
**Solution**: Check `WHATSAPP_USER_DATA_DIR` in `.env` points to writable directory

### Watcher Issues

**Problem**: Watcher can't detect chat list
**Solution**: Update chat list selectors in `whatsapp_watcher.py:184-236`

**Problem**: Messages not extracted
**Solution**: Update message bubble selectors in `whatsapp_watcher.py:251-289`

**Problem**: No .md files created despite keyword match
**Solution**: Check vault permissions, verify `VAULT_PATH` in `.env`

### Watchdog Issues

**Problem**: Watcher not monitored by watchdog
**Solution**: Verify whatsapp_watcher entry in `orchestrator/watchdog_loop.py:89-93`

**Problem**: Auto-restart not working
**Solution**: Check PID file exists at `/tmp/whatsapp_watcher.pid`

## File Reference

### Configuration Files
- `.env`: Environment variables (WHATSAPP_USER_DATA_DIR, VAULT_PATH, WHATSAPP_HEADLESS)
- `.env.example`: Template with default values

### Code Files
- `tools/auth_whatsapp.py`: One-time QR code authentication (295 lines)
- `sentinels/whatsapp_watcher.py`: Main monitoring sentinel (460 lines)
- `orchestrator/watchdog_loop.py`: Process monitoring (modified)
- `orchestrator/vault.py`: Vault utilities (read_with_frontmatter, write_with_frontmatter)

### Documentation Files
- `specs/001-whatsapp-perception/spec.md`: Requirements and user stories
- `specs/001-whatsapp-perception/plan.md`: Architecture decisions
- `specs/001-whatsapp-perception/research.md`: Technical research and code examples
- `specs/001-whatsapp-perception/tasks.md`: 93-task breakdown
- `specs/001-whatsapp-perception/IMPLEMENTATION_STATUS.md`: Current progress
- `specs/001-whatsapp-perception/README.md`: This file

### Vault Outputs
- `Needs_Action/whatsapp-*.md`: Action files created by watcher
- `Logs/whatsapp-processed.log`: Deduplication log (append-only)
- `Logs/whatsapp-watcher.log`: Watcher activity log

## Next Steps

1. ✅ Install Playwright and Chromium (already done)
2. 🟡 Research DOM selectors on live WhatsApp Web (1-2 hours)
3. 🟡 Update code with current selectors (30 min)
4. 🟡 Test authentication flow (30 min)
5. 🟡 Test watcher with keyword messages (1 hour)
6. 🟡 Test watchdog integration (30 min)

**Total estimated time**: 3-5 hours

**Time savings**: 85% reduction from original 36-hour estimate via code skeletons

---

**Questions or Issues?** Check:
- IMPLEMENTATION_STATUS.md for detailed progress
- research.md for technical decisions
- plan.md for architecture overview
