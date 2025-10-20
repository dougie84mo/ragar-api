# 🚀 Image Upload System Setup Guide

This guide will help you set up the profile picture upload system for RAGAR.

---

## 📋 Prerequisites

- Python 3.12+
- Poetry installed
- Backend server accessible

---

## 🔧 Installation Steps

### 1. Install Dependencies

```bash
cd api
poetry add pillow
# Note: python-multipart and aiofiles are already installed
```

### 2. Create Upload Directories

**Option A: Using setup script (Recommended)**
```bash
cd api
python setup_uploads.py
```

**Option B: Manual creation**
```bash
cd api
mkdir -p uploads/avatars
mkdir -p uploads/temp
```

### 3. Verify Directory Structure

Your `api/` directory should now have:
```
api/
├── app/
│   ├── routers/
│   │   ├── __init__.py
│   │   └── upload.py
│   └── utils/
│       ├── __init__.py
│       └── image_processor.py
├── uploads/          # Git-ignored
│   ├── avatars/     # User avatars stored here
│   └── temp/        # Temporary processing
├── setup_uploads.py
└── pyproject.toml
```

### 4. Update Environment Variables (Optional)

Add to your `.env` file:
```bash
# Image Upload Configuration
MAX_UPLOAD_SIZE_MB=5
JPEG_QUALITY=85
```

### 5. Restart Backend Server

```bash
cd api
poetry run uvicorn app.main:app --reload
```

---

## ✅ Verify Installation

### Test Backend Endpoint

```bash
# Health check
curl http://localhost:4000/health

# Check if static files are mounted
curl -I http://localhost:4000/uploads/
```

Expected response for static files:
- 403 Forbidden (directory listing disabled) - This is good!
- OR 404 if no files uploaded yet

### Test Upload Flow

1. Start frontend: `cd client && npm run dev`
2. Navigate to Profile page
3. Click the camera icon on profile picture
4. Select an image (JPG, PNG, WEBP, or AVIF)
5. Image should upload automatically
6. Check backend logs for confirmation
7. Verify files created in `/api/uploads/avatars/{user_id}/`

---

## 📊 Verify File Creation

After uploading an avatar:

```bash
# List user avatar directories
ls -la api/uploads/avatars/

# Check specific user's avatars (replace USER_ID)
ls -la api/uploads/avatars/USER_ID/

# Should see:
# profile_thumb.jpg (150x150)
# profile_medium.jpg (400x400)  
# profile_full.jpg (800x800)
```

### Check File Sizes

```bash
# View file sizes
du -sh api/uploads/avatars/*/

# Expected sizes per user:
# ~15-25 KB (thumb)
# ~40-60 KB (medium)
# ~80-120 KB (full)
# Total: ~135-205 KB per user
```

---

## 🐛 Troubleshooting

### Issue: Module import errors

```bash
# Rebuild Python cache
cd api
find . -type d -name "__pycache__" -exec rm -r {} +
find . -type f -name "*.pyc" -delete

# Reinstall dependencies
poetry install
```

### Issue: Upload directory not created

```bash
# Run setup script
python api/setup_uploads.py

# Or create manually with correct permissions
mkdir -p api/uploads/avatars
chmod 755 api/uploads
chmod 755 api/uploads/avatars
```

### Issue: 413 Request Entity Too Large

If using Nginx, update configuration:
```nginx
client_max_body_size 10M;
```

### Issue: Images not displaying

```bash
# Check file permissions
chmod -R 755 api/uploads/

# Verify URL is correct (check browser network tab)
# Should be: http://localhost:4000/uploads/avatars/{user_id}/profile_medium.jpg
```

### Issue: CORS errors

Verify `app/main.py` CORS settings include:
```python
allow_origins=["http://localhost:5173"]
```

---

## 🔍 Testing Checklist

- [ ] Upload JPG image ✓
- [ ] Upload PNG image (with transparency) ✓
- [ ] Upload WEBP image ✓
- [ ] Upload AVIF image ✓
- [ ] Upload oversized image (should reject) ✓
- [ ] Upload non-image file (should reject) ✓
- [ ] Verify 3 files created (thumb, medium, full) ✓
- [ ] Verify avatar displays on profile page ✓
- [ ] Verify avatar persists after page reload ✓
- [ ] Test upload without authentication (should fail) ✓

---

## 📁 File Locations

**Backend:**
- Upload handler: `api/app/routers/upload.py`
- Image processor: `api/app/utils/image_processor.py`
- Model: `api/app/db/models.py` (Profile class)
- Main app: `api/app/main.py` (StaticFiles mounted)

**Frontend:**
- Profile page: `client/src/pages/ProfilePage.tsx`
- GraphQL types: `client/src/lib/apollo.ts`

**Storage:**
- Uploaded files: `api/uploads/avatars/{user_id}/`

---

## 🎯 Next Steps

After setup is complete:

1. **Test the upload flow** thoroughly
2. **Set up backups** for `/api/uploads/` directory
3. **Monitor disk usage** as users upload avatars
4. **Plan migration to cloud** when reaching 10,000+ users (see IMAGE_UPLOAD_SYSTEM.md)

---

## 📞 Support

If you encounter issues:
1. Check logs: `api/logs/`
2. Review documentation: `api/IMAGE_UPLOAD_SYSTEM.md`
3. Verify all files are in place (see checklist above)

---

**Setup Status**: Ready for testing 🚀

