#!/usr/bin/env python3
"""
Cleanup script for orphaned avatar files.
Run periodically to remove avatars for deleted/inactive users.
"""
import asyncio
import os
import shutil
from pathlib import Path
import sys

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.client import init_database
from app.db.models import User


async def cleanup_orphaned_avatars(dry_run: bool = True):
    """
    Remove avatar files for users that no longer exist or are inactive
    
    Args:
        dry_run: If True, only report what would be deleted without deleting
    """
    await init_database()
    
    uploads_dir = Path(__file__).parent.parent / "uploads" / "avatars"
    
    if not uploads_dir.exists():
        print("❌ Uploads directory not found")
        return
    
    # Get all user directories
    user_dirs = [d for d in uploads_dir.iterdir() if d.is_dir()]
    
    print(f"🔍 Found {len(user_dirs)} avatar directories")
    
    deleted_count = 0
    kept_count = 0
    errors = []
    
    for user_dir in user_dirs:
        user_id = user_dir.name
        
        try:
            # Check if user exists and is active
            user = await User.get(user_id)
            
            if user and user.is_active:
                kept_count += 1
                print(f"✅ Keeping avatars for user {user_id} ({user.username})")
            else:
                # User exists but is inactive
                if dry_run:
                    print(f"🔶 Would delete avatars for inactive user {user_id}")
                else:
                    shutil.rmtree(user_dir)
                    print(f"🗑️  Deleted avatars for inactive user {user_id}")
                deleted_count += 1
                
        except Exception as e:
            # User doesn't exist in database
            if dry_run:
                print(f"🔶 Would delete orphaned avatars for non-existent user {user_id}")
            else:
                try:
                    shutil.rmtree(user_dir)
                    print(f"🗑️  Deleted orphaned avatars for user {user_id}")
                except Exception as del_error:
                    errors.append(f"Error deleting {user_id}: {del_error}")
                    print(f"❌ Error deleting {user_id}: {del_error}")
            deleted_count += 1
    
    # Summary
    print("\n" + "="*50)
    print("📊 Cleanup Summary")
    print("="*50)
    print(f"Total directories scanned: {len(user_dirs)}")
    print(f"Kept (active users): {kept_count}")
    print(f"{'Would delete' if dry_run else 'Deleted'} (orphaned/inactive): {deleted_count}")
    
    if errors:
        print(f"\n⚠️  Errors encountered: {len(errors)}")
        for error in errors:
            print(f"  - {error}")
    
    if dry_run:
        print("\n💡 This was a DRY RUN. No files were actually deleted.")
        print("   Run with --execute to actually delete files.")
    else:
        print("\n✅ Cleanup completed!")


async def get_storage_stats():
    """Get storage statistics for uploaded avatars"""
    uploads_dir = Path(__file__).parent.parent / "uploads" / "avatars"
    
    if not uploads_dir.exists():
        print("❌ Uploads directory not found")
        return
    
    total_size = 0
    user_count = 0
    file_count = 0
    
    for user_dir in uploads_dir.iterdir():
        if user_dir.is_dir():
            user_count += 1
            for file in user_dir.iterdir():
                if file.is_file():
                    total_size += file.stat().st_size
                    file_count += 1
    
    # Convert to readable format
    size_mb = total_size / (1024 * 1024)
    avg_per_user = total_size / user_count if user_count > 0 else 0
    avg_per_user_kb = avg_per_user / 1024
    
    print("📊 Avatar Storage Statistics")
    print("="*50)
    print(f"Users with avatars: {user_count}")
    print(f"Total files: {file_count}")
    print(f"Total storage: {size_mb:.2f} MB")
    print(f"Average per user: {avg_per_user_kb:.2f} KB")
    print(f"Expected files per user: 3 (thumb, medium, full)")
    
    if user_count > 0:
        print(f"\n📈 Projections:")
        print(f"  - 1,000 users: ~{(avg_per_user * 1000) / (1024*1024):.2f} MB")
        print(f"  - 10,000 users: ~{(avg_per_user * 10000) / (1024*1024):.2f} MB")
        print(f"  - 100,000 users: ~{(avg_per_user * 100000) / (1024*1024):.2f} GB")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Cleanup orphaned avatar files")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually delete files (default is dry-run)"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show storage statistics only"
    )
    
    args = parser.parse_args()
    
    if args.stats:
        asyncio.run(get_storage_stats())
    else:
        dry_run = not args.execute
        if dry_run:
            print("🔍 Running in DRY RUN mode...")
            print("   No files will be deleted. Use --execute to delete files.\n")
        else:
            print("⚠️  EXECUTING CLEANUP - Files will be deleted!\n")
        
        asyncio.run(cleanup_orphaned_avatars(dry_run=dry_run))

