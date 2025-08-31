import asyncio
from backend.app.db.client import init_database
from backend.app.db.models import User

async def check_user_in_db():
    """Check if the user exists in the database and print details"""
    
    # Initialize database connection
    await init_database()
    
    # Check for the user
    email = "douglasrich9215@gmail.com"
    print(f"🔍 Searching for user with email: {email}")
    
    user = await User.find_one({"email": email})
    
    if user:
        print(f"✅ User found in database!")
        print(f"📧 Email: {user.email}")
        print(f"👤 Username: {user.username}")
        print(f"🆔 ID: {user.id}")
        print(f"🔑 Password (hashed): {user.password[:20]}...")
        print(f"✅ Is Active: {user.is_active}")
        print(f"📧 Email Verified: {user.email_verified}")
        print(f"👤 First Name: {user.first_name}")
        print(f"👤 Last Name: {user.last_name}")
        print(f"🏷️ Role: {user.role}")
        print(f"📅 Created: {user.created_at}")
        print(f"🕐 Last Login: {user.last_login}")
        
        # Test get_safe_data method
        try:
            safe_data = user.get_safe_data()
            print(f"✅ get_safe_data() works:")
            print(f"   - Keys: {list(safe_data.keys())}")
            print(f"   - ID: {safe_data.get('id')}")
            print(f"   - Email: {safe_data.get('email')}")
            print(f"   - Username: {safe_data.get('username')}")
        except Exception as e:
            print(f"❌ get_safe_data() failed: {e}")
        
        return user
    else:
        print(f"❌ No user found with email: {email}")
        
        # Check all users in database
        all_users = await User.find_all().to_list()
        print(f"📊 Total users in database: {len(all_users)}")
        for u in all_users:
            print(f"   - {u.email} ({u.username})")
        
        return None

if __name__ == "__main__":
    asyncio.run(check_user_in_db())