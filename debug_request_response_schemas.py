import requests
import json

response = requests.get('http://localhost:8000/api/docs/?format=openapi')
spec = response.json()

paths = spec.get('paths', {})

print("=== POST /auth/token/ - REQUEST scheme ===")
op = paths.get('/auth/token/', {}).get('post', {})
for param in op.get('parameters', []):
    if param.get('in') == 'body':
        ref = param['schema'].get('$ref', '')
        print(f"References: {ref}")
        break

print("\n=== POST /auth/token/ - RESPONSE scheme (200) ===")
responses = op.get('responses', {})
resp_200 = responses.get('200', {})
schema = resp_200.get('schema', {})
print(f"Response schema: {schema}")

print("\n=== POST /users/register/ - REQUEST scheme===")
op = paths.get('/users/register/', {}).get('post', {})
for param in op.get('parameters', []):
    if param.get('in') == 'body':
        ref = param['schema'].get('$ref', '')
        print(f"References: {ref}")
        break

print("\n=== POST /users/register/ - RESPONSE scheme (201) ===")
responses = op.get('responses', {})
resp_201 = responses.get('201', {})
schema = resp_201.get('schema', {})
print(f"Response schema: {schema}")
