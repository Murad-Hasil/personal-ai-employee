# Session Expired: Linkedin

**Date**: 2026-02-27T05:37:16.933185
**Status**: ❌ Authentication required

## Issue

Your Linkedin session has expired and the social media executor cannot publish posts.

## Action Required

1. Run the session initialization script:
   ```bash
   cd phase-3-gold/social
   python auth_social.py
   ```

2. Log in to Linkedin when prompted

3. Once session is refreshed, the pending post will be automatically retried

## Pending Post

File: `SOCIAL_linkedin_test_1772152611.md`

The post remains in `/Approved/` and will be processed once you refresh the session.
