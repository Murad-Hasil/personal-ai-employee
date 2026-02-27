#!/usr/bin/env python3
"""Manual test to debug Twitter/X posting"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from platforms.x_twitter import XPublisher

# Test Twitter/X
vault_dir = Path("../../AI_Employee_Vault")
session_dir = Path("x-session")

print("="*60)
print(" Manual Twitter/X Test")
print("="*60)

publisher = XPublisher(session_dir, vault_dir)

content = """Fresh manual test! 🚀

Drafted by AI Employee"""

print(f"\nContent: {content}")
print(f"Length: {len(content)} chars")
print("\nAttempting to publish...")

try:
    with publisher:
        success, screenshot_path = publisher.publish_post(content)

        if success:
            print(f"\n✅ SUCCESS!")
            print(f"Screenshot: {screenshot_path}")
        else:
            print(f"\n❌ FAILED")
            print(f"Screenshot: {screenshot_path}")
except Exception as e:
    print(f"\n❌ EXCEPTION: {e}")
    import traceback
    traceback.print_exc()
