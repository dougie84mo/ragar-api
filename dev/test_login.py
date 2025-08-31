import requests
import json

# Test the GraphQL login mutation
url = "http://localhost:4000/graphql"

# Test mutation
mutation = """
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

# Test with dummy credentials first to see what error we get
variables = {
    "input": {
        "email": "test@example.com",
        "password": "test123"
    }
}

payload = {
    "query": mutation,
    "variables": variables
}

try:
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")