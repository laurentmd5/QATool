import requests
import json

response = requests.get('http://localhost:8000/api/docs/?format=openapi')
spec = response.json()

definitions = spec.get('definitions', {})

print(f"Total definitions: {len(definitions)}")

print("\n=== UserDetail definition ===")
if 'UserDetail' in definitions:
    ud = definitions['UserDetail']
    print(f"Properties: {list(ud.get('properties', {}).keys())}")
    print(f"Required: {ud.get('required', [])}")
else:
    print("NOT FOUND")

print("\n=== TokenObtainPair definition ===")
if 'TokenObtainPair' in definitions:
    top = definitions['TokenObtainPair']
    print(f"Properties: {list(top.get('properties', {}).keys())}")
    print(f"Required: {top.get('required', [])}")
else:
    print("NOT FOUND")
