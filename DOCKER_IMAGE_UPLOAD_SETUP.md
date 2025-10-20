# 🐳 Docker Setup for Image Upload System

This guide covers setting up the profile picture upload system in Docker containers.

---

## 📋 Changes Made

### 1. **Dockerfile Updates**
- Added Pillow system dependencies: `libjpeg-dev`, `zlib1g-dev`, `libpng-dev`
- Created `/app/uploads/avatars` directory in container
- Set proper permissions for `ragar` user

### 2. **docker-compose.yml Updates**
- Added volume mount: `./api/uploads:/app/uploads`
- This persists uploaded images on the host machine

### 3. **New Dependencies**
- `pillow = "^10.1.0"` added to `pyproject.toml`

---

## 🚀 Setup Steps

### Step 1: Create Uploads Directory on Host

```bash
# Create the uploads directory structure on your host machine
mkdir -p api/uploads/avatars
chmod -R 755 api/uploads
```

### Step 2: Rebuild Docker Container

The container needs to be rebuilt to install Pillow and its system dependencies:

```bash
# Stop the current container
docker compose down

# Rebuild the container with new dependencies
docker compose build --no-cache

# Start the container
docker compose up -d
```

**Note**: The `--no-cache` flag ensures all changes are picked up.

### Step 3: Verify Container is Running

```bash
# Check container status
docker compose ps

# Should show:
# NAME   IMAGE   STATUS   PORTS
# api    ...     Up       127.0.0.1:4000->8000/tcp
```

### Step 4: Check Container Logs

```bash
# View logs to confirm server started successfully
docker compose logs -f api

# Look for:
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Application startup complete.
```

### Step 5: Test the Upload Endpoint

```bash
# From your host machine
curl http://localhost:4000/api/upload/avatar

# Expected response (401 Unauthorized):
# {"detail":"Not authenticated"}

# This means the endpoint exists and is working!
```

---

## 🔍 Troubleshooting

### Issue: "ERR_CONNECTION_REFUSED"

**Check if container is running:**
```bash
docker compose ps
```

**Check container logs for errors:**
```bash
docker compose logs api
```

**Common causes:**
- Container failed to start due to import errors
- Port 4000 is already in use
- pyproject.toml not updated with Pillow

### Issue: Import errors for Pillow

**Rebuild without cache:**
```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

### Issue: Permission denied on /app/uploads

**Check directory ownership in container:**
```bash
docker compose exec api ls -la /app/uploads
# Should be owned by 'ragar' user
```

**Fix permissions:**
```bash
docker compose exec api chown -R ragar:ragar /app/uploads
```

### Issue: Images not persisting after container restart

**Verify volume mount:**
```bash
docker compose config | grep -A 5 volumes

# Should show:
# volumes:
#   - ./api/uploads:/app/uploads
```

**Check host directory:**
```bash
ls -la api/uploads/avatars/
# Should show user directories with uploaded images
```

---

## 📂 File Locations

### In Container:
- Upload endpoint: `/app/app/routers/upload.py`
- Image processor: `/app/app/utils/image_processor.py`
- Uploads storage: `/app/uploads/avatars/`

### On Host (Mounted):
- Uploads directory: `./api/uploads/avatars/`
- This directory persists even when container is recreated

---

## ✅ Verification Checklist

After rebuilding and starting:

- [ ] Container is running: `docker compose ps`
- [ ] No errors in logs: `docker compose logs api`
- [ ] Upload endpoint responds: `curl http://localhost:4000/api/upload/avatar`
- [ ] Uploads directory exists: `ls api/uploads/avatars/`
- [ ] Test upload from frontend
- [ ] Verify files created in `api/uploads/avatars/{user_id}/`
- [ ] Images persist after: `docker compose restart api`

---

## 🔄 Quick Rebuild Commands

### Full Rebuild (Use this now):
```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

### Quick Restart (for code changes):
```bash
docker compose restart api
```

### View Live Logs:
```bash
docker compose logs -f api
```

---

## 💡 Development Workflow

After this initial setup:

1. **Code changes**: Container auto-reloads (uvicorn --reload)
2. **Dependency changes**: Need to rebuild (`docker compose build`)
3. **Uploaded images**: Persist in `./api/uploads/` on host
4. **Database changes**: May need to restart container

---

## 🎯 Next Steps

1. Run the rebuild commands above
2. Check container logs for any errors
3. Test image upload from Profile page
4. Verify files are created in `./api/uploads/avatars/`

---

**Status**: Ready for Docker rebuild 🐳

