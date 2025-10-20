"""
Upload router for handling file uploads (avatars, etc.)
"""
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from typing import Dict, Any
import logging

from ..utils.image_processor import image_processor
from ..services.user_service import UserService
from ..middleware.auth import get_current_user
from ..db.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Upload and process user avatar
    
    - Validates image format and size
    - Converts AVIF/WEBP to JPG
    - Resizes to multiple sizes
    - Auto-saves to user profile
    
    Returns URLs for all avatar sizes
    """
    try:
        # Read file content
        file_content = await file.read()
        
        # Validate image
        is_valid, error_message = image_processor.validate_image(file_content)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_message)
        
        # Process image and get URLs
        urls = image_processor.process_avatar(file_content, str(current_user.id))
        
        # Auto-update user profile with medium avatar URL
        user_service = UserService()
        await user_service.update_user_profile(
            str(current_user.id),
            {
                "profile": {
                    "avatar": urls["medium"],
                    "avatar_thumb": urls["thumb"],
                    "avatar_full": urls["full"]
                }
            }
        )
        
        # Refetch updated user
        updated_user = await user_service.get_user_by_id(str(current_user.id))
        
        logger.info(f"Avatar uploaded successfully for user {current_user.id}")
        
        return {
            "success": True,
            "message": "Avatar uploaded successfully",
            "urls": urls,
            "profile": updated_user.get_safe_data() if updated_user else None
        }
        
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload avatar")


@router.delete("/avatar")
async def delete_avatar(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Delete user avatar files
    
    Removes all avatar sizes and resets profile avatar to None
    """
    try:
        # Delete avatar files
        deleted = image_processor.delete_avatar(str(current_user.id))
        
        if deleted:
            # Update user profile to remove avatar URLs
            user_service = UserService()
            await user_service.update_user_profile(
                str(current_user.id),
                {
                    "profile": {
                        "avatar": None,
                        "avatar_thumb": None,
                        "avatar_full": None
                    }
                }
            )
            
            logger.info(f"Avatar deleted for user {current_user.id}")
            
            return {
                "success": True,
                "message": "Avatar deleted successfully"
            }
        else:
            return {
                "success": False,
                "message": "No avatar found to delete"
            }
            
    except Exception as e:
        logger.error(f"Delete error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete avatar")

