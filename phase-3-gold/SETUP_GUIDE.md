# Phase 3 Gold Tier - Setup & Testing Guide

## 📋 Quick Setup Checklist

### Step 1: Fill .env File

Open `.env` file and fill in the credentials:

```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold
nano .env  # or use your preferred editor
```

### Step 2: Required Credentials

**MUST HAVE (Minimum for testing):**
- ✅ `ANTHROPIC_API_KEY` - Get from https://console.anthropic.com/

**OPTIONAL (for full features):**
- 🔧 Odoo credentials (for accounting integration)
- 📧 Gmail API (for email monitoring)
- 💬 WhatsApp/Slack (for notifications)

### Step 3: Configuration Levels

#### Level 1: Basic Testing (No Odoo)
```bash
VAULT_PATH=/home/brownie/projects/personal-ai-employee/AI_Employee_Vault
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
ODOO_ENABLED=false
AUDIT_ENABLED=true
WATCHDOG_CHECK_INTERVAL=60
```

#### Level 2: Full Odoo Integration
```bash
VAULT_PATH=/home/brownie/projects/personal-ai-employee/AI_Employee_Vault
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
ODOO_ENABLED=true
ODOO_URL=http://localhost:8069
ODOO_DB=your-database-name
ODOO_USERNAME=admin
ODOO_PASSWORD=your-password
AUDIT_ENABLED=true
```

#### Level 3: Full Stack (All Integrations)
Fill all sections in `.env` file.

---

## 🧪 Testing Procedures

### Test 1: Verify Environment Setup

```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold

# Check if .env loads correctly
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('✓ VAULT_PATH:', os.getenv('VAULT_PATH')); print('✓ API_KEY:', 'SET' if os.getenv('ANTHROPIC_API_KEY') else 'MISSING')"
```

**Expected output:**
```
✓ VAULT_PATH: /home/brownie/projects/personal-ai-employee/AI_Employee_Vault
✓ API_KEY: SET
```

### Test 2: Verify Vault Structure

```bash
# Check vault directories
ls -la /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/
```

**Expected directories:**
- Approved/
- Done/
- Needs_Action/
- Pending_Approval/
- Logs/
- Inbox/
- Plans/

### Test 3: Test Odoo Connection (Optional)

```bash
# Only if ODOO_ENABLED=true
cd /home/brownie/projects/personal-ai-employee/phase-3-gold

python -c "
from orchestrator.odoo_client import OdooClient
from dotenv import load_dotenv
load_dotenv()

try:
    client = OdooClient()
    print('✓ Odoo connection successful')
except Exception as e:
    print(f'✗ Odoo connection failed: {e}')
"
```

### Test 4: Start Watchdog

```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold

# Start the watchdog (Ctrl+C to stop)
python watchdog.py
```

**Expected output:**
```
=== Watchdog Starting (check interval: 60s) ===
Running startup validation...
✓ Vault directory verified: Approved/
✓ Vault directory verified: Done/
✓ Vault directory verified: Needs_Action/
✓ Vault directory verified: Pending_Approval/
✓ Vault directory verified: Logs/
Running Odoo health check...
✓ Odoo authentication successful (or skipped if ODOO_ENABLED=false)
✓ Approval listener started - monitoring /Approved/ directory
=== All watchers initialized - entering monitoring loop ===
```

### Test 5: Test Invoice Approval Workflow

**Step 1: Create test invoice file**
```bash
cat > /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/Approved/INVOICE_APPROVAL_test_001.md <<'EOF'
---
type: invoice_approval
odoo_invoice_id: 1
task_id: "TEST-001"
client_name: "Test Client"
amount: 1000.00
odoo_invoice_url: "http://localhost:8069/web#id=1&model=account.move"
---
# Test Invoice Approval

Please confirm invoice for Test Client.

## Details
- Amount: $1,000.00
- Client: Test Client
- Status: Pending Approval
EOF
```

**Step 2: Wait 5 seconds and verify:**

```bash
# Check if file moved to /Done
ls /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/Done/ | grep INVOICE_APPROVAL_test_001

# Check logs
tail -20 /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/Logs/odoo-integration.log
```

**Expected results:**
- ✅ File moved from `/Approved/` to `/Done/`
- ✅ File updated with confirmation section
- ✅ Logs show confirmation entry
- ✅ (If Odoo enabled) Invoice posted in Odoo

### Test 6: Test Dashboard Update

```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold

# Manually update dashboard
python skills/update_dashboard.py

# Check dashboard
cat /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/Dashboard.md
```

---

## 🔧 Troubleshooting

### Issue: "ANTHROPIC_API_KEY not found"
**Solution:** Make sure you filled `.env` with your actual API key from https://console.anthropic.com/

### Issue: "Vault directory not found"
**Solution:**
```bash
# The vault already exists at:
ls -la /home/brownie/projects/personal-ai-employee/AI_Employee_Vault/
```

### Issue: "Odoo connection failed"
**Solution:**
1. Check if Odoo is running: `curl http://localhost:8069`
2. Verify credentials in `.env`
3. Or set `ODOO_ENABLED=false` to test without Odoo

### Issue: "ModuleNotFoundError"
**Solution:**
```bash
cd /home/brownie/projects/personal-ai-employee/phase-3-gold

# Install dependencies
uv sync
# or
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 📊 What Each Test Validates

| Test | What It Checks | Required |
|------|----------------|----------|
| Test 1 | Environment variables load correctly | ✅ Yes |
| Test 2 | Vault directory structure exists | ✅ Yes |
| Test 3 | Odoo connectivity | ⚠️ Only if using Odoo |
| Test 4 | Watchdog starts and monitors | ✅ Yes |
| Test 5 | Invoice approval workflow | ✅ Yes |
| Test 6 | Dashboard updates | ✅ Yes |

---

## 🎯 Success Criteria

After completing all tests, you should have:

- ✅ Watchdog running without errors
- ✅ Approval listener monitoring `/Approved/` directory
- ✅ Test invoice file moved to `/Done/`
- ✅ Logs generated in `/Logs/odoo-integration.log`
- ✅ Dashboard showing current data
- ✅ (Optional) Odoo integration working

---

## 🚀 Next Steps After Testing

1. **Create real invoice approval files** in `/Pending_Approval/`
2. **Move approved files** to `/Approved/` to trigger workflow
3. **Monitor Dashboard** for real-time financial data
4. **Check Logs** for audit trail

---

## 📝 Important Notes

1. **API Key Security:** Never commit `.env` file to git (already in .gitignore)
2. **Odoo Testing:** If you don't have Odoo, set `ODOO_ENABLED=false`
3. **Watchdog:** Press `Ctrl+C` to stop the watchdog gracefully
4. **Logs:** All operations are logged in `/Logs/odoo-integration.log`

---

**Need Help?** Check the main documentation:
- `ODOO_INTEGRATION_COMPLETE.md` - Full implementation details
- `PHASE3_COMPLETION_SUMMARY.md` - Phase 3 overview
- `.env.example` - All available configuration options
