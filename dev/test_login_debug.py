import requests
import json

# Simple test to see what happens during login
url = "http://localhost:4000/graphql"

# Test with the credentials you just registered with
login_mutation = """
mutation TestLogin($input: LoginInput!) {
  login(input: $input) {
    success
    token
    refreshToken
    user {
      id
      username
      email
    }
    error
  }
}
"""

# Use the actual credentials you registered with
test_email = "douglasrich9215@gmail.com"
test_password = input("Enter the password you registered with: ")

print(f"🧪 Testing login with email: {test_email}")

variables = {
    "input": {
        "email": test_email,
        "password": test_password
    }
}

payload = {
    "query": login_mutation,
    "variables": variables
}

try:
    print("📡 Sending login request...")
    response = requests.post(url, json=payload)
    print(f"📊 Status Code: {response.status_code}")
    result = response.json()
    print(f"📄 Response: {json.dumps(result, indent=2)}")
    
    # Check if login was successful
    if result.get("data", {}).get("login", {}).get("success"):
        print("✅ Login successful!")
    else:
        error_msg = result.get("data", {}).get("login", {}).get("error", "Unknown error")
        print(f"❌ Login failed: {error_msg}")
        
except Exception as e:
    print(f"❌ Request failed: {e}")

print("\n🔍 Check your backend console for debug messages starting with '🔐 LOGIN DEBUG:'")