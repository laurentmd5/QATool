#!/usr/bin/env python
import requests

url = 'http://127.0.0.1:8000/api/docs/?format=openapi'
try:
    resp = requests.get(url, timeout=3)
    print(f'Status: {resp.status_code}')
    data = resp.json()
    print(f'Keys: {list(data.keys())[:5]}')
    version = data.get('openapi', data.get('swagger', 'unknown'))
    print(f'OpenAPI Version: {version}')
    print('SUCCESS - Valid JSON OpenAPI spec returned')
except Exception as e:
    print(f'Error: {type(e).__name__}: {e}')
    import traceback
    traceback.print_exc()
