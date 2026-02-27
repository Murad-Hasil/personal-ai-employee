# Session Expired: Facebook

**Date**: 2026-02-27T06:30:43.228274
**Status**: ❌ Authentication required

## Issue

Your Facebook session has expired and the social media executor cannot publish posts.

## Action Required

1. Run the session initialization script:
   ```bash
   cd phase-3-gold/social
   python auth_social.py
   ```

2. Log in to Facebook when prompted

3. Once session is refreshed, the pending post will be automatically retried

## Pending Post

File: `SOCIAL_facebook_test_1772155812.md`

The post remains in `/Approved/` and will be processed once you refresh the session.
