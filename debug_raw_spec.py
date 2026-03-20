import requests
import json

response = requests.get('http://localhost:8000/api/docs/?format=openapi')
spec = response.json()

print(f"basePath: {spec.get('basePath')}")
print(f"Spec version: {spec.get('swagger')}")

paths = spec.get('paths', {})

print("\n=== ALL PATHS IN SPEC ===")
for path in sorted(paths.keys())[:15]:
    print(f"  {path}")

print("\n=== /users/register/ OPERATION ===")
register_op = paths.get('/users/register/', {}).get('post', {})
print(f"Parameters count: {len(register_op.get('parameters', []))}")
for i, param in enumerate(register_op.get('parameters', [])):
    print(f"\nParam {i}:")
    print(f"  in: {param.get('in')}")
    print(f"  name: {param.get('name')}")
    if 'schema' in param:
        print(f"  schema: {param['schema']}")

print("\n=== /auth/token/ OPERATION ===")
login_op = paths.get('/auth/token/', {}).get('post', {})
print(f"Parameters count: {len(login_op.get('parameters', []))}")
for i, param in enumerate(login_op.get('parameters', [])):
    print(f"\nParam {i}:")
    print(f"  in: {param.get('in')}")
    print(f"  name: {param.get('name')}")
    if 'schema' in param:
        print(f"  schema: {param['schema']}")
