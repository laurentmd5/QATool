#!/usr/bin/env python3
import requests
import json

resp = requests.get('http://127.0.0.1:8000/api/docs/?format=openapi', timeout=10)
spec = resp.json()

print('=== DIAGNOSTIC SPEC OPENAPI ===')
print(f'Total endpoints: {len(spec.get("paths", {}))}')
print()

basepath = spec.get('basePath', 'ABSENT')
print(f'basePath: "{basepath}"')

servers = spec.get('servers', [])
print(f'servers: {servers}')
print()

print('Endpoints (first 20):')
paths = sorted(spec.get('paths', {}).keys())
for i, path in enumerate(paths[:20]):
    print(f'  {i+1}. {path}')

# Compter /api vs sans /api
with_api = sum(1 for p in paths if p.startswith('/api/'))
without_api = sum(1 for p in paths if not p.startswith('/api/'))
print(f'\nWith /api: {with_api}, Without /api: {without_api}')
print()

sec = spec.get('securityDefinitions', {}) or spec.get('components', {}).get('securitySchemes', {})
print(f'Security Schemes: {list(sec.keys())}')
for name, config in sec.items():
    print(f'  - {name}:')
    for k, v in config.items():
        print(f'      {k}: {v}')

print()
print('Global security:')
if 'security' in spec:
    print(f'  {spec["security"]}')
else:
    print('  ABSENT - endpoints need individual security definitions')
