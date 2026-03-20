from core.openapi_parser import OpenAPIParser

parser = OpenAPIParser("http://localhost:8000")
# Load the spec using the known URL
parser.load("/api/docs/?format=openapi")

model = parser.analyze_api_model()

print("=== API MODEL ===")
print(f"Identifier type: {model.get('identifier_type')}")
print(f"Identifier field: {model.get('identifier_field')}")
print(f"Password field: {model.get('password_field')}")

print(f"\nRegister fields: {model.get('register_fields', {})}")
print(f"Login fields: {model.get('login_fields', {})}")

print(f"\nAuth response: {model.get('auth_response', {})}")

print(f"\nAuth routes:")
routes = parser.detect_auth_routes(parser._spec)
for route_type, route in routes.items():
    print(f"  {route_type}: {route}")
