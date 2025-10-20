"""
Image processing utilities for avatar uploads.
Handles image conversion, resizing, and optimization.
"""
import io
import os
from pathlib import Path
from typing import Dict, Tuple, Optional
from PIL import Image, ImageOps
import logging

logger = logging.getLogger(__name__)

# Configuration
UPLOAD_DIR = Path("uploads/avatars")
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "AVIF"}
AVATAR_SIZES = {
    "thumb": (150, 150),
    "medium": (400, 400),
    "full": (800, 800)
}
JPEG_QUALITY = 85
MAX_FILE_SIZE_MB = 5


class ImageProcessor:
    """Handles image processing for avatar uploads"""
    
    def __init__(self, upload_dir: Path = UPLOAD_DIR):
        self.upload_dir = upload_dir
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_image(self, file_content: bytes) -> Tuple[bool, Optional[str]]:
        """
        Validate image file
        
        Args:
            file_content: Raw file bytes
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file size
        size_mb = len(file_content) / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            return False, f"File too large. Maximum size is {MAX_FILE_SIZE_MB}MB"
        
        # Try to open image
        try:
            img = Image.open(io.BytesIO(file_content))
            img.verify()  # Verify it's actually an image
            
            # Check format
            if img.format not in ALLOWED_FORMATS:
                return False, f"Invalid format. Allowed: {', '.join(ALLOWED_FORMATS)}"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Image validation error: {e}")
            return False, "Invalid image file"
    
    def process_avatar(
        self, 
        file_content: bytes, 
        user_id: str
    ) -> Dict[str, str]:
        """
        Process avatar image: convert, resize, and save
        
        Args:
            file_content: Raw image bytes
            user_id: User ID for directory organization
            
        Returns:
            Dictionary with URLs for each size
        """
        try:
            # Open image
            img = Image.open(io.BytesIO(file_content))
            
            # Auto-rotate based on EXIF data
            img = ImageOps.exif_transpose(img)
            
            # Convert AVIF/WEBP to RGB for JPG, handle PNG transparency
            if img.format in ["AVIF", "WEBP"] or img.mode == "RGBA":
                # Create white background for transparency
                if img.mode in ("RGBA", "LA", "P"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
                    img = background
                else:
                    img = img.convert("RGB")
            elif img.mode != "RGB":
                img = img.convert("RGB")
            
            # Create user directory
            user_dir = self.upload_dir / user_id
            user_dir.mkdir(parents=True, exist_ok=True)
            
            # Process and save each size
            urls = {}
            for size_name, dimensions in AVATAR_SIZES.items():
                # Create a copy for this size
                img_copy = img.copy()
                
                # Resize to square (crop to center if needed)
                img_copy = self._resize_square(img_copy, dimensions[0])
                
                # Save as JPEG
                filename = f"profile_{size_name}.jpg"
                filepath = user_dir / filename
                img_copy.save(
                    filepath,
                    "JPEG",
                    quality=JPEG_QUALITY,
                    optimize=True
                )
                
                # Generate URL path
                urls[size_name] = f"/uploads/avatars/{user_id}/{filename}"
            
            logger.info(f"Successfully processed avatar for user {user_id}")
            return urls
            
        except Exception as e:
            logger.error(f"Error processing avatar: {e}")
            raise ValueError(f"Failed to process image: {str(e)}")
    
    def _resize_square(self, img: Image.Image, size: int) -> Image.Image:
        """
        Resize image to square, maintaining aspect ratio and cropping
        
        Args:
            img: PIL Image object
            size: Target size (width and height)
            
        Returns:
            Resized square image
        """
        # Get current dimensions
        width, height = img.size
        
        # Determine the smaller dimension
        min_dim = min(width, height)
        
        # Calculate crop box to center
        left = (width - min_dim) // 2
        top = (height - min_dim) // 2
        right = left + min_dim
        bottom = top + min_dim
        
        # Crop to square
        img = img.crop((left, top, right, bottom))
        
        # Resize to target size
        img = img.resize((size, size), Image.Resampling.LANCZOS)
        
        return img
    
    def delete_avatar(self, user_id: str) -> bool:
        """
        Delete all avatar sizes for a user
        
        Args:
            user_id: User ID
            
        Returns:
            True if deleted, False if not found
        """
        try:
            user_dir = self.upload_dir / user_id
            if user_dir.exists():
                for size_name in AVATAR_SIZES.keys():
                    filepath = user_dir / f"profile_{size_name}.jpg"
                    if filepath.exists():
                        filepath.unlink()
                
                # Remove directory if empty
                if not any(user_dir.iterdir()):
                    user_dir.rmdir()
                
                logger.info(f"Deleted avatar for user {user_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error deleting avatar: {e}")
            return False
    
    def avatar_exists(self, user_id: str, size: str = "medium") -> bool:
        """
        Check if avatar exists for user
        
        Args:
            user_id: User ID
            size: Avatar size to check
            
        Returns:
            True if exists
        """
        filepath = self.upload_dir / user_id / f"profile_{size}.jpg"
        return filepath.exists()
    
    def get_avatar_path(self, user_id: str, size: str = "medium") -> Optional[Path]:
        """
        Get filesystem path for avatar
        
        Args:
            user_id: User ID
            size: Avatar size
            
        Returns:
            Path object or None if not found
        """
        filepath = self.upload_dir / user_id / f"profile_{size}.jpg"
        return filepath if filepath.exists() else None


# Singleton instance
image_processor = ImageProcessor()

