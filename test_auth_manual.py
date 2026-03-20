import requests
import json

# Test register
print("=== TEST REGISTER ===")
register_data = {
    'username': 'ekengue_test_99',
    'password': 'EkengueTest99!'
}

resp = requests.post('http://localhost:8000/api/users/register/', json=register_data)
print(f"Status: {resp.status_code}")
try:
    print(f"Response: {resp.json()}")
except:
    print(f"Raw: {resp.text}")

# Test login
print("\n=== TEST LOGIN ===")
login_data = {
    'username': 'ekengue_test_99',
    'password': 'EkengueTest99!'
}

resp = requests.post('http://localhost:8000/api/auth/token/', json=login_data)
print(f"Status: {resp.status_code}")
try:
    data = resp.json()
    print(f"Response keys: {list(data.keys())}")
    print(f"Response: {data}")
except Exception as e:
    print(f"Error: {e}")
    print(f"Raw: {resp.text}")
