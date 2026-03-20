import json
from core.openapi_parser import OpenAPIParser

try:
    with open('spec.json', 'r') as f:
        spec = json.load(f)
except Exception as e:
    print(f'Error loading spec.json: {e}')
    exit(1)

parser = OpenAPIParser(spec)
model = parser.analyze_api_model()

print('=== REGISTER FIELDS ===')
for fname, finfo in model.get('register_fields', {}).items():
    req = finfo.get('required')
    typ = finfo.get('type')
    print(f'{fname}: required={req}, type={typ}')

print('\n=== LOGIN FIELDS ===')
for fname, finfo in model.get('login_fields', {}).items():
    req = finfo.get('required')
    typ = finfo.get('type')
    print(f'{fname}: required={req}, type={typ}')

print(f'\nIdentifier field: {model.get("identifier_field")}')
print(f'Identifier type: {model.get("identifier_type")}')
print(f'Password field: {model.get("password_field")}')
