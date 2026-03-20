import requests
import json
from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent

# Create parser from base URL and load the spec
parser = OpenAPIParser("http://localhost:8000")
parser.load("/api/docs/?format=openapi")

# Generate credentials
model = parser.analyze_api_model()

agent = GeminiAgent(api_key="dummy")
credentials = agent._generate_smart_credentials(model)

print("=== GENERATED CREDENTIALS ===")
print(f"Register body: {credentials['register_body']}")
print(f"Login body: {credentials['login_body']}")

# Test register
print("\n=== TEST REGISTER ===")
resp = requests.post('http://localhost:8000/api/users/register/', json=credentials['register_body'])
print(f"Status: {resp.status_code}")
print(f"Content-Type: {resp.headers.get('content-type')}")
print(f"Raw response: {resp.text[:500]}")
try:
    data = resp.json()
    if resp.status_code == 201:
        print(f"✅ Success!")
        print(f"Response: {data}")
    else:
        print(f"❌ Error: {data}")
except Exception as e:
    print(f"Parse error: {e}")

# Test login
print("\n=== TEST LOGIN ===")
resp = requests.post('http://localhost:8000/api/auth/token/', json=credentials['login_body'])
print(f"Status: {resp.status_code}")
try:
    data = resp.json()
    if resp.status_code == 200:
        print(f"✅ Success!")
        print(f"Token keys: {list(data.keys())}")
        if 'access' in data:
            print(f"Access token: {data['access'][:50]}...")
    else:
        print(f"❌ Error: {data}")
except Exception as e:
    print(f"Error: {e}")
