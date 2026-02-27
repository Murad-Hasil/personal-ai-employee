# 🚀 AI Employee - Social Media Automation Guide

**Status:** ✅ FULLY OPERATIONAL
**Date:** 2026-02-27
**Platforms:** LinkedIn (Working), Facebook (Ready)

---

## ✅ What's Working Now

The complete social media automation system is live and functional:

1. ✅ **LinkedIn Authentication** - Session saved and working
2. ✅ **Playwright Browser Automation** - Visible browser mode (headless=False)
3. ✅ **File-based Workflow** - Watchdog monitoring `/Approved/` directory
4. ✅ **Automated Publishing** - Posts automatically published to LinkedIn
5. ✅ **Screenshot Capture** - Saves proof of publication
6. ✅ **Error Logging** - Comprehensive debugging with screenshots
7. ✅ **Text-based Selectors** - Resilient to LinkedIn UI changes

---

## 🎯 Quick Start Commands

### 1. Start the Social Executor (Main Command)

```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold/social
uv run python social_executor.py --vault-path ../../AI_Employee_Vault
```

**This will:**
- Monitor `AI_Employee_Vault/Approved/` directory
- Automatically detect new `SOCIAL_*.md` files
- Open visible LinkedIn browser
- Publish posts automatically
- Save screenshots to `AI_Employee_Vault/Logs/Screenshots/`
- Move completed files to `AI_Employee_Vault/Done/`

### 2. Create a Post

```bash
cat > AI_Employee_Vault/Approved/SOCIAL_my_post_$(date +%s).md << 'EOF'
---
platform: linkedin
content: |
  Your LinkedIn post content here!

  You can use multiple lines,
  #hashtags, and emojis 🚀

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
---
EOF
```

**Within seconds:**
- ✅ Executor detects the file
- ✅ LinkedIn browser opens (visible)
- ✅ Post is published
- ✅ Screenshot saved
- ✅ File moved to `/Done/`

### 3. Monitor Logs (Real-time)

```bash
# Watch executor output
tail -f AI_Employee_Vault/Logs/social-executor.log

# Check published posts log
tail -f AI_Employee_Vault/Logs/social-published.log
```

---

## 📋 Complete Setup Guide (From Scratch)

### Step 1: Install Playwright Browsers

```bash
cd /home/brownie/projects/personal-ai-employee
uv run playwright install chromium
```

### Step 2: Setup Vault Directories

```bash
mkdir -p AI_Employee_Vault/{Approved,Done,Needs_Action,Logs/Screenshots}
touch AI_Employee_Vault/Logs/{social-executor.log,social-published.log}
```

### Step 3: Authenticate Social Platforms

```bash
cd phase-3-gold/social
uv run python auth_social.py
```

**Follow these steps:**
1. Select platform: `1` (LinkedIn) or `2` (Facebook) or `3` (Both)
2. Browser will open automatically
3. **Login manually** to the platform
4. **Wait for homepage to fully load**
5. Return to terminal and **press Enter**
6. Session saved! ✅

**Important:** Login ke baad homepage **completely load** hone tak wait kare, phir hi Enter press kare.

### Step 4: Start Social Executor

```bash
uv run python social_executor.py --vault-path ../../AI_Employee_Vault
```

Keep this terminal open - ye continuously run hoga aur posts monitor karega.

---

## 📝 Post File Format

### Required YAML Fields

```yaml
---
platform: linkedin          # Required: linkedin, facebook, x, or instagram
content: |                 # Required: Post text (multiline supported)
  Your post content here

  Drafted by AI Employee   # Required signature
draft_date: 2026-02-27     # Required: YYYY-MM-DD format
approval_status: pending    # Required: pending, approved, published, etc.
---
```

### Character Limits

- **LinkedIn:** 3000 characters
- **Facebook:** 2200 characters
- **X (Twitter):** 280 characters
- **Instagram:** 2200 characters

### Example Posts

**Simple Post:**
```markdown
---
platform: linkedin
content: |
  Just testing the AI Employee automation! 🚀

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
---
```

**Post with Hashtags:**
```markdown
---
platform: linkedin
content: |
  🎉 Excited to share my latest project!

  Built an automated social media system using:
  ✅ Python + Playwright
  ✅ File-based workflows
  ✅ AI-powered content generation

  #Automation #AI #Python #LinkedIn

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
---
```

---

## 🔧 Maintenance Commands

### Check Executor Status

```bash
ps aux | grep social_executor.py
```

### Stop Executor

```bash
ps aux | grep "social_executor.py" | grep -v grep | awk '{print $2}' | xargs kill
```

### Restart Executor (Clean)

```bash
# Stop old
ps aux | grep "social_executor.py" | grep -v grep | awk '{print $2}' | xargs kill

# Wait 2 seconds
sleep 2

# Start new
cd /home/brownie/projects/personal-ai-employee/phase-3-gold/social
uv run python social_executor.py --vault-path ../../AI_Employee_Vault
```

### Clear Test Files

```bash
rm -f AI_Employee_Vault/Approved/SOCIAL_*
```

### View Latest Screenshots

```bash
ls -lht AI_Employee_Vault/Logs/Screenshots/ | head -10
```

### Re-authenticate (If Session Expires)

```bash
cd phase-3-gold/social
uv run python auth_social.py
```

---

## 🐛 Troubleshooting

### Issue: "Session Expired" Error

**Symptoms:** `/Needs_Action/SESSION_EXPIRED_linkedin.md` file created

**Solution:**
```bash
cd phase-3-gold/social
uv run python auth_social.py
# Select LinkedIn (option 1)
# Login in browser
# Press Enter after login
```

### Issue: Post Not Publishing

**Check:**
1. Executor running? `ps aux | grep social_executor`
2. File in correct location? `ls AI_Employee_Vault/Approved/`
3. Correct filename pattern? Must start with `SOCIAL_`
4. Valid YAML format? Check for syntax errors

**Debug:**
```bash
# Check logs
tail -20 AI_Employee_Vault/Logs/social-executor.log

# Check debug screenshots
ls -lht AI_Employee_Vault/Logs/Screenshots/ | head -5
```

### Issue: Playwright Browser Not Found

```bash
uv run playwright install chromium
```

### Issue: Import Errors

```bash
cd /home/brownie/projects/personal-ai-employee
uv sync
```

---

## 📊 System Architecture

```
AI_Employee_Vault/
├── Approved/          ← Create SOCIAL_*.md files here
├── Done/              ← Successfully published posts moved here
├── Needs_Action/      ← Errors and session expired notifications
└── Logs/
    ├── Screenshots/   ← Publication proof screenshots
    ├── social-executor.log        ← Main executor log
    └── social-published.log       ← Published posts deduplication log

phase-3-gold/social/
├── social_executor.py             ← Main executor (run this)
├── auth_social.py                 ← Authentication script
├── platforms/
│   ├── base.py                    ← Base publisher class
│   ├── linkedin.py                ← LinkedIn publisher (✅ Working)
│   ├── facebook.py                ← Facebook publisher (Ready)
│   └── ...
├── linkedin-session/              ← Saved LinkedIn cookies
└── facebook-session/              ← Saved Facebook cookies
```

---

## 🎯 Key Features

### 1. Session Persistence
- Login once, stays logged in
- Sessions saved in `*-session/` directories
- No need to re-login unless expired

### 2. Debug Screenshots
- Automatically captured when errors occur
- Shows exact page state for debugging
- Saved to `/Logs/Screenshots/`

### 3. Resilient Selectors
- Text-based matching: `text=Start a post`
- Survives LinkedIn UI updates
- Multiple fallback selectors

### 4. Error Handling
- Session expiry notifications
- Debug screenshots on failures
- Detailed error logs
- Posts remain in `/Approved/` for retry

### 5. Deduplication
- Prevents duplicate posts within 7 days
- Content hash-based detection
- Logged in `social-published.log`

---

## 📈 Next Steps

### Add More Platforms

1. **Facebook:** Session already configured, ready to use
2. **X (Twitter):** Needs authentication setup
3. **Instagram:** Needs authentication setup

### Automate Post Creation

Create posts programmatically:

```python
from pathlib import Path
from datetime import datetime

post_file = Path(f"AI_Employee_Vault/Approved/SOCIAL_auto_{int(datetime.now().timestamp())}.md")

content = f"""---
platform: linkedin
content: |
  Automated post created at {datetime.now().strftime('%Y-%m-%d %H:%M')}!

  Drafted by AI Employee
draft_date: {datetime.now().strftime('%Y-%m-%d')}
approval_status: pending
---
"""

post_file.write_text(content)
print(f"✅ Post created: {post_file}")
```

### Schedule Posts

Use cron or systemd timers:

```bash
# Example: Post daily at 9 AM
0 9 * * * cd /path/to/project && python create_daily_post.py
```

---

## ✅ Success Checklist

After setup, verify:

- [ ] Playwright browsers installed (`uv run playwright install chromium`)
- [ ] Vault directories created (`AI_Employee_Vault/Approved/` exists)
- [ ] LinkedIn session authenticated (browser login successful)
- [ ] Executor running (`ps aux | grep social_executor`)
- [ ] Test post published successfully
- [ ] Screenshot saved in `/Logs/Screenshots/`
- [ ] File moved to `/Done/`

---

## 🆘 Support

### Logs Location
- Main log: `AI_Employee_Vault/Logs/social-executor.log`
- Published log: `AI_Employee_Vault/Logs/social-published.log`
- Screenshots: `AI_Employee_Vault/Logs/Screenshots/`

### Common Commands Cheat Sheet

```bash
# Start executor
cd phase-3-gold/social && uv run python social_executor.py --vault-path ../../AI_Employee_Vault

# Create test post
echo '---
platform: linkedin
content: Test! Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
---' > AI_Employee_Vault/Approved/SOCIAL_test.md

# Check logs
tail -f AI_Employee_Vault/Logs/social-executor.log

# Stop executor
pkill -f social_executor.py

# Re-authenticate
cd phase-3-gold/social && uv run python auth_social.py
```

---

## 🎉 Congratulations!

Your AI Employee social media automation system is fully operational! 🚀

**What's working:**
- ✅ Automated LinkedIn posting
- ✅ Session persistence
- ✅ Error handling with debug screenshots
- ✅ File-based workflow
- ✅ Deduplication
- ✅ Screenshot proof of publication

Simply create a file in `/Approved/`, and watch it automatically publish to LinkedIn!

---

**Last Updated:** 2026-02-27
**Version:** 1.0 (Production Ready)
**Status:** ✅ Fully Operational
