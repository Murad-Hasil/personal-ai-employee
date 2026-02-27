---
id: "0005"
title: Instagram image upload implementation
stage: green
date: 2026-02-28
surface: agent
model: claude-sonnet-4-6
feature: 003-phase-3-gold
branch: 004-odoo-financial-integration
user: Murad Hasil
command: /sp.phr
labels: ["instagram", "image-upload", "playwright", "social-media", "automation"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - platforms/base.py
  - platforms/instagram.py
  - platforms/facebook.py
  - platforms/x_twitter.py
  - platforms/linkedin.py
  - social_executor.py
  - AI_Employee_Vault/Inbox/SOCIAL_instagram_image_template.md
tests:
  - Signature verification via inspect module (all 4 platforms pass)
---

## Prompt

Continue social media automation project - Session Summary:

✅ Completed Today (2026-02-27):
- All 3 platforms (Twitter/X, Facebook, LinkedIn) successfully tested and working
- Cookie banner handling implemented and verified
- Platform improvements done (text-based selectors, increased timeouts, debug screenshots)
- Sessions re-authenticated and saved in -session/ directories
- Final test results: All 3 platforms published successfully (08:30-08:32)

📂 Current State:
- Working directory: /home/brownie/projects/personal-ai-employee/phase-3-gold/social
- Branch: 004-odoo-financial-integration
- Executor running and monitoring /AI_Employee_Vault/Approved/
- All platforms operational with valid sessions

🎯 Next Task: Image Upload Implementation
- Instagram currently blocked (requires images for posts)
- Need to add image_path field support in YAML front-matter
- Implement file upload for all 4 platforms (Instagram priority)
- Guide ready: IMAGE_POST_GUIDE.md has complete implementation plan

📋 Files Modified (uncommitted):
- platforms/facebook.py - Cookie banner handling
- platforms/x_twitter.py - Cookie banner handling
- platforms/instagram.py - Session improvements
- Documentation: IMAGE_POST_GUIDE.md, PLATFORM_UPDATES_SUMMARY.md, TESTING_RESULTS_2026-02-27.md

Start from: Image upload implementation for Instagram (highest priority)

## Response snapshot

Implemented full image upload support across all platform publishers. Updated the abstract base class (`PlatformPublisher`) to include `Optional[Path] image_path` in both `validate_content` and `publish_post` signatures. Rewrote `InstagramPublisher` with a complete web upload flow: click New post → set file input → navigate crop/filter steps → enter caption → click Share. Updated `social_executor.py` to parse `image_path` from YAML front-matter, validate the file exists, and pass it through the pipeline. Updated Facebook, X/Twitter, and LinkedIn publishers with the new optional parameter signatures. Created an Instagram post template in the vault. All signatures verified via inspect module.

## Outcome

- ✅ Impact: Instagram is now unblocked — posts with `image_path` in YAML front-matter will upload the image through the full Instagram web flow (New post → crop → filters → caption → Share). Other platforms accept image_path as optional for future expansion.
- 🧪 Tests: Signature verification confirmed all 4 publishers implement `publish_post(content, image_path=None)` and `validate_content(content, image_path=None)` correctly. Live publish test pending (requires running executor with a real image).
- 📁 Files: 7 files modified/created across platforms/, social_executor.py, and vault Inbox template
- 🔁 Next prompts: Test Instagram live publish with a real image file; consider adding image upload support for Facebook (photo post flow); add image resize/validation utility if large images cause upload errors
- 🧠 Reflection: Instagram's file input can be set directly via Playwright's `set_input_files()` on `input[type="file"]`, bypassing the OS file picker entirely. The fallback `expect_file_chooser` context manager handles cases where the input is not pre-rendered.

## Evaluation notes (flywheel)

- Failure modes observed: Instagram's multi-step upload flow (crop → filters → caption) may break if Instagram updates their UI. Selectors are text-based for resilience but the step count is hardcoded. Also, `input[type="file"]` visibility may require JS manipulation if Instagram dynamically hides it after the New Post click.
- Graders run and results (PASS/FAIL): Signature inspection PASS; live end-to-end test PENDING
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a debug-mode flag to `publish_post` that stops after file upload and takes a screenshot, enabling step-by-step verification without completing the full post flow.
