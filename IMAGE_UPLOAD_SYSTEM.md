# 🖼️ RAGAR Image Upload System
## Profile Picture Management - Local File Storage Implementation

### 📋 Overview

This document describes RAGAR's profile picture upload system using server-side processing with local file storage. This is a production-ready solution for development and small-to-medium scale deployments, with a clear migration path to cloud storage (Option 3) when needed.

---

## 🏗️ Architecture

### Components
1. **Frontend Upload**: React component with file validation and preview
2. **Backend Processing**: FastAPI endpoint with Pillow image processing
3. **Storage**: Local filesystem with organized directory structure
4. **Serving**: FastAPI StaticFiles middleware for image delivery
5. **Database**: MongoDB stores only the URL path

### Data Flow
```
User selects image
    ↓
Frontend validation (size, type)
    ↓
Upload to /api/upload-avatar
    ↓
Backend processes:
  - Validates file type
  - Converts AVIF/WEBP → JPG
  - Resizes to multiple sizes
  - Saves to /uploads/avatars/{user_id}/
    ↓
Returns URL paths
    ↓
Auto-updates user profile via GraphQL
```

---

## 📁 Directory Structure

```
/srv/api/
├── uploads/              # Main upload directory (git-ignored)
│   └── avatars/         # Profile pictures
│       └── {user_id}/   # Per-user directory
│           ├── profile_thumb.jpg   (150x150)
│           ├── profile_medium.jpg  (400x400)
│           └── profile_full.jpg    (800x800)
├── app/
│   ├── routers/
│   │   └── upload.py    # Upload endpoint
│   └── utils/
│       └── image_processor.py  # Image processing utilities
└── .gitignore           # Excludes /uploads/ directory
```

---

## 🔧 Configuration

### Environment Variables (.env)
```bash
# Image Upload Settings
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE_MB=5
ALLOWED_IMAGE_FORMATS=jpg,jpeg,png,webp,avif
AVATAR_SIZES=150,400,800
JPEG_QUALITY=85
```

### Dependencies (pyproject.toml)
```toml
[tool.poetry.dependencies]
pillow = "^10.1.0"           # Image processing
python-multipart = "^0.0.6"  # File uploads
aiofiles = "^23.2.1"         # Async file operations
```

---

## 🎯 Image Processing Rules

### Supported Input Formats
- ✅ JPG/JPEG
- ✅ PNG (with transparency → white background)
- ✅ WEBP (converted to JPG)
- ✅ AVIF (converted to JPG)
- ❌ GIF (not supported for profiles)
- ❌ SVG (security risk)

### Output Specifications
| Size | Dimensions | Use Case | Quality |
|------|------------|----------|---------|
| Thumb | 150x150 | Thumbnails, lists | 85% |
| Medium | 400x400 | Profile display | 85% |
| Full | 800x800 | High-res display | 85% |

### Processing Steps
1. **Validation**: Check file size (max 5MB) and format
2. **Conversion**: AVIF/WEBP → JPG, PNG transparency → white background
3. **Orientation**: Auto-rotate based on EXIF data
4. **Resize**: Maintain aspect ratio, crop to square
5. **Optimize**: Compress to target quality (85%)
6. **Save**: Store as JPG in user directory

---

## 🔒 Security Considerations

### File Validation
```python
- Check magic bytes (not just extension)
- Validate file size before processing
- Sanitize filenames
- Use UUID-based paths (not user-supplied names)
- Limit upload rate per user
```

### Storage Security
```python
- Files stored outside web root
- Served through controlled endpoint
- User-specific directories (no cross-access)
- Regular cleanup of orphaned files
```

### Attack Prevention
- ✅ File type validation (magic bytes)
- ✅ Size limits enforced
- ✅ No executable files allowed
- ✅ Sanitized file paths
- ✅ Rate limiting on upload endpoint

---

## 📡 API Endpoints

### Upload Avatar
```http
POST /api/upload-avatar
Content-Type: multipart/form-data
Authorization: Bearer {token}

Body:
  file: <binary image data>

Response 200:
{
  "success": true,
  "urls": {
    "thumb": "/uploads/avatars/{user_id}/profile_thumb.jpg",
    "medium": "/uploads/avatars/{user_id}/profile_medium.jpg",
    "full": "/uploads/avatars/{user_id}/profile_full.jpg"
  },
  "updated_profile": { ... }
}

Response 400:
{
  "success": false,
  "error": "Invalid file format"
}
```

### Serve Avatar
```http
GET /uploads/avatars/{user_id}/profile_{size}.jpg

Response 200: <image/jpeg>
Response 404: Default avatar placeholder
```

---

## 💾 Database Schema

### User.profile.avatar
```python
# Before (Base64):
profile.avatar = "data:image/jpeg;base64,/9j/4AAQ..."

# After (URL Path):
profile.avatar = "/uploads/avatars/{user_id}/profile_medium.jpg"

# Multiple sizes stored in profile object:
profile.avatar = "/uploads/avatars/{user_id}/profile_medium.jpg"
profile.avatar_thumb = "/uploads/avatars/{user_id}/profile_thumb.jpg"
profile.avatar_full = "/uploads/avatars/{user_id}/profile_full.jpg"
```

---

## 🚀 Deployment Considerations

### Development
```bash
# Start server (auto-creates /uploads directory)
poetry run uvicorn app.main:app --reload

# Uploads stored in: /srv/api/uploads/
```

### Production (Nginx)
```nginx
# Serve static uploads directly via Nginx
location /uploads/ {
    alias /srv/api/uploads/;
    expires 30d;
    add_header Cache-Control "public, immutable";
    access_log off;
}

# Proxy API requests to FastAPI
location /api/ {
    proxy_pass http://localhost:4000;
}
```

### Docker
```dockerfile
# Mount uploads as volume for persistence
volumes:
  - ./uploads:/app/uploads
```

---

## 🔄 Backup Strategy

### Daily Backups
```bash
#!/bin/bash
# backup-avatars.sh
DATE=$(date +%Y%m%d)
tar -czf "/backups/avatars-$DATE.tar.gz" /srv/api/uploads/avatars/

# Keep last 30 days
find /backups -name "avatars-*.tar.gz" -mtime +30 -delete
```

### Restoration
```bash
tar -xzf /backups/avatars-20241009.tar.gz -C /srv/api/
```

---

## 📊 Storage Estimates

### Per User
- Thumb (150x150): ~15-25 KB
- Medium (400x400): ~40-60 KB  
- Full (800x800): ~80-120 KB
- **Total per user**: ~135-205 KB

### Scaling
| Users | Storage | Monthly Growth |
|-------|---------|----------------|
| 100 | ~20 MB | ~2 MB |
| 1,000 | ~200 MB | ~20 MB |
| 10,000 | ~2 GB | ~200 MB |
| 100,000 | ~20 GB | ~2 GB |

---

## 🔄 Migration to Cloud (Option 3)

### When to Migrate
- [ ] 10,000+ active users
- [ ] Multiple server instances (horizontal scaling)
- [ ] Need for global CDN distribution
- [ ] Storage costs become manageable ($20/month acceptable)

### Migration Steps
1. Install AWS SDK: `poetry add boto3`
2. Configure S3 bucket or Cloudflare R2
3. Update `image_processor.py` to upload to cloud
4. Migrate existing images with script
5. Update URLs in database
6. Keep local storage as fallback

### Migration Script Template
```python
async def migrate_to_s3():
    users = await User.find_all().to_list()
    for user in users:
        if user.profile.avatar.startswith("/uploads/"):
            # Upload local file to S3
            # Update user.profile.avatar with S3 URL
            # Delete local file
```

---

## 🛠️ Maintenance

### Cleanup Orphaned Files
```python
# Remove avatars for deleted users
async def cleanup_orphaned_avatars():
    avatar_dirs = os.listdir("/srv/api/uploads/avatars/")
    for user_id in avatar_dirs:
        user = await User.get(user_id)
        if not user or not user.is_active:
            shutil.rmtree(f"/srv/api/uploads/avatars/{user_id}")
```

### Monitor Storage
```bash
# Check disk usage
du -sh /srv/api/uploads/avatars/

# Count avatar sets
ls -1 /srv/api/uploads/avatars/ | wc -l
```

---

## 🧪 Testing

### Manual Testing
1. Upload JPG → Should save 3 sizes
2. Upload PNG with transparency → Should convert to JPG with white background
3. Upload WEBP → Should convert to JPG
4. Upload AVIF → Should convert to JPG
5. Upload oversized image (10MB) → Should reject
6. Upload non-image file → Should reject

### Automated Tests
```python
def test_avatar_upload():
    # Test valid upload
    # Test format conversion
    # Test size limits
    # Test unauthorized access
    # Test concurrent uploads
```

---

## 📝 TODO / Future Enhancements

- [ ] **Auto-crop detection**: Smart cropping around faces
- [ ] **Image moderation**: Inappropriate content detection
- [ ] **Progressive upload**: Chunked uploads for large files
- [ ] **Lazy loading**: Blur-up technique with tiny placeholders
- [ ] **Format negotiation**: Serve WebP to supporting browsers
- [ ] **Background removal**: Optional background removal for profiles
- [ ] **Admin tools**: Bulk image processing/optimization
- [ ] **Analytics**: Track upload success rate, format distribution

---

## 🐛 Troubleshooting

### Common Issues

**Issue**: Images not displaying
```bash
# Check file exists
ls -la /srv/api/uploads/avatars/{user_id}/

# Check permissions
chmod -R 755 /srv/api/uploads/
```

**Issue**: Upload fails with 413 Entity Too Large
```python
# Increase Nginx client_max_body_size
client_max_body_size 10M;
```

**Issue**: Disk space full
```bash
# Check disk usage
df -h /srv/api/uploads/

# Clean up old files
find /srv/api/uploads/avatars/ -type f -mtime +365 -delete
```

---

## 📚 References

- [Pillow Documentation](https://pillow.readthedocs.io/)
- [FastAPI File Uploads](https://fastapi.tiangolo.com/tutorial/request-files/)
- [Image Optimization Best Practices](https://web.dev/fast/#optimize-your-images)

---

## 📧 Support

For questions or issues with the image upload system:
- Check logs: `/srv/api/logs/upload.log`
- Review this documentation
- Contact: dev@ragar.ai

---

**Status**: ✅ Implemented  
**Version**: 1.0.0  
**Last Updated**: 2024-10-09  
**Maintained By**: RAGAR Development Team

