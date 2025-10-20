#!/usr/bin/env python3
"""
Database sanitization script to clean phone numbers.
Removes all non-digit characters from phone numbers in the database.
"""

import asyncio
import re
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import models
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.models import User

async def sanitize_phone_numbers():
    """Sanitize all phone numbers in the database"""
    
    # Initialize database connection
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    database_name = os.getenv("DATABASE_NAME", "ragar_db")
    
    client = AsyncIOMotorClient(mongodb_url)
    database = client[database_name]
    
    # Initialize Beanie
    await init_beanie(database=database, document_models=[User])
    
    print("🔧 Starting phone number sanitization...")
    
    # Find all users with phone numbers
    users = await User.find_all().to_list()
    
    updated_count = 0
    
    for user in users:
        if (user.settings and 
            user.settings.communication and 
            user.settings.communication.phone_number):
            
            original_phone = user.settings.communication.phone_number
            
            # Extract only digits
            digits_only = re.sub(r'\D', '', original_phone)
            
            # Format as US phone number if it has 11 digits and starts with 1
            if len(digits_only) == 11 and digits_only.startswith('1'):
                formatted_phone = f"{digits_only[0]}-({digits_only[1:4]})-{digits_only[4:7]}-{digits_only[7:11]}"
            elif len(digits_only) == 10:
                # Add country code 1 for 10-digit numbers
                formatted_phone = f"1-({digits_only[0:3]})-{digits_only[3:6]}-{digits_only[6:10]}"
            elif digits_only:
                # Keep digits but don't format if not standard US number
                formatted_phone = digits_only
            else:
                # Empty phone number
                formatted_phone = ""
            
            # Update if changed
            if original_phone != formatted_phone:
                print(f"📱 User {user.username}: '{original_phone}' → '{formatted_phone}'")
                user.settings.communication.phone_number = formatted_phone
                await user.save()
                updated_count += 1
    
    print(f"✅ Sanitization complete! Updated {updated_count} phone numbers.")
    
    # Close database connection
    client.close()

if __name__ == "__main__":
    asyncio.run(sanitize_phone_numbers())
