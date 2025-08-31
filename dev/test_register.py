import requests
import json

# Test user registration and then login
url = "http://localhost:4000/graphql"

# Registration mutation
register_mutation = """
mutation TestRegister($input: RegisterInput!) {
  register(input: $input) {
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

# Login mutation  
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

# Test credentials
test_email = "debug@test.com"
test_password = "TestPass123!"
test_username = "debuguser"

print("🧪 Testing Registration...")
register_variables = {
    "input": {
        "email": test_email,
        "username": test_username,
        "password": test_password
    }
}

register_payload = {
    "query": register_mutation,
    "variables": register_variables
}

try:
    response = requests.post(url, json=register_payload)
    print(f"Registration Status: {response.status_code}")
    register_result = response.json()
    print(f"Registration Response: {json.dumps(register_result, indent=2)}")
    
    # If registration successful, test login
    if register_result.get("data", {}).get("register", {}).get("success"):
        print("\n🧪 Testing Login...")
        login_variables = {
            "input": {
                "email": test_email,
                "password": test_password
            }
        }
        
        login_payload = {
            "query": login_mutation,
            "variables": login_variables
        }
        
        login_response = requests.post(url, json=login_payload)
        print(f"Login Status: {login_response.status_code}")
        login_result = login_response.json()
        print(f"Login Response: {json.dumps(login_result, indent=2)}")
    else:
        print("❌ Registration failed, skipping login test")
        
except Exception as e:
    print(f"Error: {e}")