import asyncio
import sys
import os
import requests
import json

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

async def test_training_datasets_api():
    """Test the training datasets API endpoint to see what's causing 400 errors"""
    
    base_url = "http://localhost:4000"
    
    print("🧪 Testing Training Datasets API")
    print("=" * 40)
    
    # First, let's test without authentication to see the error
    print("1. Testing without authentication...")
    try:
        response = requests.get(f"{base_url}/api/admin/training/datasets")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n2. Testing the GET request with query parameters...")
    try:
        # Test with some query parameters
        params = {
            "limit": 10,
            "offset": 0
        }
        response = requests.get(f"{base_url}/api/admin/training/datasets", params=params)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n3. Testing with authentication...")
    
    # We need to get a JWT token first
    print("   a) Getting JWT token via login...")
    login_data = {
        "query": """
        mutation Login($input: LoginInput!) {
          login(input: $input) {
            success
            token
            error
          }
        }
        """,
        "variables": {
            "input": {
                "email": "douglasrich9215@gmail.com",
                "password": "test123"  # placeholder - replace with actual if needed
            }
        }
    }
    
    try:
        login_response = requests.post(f"{base_url}/graphql", json=login_data)
        login_result = login_response.json()
        
        if login_result.get("data", {}).get("login", {}).get("success"):
            token = login_result["data"]["login"]["token"]
            print("   ✅ Got JWT token!")
            
            # Now test the training datasets API with auth
            print("   b) Testing training datasets with auth...")
            headers = {"Authorization": f"Bearer {token}"}
            
            response = requests.get(f"{base_url}/api/admin/training/datasets", headers=headers)
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text}")
            
        else:
            print(f"   ❌ Login failed: {login_result}")
            
    except Exception as e:
        print(f"   Error during auth test: {e}")
    
    print("\n4. Testing direct service import...")
    try:
        from app.services.admin_training_service import AdminTrainingService
        from app.db.models import TrainingDataType, ContentCategory, GameProvider
        
        print("   ✅ AdminTrainingService imported successfully")
        print("   ✅ Enums imported successfully")
        
        # Test enum conversion
        print("   Testing enum conversions...")
        print(f"   GameProvider values: {[e.value for e in GameProvider]}")
        print(f"   TrainingDataType values: {[e.value for e in TrainingDataType]}")
        print(f"   ContentCategory values: {[e.value for e in ContentCategory]}")
        
    except Exception as e:
        print(f"   ❌ Import error: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")

if __name__ == "__main__":
    asyncio.run(test_training_datasets_api())