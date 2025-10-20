#!/usr/bin/env python3
"""
Setup script for upload directories and structure.
Run this before starting the server for the first time.
"""
from pathlib import Path
import os

def setup_upload_directories():
    """Create necessary upload directories"""
    base_dir = Path(__file__).parent
    
    directories = [
        base_dir / "uploads",
        base_dir / "uploads" / "avatars",
        base_dir / "uploads" / "temp",
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Create .gitkeep files to preserve directory structure
    gitkeep_dirs = [
        base_dir / "uploads" / "avatars",
        base_dir / "uploads" / "temp",
    ]
    
    for directory in gitkeep_dirs:
        gitkeep = directory / ".gitkeep"
        gitkeep.touch()
        print(f"✅ Created .gitkeep: {gitkeep}")
    
    print("\n✅ Upload directory structure created successfully!")
    print("\nDirectory structure:")
    print("uploads/")
    print("├── avatars/     # User profile pictures")
    print("└── temp/        # Temporary upload processing")

if __name__ == "__main__":
    setup_upload_directories()

