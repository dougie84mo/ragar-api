import requests
import json

def promote_to_admin():
    """Promote the user to admin using the bootstrap endpoint"""
    
    url = "http://localhost:4000/api/bootstrap/admin"
    
    # User credentials
    email = "douglasrich9215@gmail.com"
    password = "YOUR_PASSWORD_HERE"  # Replace with actual password
    
    print(f"🔧 Promoting {email} to ADMIN role...")
    
    data = {
        "email": email,
        "password": password
    }
    
    try:
        response = requests.post(url, data=data)
        print(f"📊 Status Code: {response.status_code}")
        result = response.json()
        print(f"📄 Response: {json.dumps(result, indent=2)}")
        
        if response.status_code == 200 and result.get("success"):
            print("✅ User successfully promoted to ADMIN!")
            return True
        else:
            print(f"❌ Promotion failed: {result}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    promote_to_admin()