# 📸 Image Posting Guide - Social Media Automation

**Status:** 📋 Planning / Future Implementation
**Date:** 2026-02-27

---

## 🎯 Overview

This guide explains how to post images with text on social media platforms using the AI Employee automation system.

**Current Status:**
- ✅ **Text-only posts:** Fully working on LinkedIn, Facebook, Twitter/X
- ❌ **Image posts:** Not yet implemented (coming soon)
- ⚠️ **Instagram:** Requires images (text-only not supported on web)

---

## 📝 Post File Format (With Images)

### YAML Front-matter Structure

```yaml
---
platform: linkedin          # Platform: linkedin, facebook, x, instagram
content: |                  # Post text (caption)
  Your post content here!

  Drafted by AI Employee
draft_date: 2026-02-27      # YYYY-MM-DD format
approval_status: pending    # Status: pending, approved, published
image_path: /path/to/image.jpg   # NEW: Path to image file (optional)
---
```

### Example: LinkedIn Post with Image

```markdown
---
platform: linkedin
content: |
  🎉 Excited to share our latest project milestone!

  Check out this amazing visualization of our system architecture.

  #AI #Automation #Python

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
image_path: /home/brownie/projects/images/architecture.png
---
```

### Example: Instagram Post (Requires Image)

```markdown
---
platform: instagram
content: |
  New product launch! 🚀

  Swipe to see more details.

  #ProductLaunch #Innovation

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
image_path: /home/brownie/projects/images/product.jpg
---
```

---

## 🔧 Implementation Plan

### Phase 1: YAML Parser Update

**File:** `phase-3-gold/social/utils/post_parser.py`

Add support for `image_path` field in YAML:

```python
def parse_yaml_frontmatter(file_path: Path) -> dict:
    """Parse YAML front-matter including optional image_path."""
    # ... existing code ...

    metadata = {
        'platform': data.get('platform', '').lower(),
        'content': data.get('content', '').strip(),
        'draft_date': data.get('draft_date'),
        'approval_status': data.get('approval_status'),
        'image_path': data.get('image_path'),  # NEW
    }

    return metadata
```

### Phase 2: Platform Publisher Updates

**File:** `phase-3-gold/social/platforms/base.py`

Update base class signature:

```python
def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
    """
    Publish post with optional image attachment.

    Args:
        content: Post text
        image_path: Optional path to image file

    Returns:
        Tuple of (success, screenshot_path)
    """
    pass  # To be implemented by subclasses
```

### Phase 3: LinkedIn Image Upload

**File:** `phase-3-gold/social/platforms/linkedin.py`

Add image upload workflow:

```python
def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
    # ... existing code for opening composer ...

    # NEW: If image provided, upload it
    if image_path and image_path.exists():
        print(f"[LinkedIn] Uploading image: {image_path.name}")

        # Click "Add media" button
        media_button_selectors = [
            '[aria-label="Add a photo"]',
            'button[aria-label="Add a photo"]',
            '[data-test-icon="image-medium"]'
        ]

        media_clicked = try_click_with_fallback(
            self.page,
            media_button_selectors,
            timeout_ms=5000
        )

        if media_clicked:
            # Wait for file input to appear
            self.page.wait_for_timeout(1000)

            # Find file input and upload
            file_input = self.page.query_selector('input[type="file"]')
            if file_input:
                file_input.set_input_files(str(image_path))
                print(f"[LinkedIn] Image uploaded successfully")

                # Wait for image to process
                self.page.wait_for_timeout(2000)
            else:
                print(f"[LinkedIn] ⚠️ Warning: Could not find file input")

    # ... continue with text and post ...
```

### Phase 4: Facebook Image Upload

**File:** `phase-3-gold/social/platforms/facebook.py`

Similar implementation:

```python
# Click "Photo/Video" button in composer
photo_button_selectors = [
    'text=Photo/video',
    '[aria-label="Photo/video"]',
    'div[aria-label="Photo/video"]'
]

# Upload file via input[type="file"]
file_input.set_input_files(str(image_path))
```

### Phase 5: Twitter/X Image Upload

**File:** `phase-3-gold/social/platforms/x_twitter.py`

```python
# Click "Media" button in composer
media_button_selectors = [
    '[data-testid="fileInput"]',
    '[aria-label="Add photos or video"]'
]

# Upload file
file_input.set_input_files(str(image_path))
```

### Phase 6: Instagram Image Upload (Required)

**File:** `phase-3-gold/social/platforms/instagram.py`

```python
def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
    if not image_path:
        raise DOMSelectorError(
            "Instagram requires images for posts. "
            "Please provide image_path in YAML front-matter."
        )

    # Click "New post" button
    # Upload image via file input
    # Add caption (content)
    # Click "Share"
```

---

## 🎨 Supported Image Formats

| Platform  | Supported Formats | Max Size | Recommended |
|-----------|------------------|----------|-------------|
| LinkedIn  | JPG, PNG, GIF    | 5 MB     | 1200x627 px |
| Facebook  | JPG, PNG, GIF    | 10 MB    | 1200x630 px |
| Twitter/X | JPG, PNG, GIF, WebP | 5 MB  | 1200x675 px |
| Instagram | JPG, PNG         | 8 MB     | 1080x1080 px (square) |

---

## 📋 Usage Examples

### Create Post with Image (Command Line)

```bash
cat > AI_Employee_Vault/Approved/SOCIAL_product_launch_$(date +%s).md << 'EOF'
---
platform: linkedin
content: |
  🚀 Product Launch Day!

  We're thrilled to announce our new AI-powered automation platform.

  #ProductLaunch #AI #Innovation

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
image_path: /home/brownie/projects/images/product_banner.jpg
---
EOF
```

### Create Multi-Platform Post with Image

```bash
# LinkedIn version (landscape)
cat > AI_Employee_Vault/Approved/SOCIAL_announcement_linkedin.md << 'EOF'
---
platform: linkedin
content: |
  Big announcement coming soon! 🎉

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
image_path: /home/brownie/projects/images/announcement_1200x627.jpg
---
EOF

# Instagram version (square)
cat > AI_Employee_Vault/Approved/SOCIAL_announcement_instagram.md << 'EOF'
---
platform: instagram
content: |
  Big announcement! 🎉

  #Announcement #ComingSoon

  Drafted by AI Employee
draft_date: 2026-02-27
approval_status: pending
image_path: /home/brownie/projects/images/announcement_1080x1080.jpg
---
EOF
```

---

## 🔍 Validation & Error Handling

### Image Validation

```python
def validate_image(image_path: Path, platform: str) -> Tuple[bool, str]:
    """
    Validate image file before upload.

    Checks:
    - File exists
    - Valid format (jpg, png, gif)
    - Size within limits
    - Dimensions appropriate for platform
    """
    if not image_path.exists():
        return False, f"Image file not found: {image_path}"

    # Check file size
    file_size_mb = image_path.stat().st_size / (1024 * 1024)
    max_sizes = {
        'linkedin': 5,
        'facebook': 10,
        'x': 5,
        'instagram': 8
    }

    if file_size_mb > max_sizes.get(platform, 5):
        return False, f"Image too large ({file_size_mb:.1f} MB). Max: {max_sizes[platform]} MB"

    # Check format
    valid_formats = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    if image_path.suffix.lower() not in valid_formats:
        return False, f"Invalid format: {image_path.suffix}. Supported: {valid_formats}"

    return True, ""
```

### Error Messages

```yaml
# Image not found
error_log: "Image file not found: /path/to/image.jpg"

# Image too large
error_log: "Image too large (12.5 MB). Max: 10 MB for Facebook"

# Invalid format
error_log: "Invalid format: .bmp. Supported: ['.jpg', '.png', '.gif']"

# Instagram without image
error_log: "Instagram requires images. Please provide image_path in YAML"
```

---

## 🚀 Implementation Checklist

- [ ] Update YAML parser to support `image_path` field
- [ ] Update base `publish_post()` signature with optional `image_path`
- [ ] Implement image validation utility
- [ ] Add LinkedIn image upload workflow
- [ ] Add Facebook image upload workflow
- [ ] Add Twitter/X image upload workflow
- [ ] Add Instagram image upload workflow (required)
- [ ] Update executor to pass `image_path` to publishers
- [ ] Add debug screenshots for image upload errors
- [ ] Test with various image formats and sizes
- [ ] Update SOCIAL_AUTOMATION_GUIDE.md with image examples
- [ ] Create example posts with images

---

## 📝 Notes

- **Image storage:** Images should be stored in a dedicated directory (e.g., `AI_Employee_Vault/Images/`)
- **Image processing:** Consider adding image resize/compression utilities
- **Alt text:** Future enhancement - add `image_alt_text` field for accessibility
- **Multiple images:** Future enhancement - support multiple images per post (carousel)
- **Video support:** Future enhancement - support video uploads

---

**Last Updated:** 2026-02-27
**Status:** Planning Phase
**Priority:** Medium (after platform session stabilization)
