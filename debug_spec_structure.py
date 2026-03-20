from core.openapi_parser import OpenAPIParser

parser = OpenAPIParser("http://localhost:8000")
spec = parser._spec

print(f"Spec version: {spec.get('swagger')}")
print(f"basePath: {spec.get('basePath')}")

paths = spec.get('paths', {})
print(f"\nTotal paths: {len(paths)}")

print("\nPaths with 'register' or 'token' or 'auth':")
for path in paths:
    if any(x in path.lower() for x in ['register', 'token', 'auth', 'login']):
        print(f"  {path}")

# Check methods
print("\nMethods in /users/register/:")
if '/users/register/' in paths:
    for method, op in paths['/users/register/'].items():
        print(f"  {method}: {op.keys() if isinstance(op, dict) else type(op)}")

print("\nMethods in /auth/token/:")
if '/auth/token/' in paths:
    for method, op in paths['/auth/token/'].items():
        print(f"  {method}: {op.keys() if isinstance(op, dict) else type(op)}")
