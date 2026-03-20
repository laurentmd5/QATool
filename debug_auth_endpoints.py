import requests
import json

response = requests.get('http://localhost:8000/api/docs/?format=openapi')
spec = response.json()

# Show auth routes
paths = spec.get('paths', {})

print("=== REGISTER ENDPOINT ===")
for path in paths:
    if 'register' in path.lower():
        print(f"\nPath: {path}")
        for method, operation in paths[path].items():
            if method in ('post', 'put', 'patch'):
                print(f"  Method: {method}")
                params = operation.get('parameters', [])
                body_schema = None
                
                for param in params:
                    if param.get('in') == 'body':
                        body_schema = param.get('schema', {})
                        break
                
                if body_schema:
                    props = body_schema.get('properties', {})
                    req = body_schema.get('required', [])
                    print(f"  Required fields: {req}")
                    print(f"  Available fields: {list(props.keys())}")

print("\n=== LOGIN ENDPOINT ===")
for path in paths:
    if 'token' in path.lower() or 'login' in path.lower():
        print(f"\nPath: {path}")
        for method, operation in paths[path].items():
            if method in ('post', 'put', 'patch'):
                print(f"  Method: {method}")
                params = operation.get('parameters', [])
                body_schema = None
                
                for param in params:
                    if param.get('in') == 'body':
                        body_schema = param.get('schema', {})
                        break
                
                if body_schema:
                    props = body_schema.get('properties', {})
                    req = body_schema.get('required', [])
                    print(f"  Required fields: {req}")
                    print(f"  Available fields: {list(props.keys())}")
