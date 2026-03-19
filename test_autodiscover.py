#!/usr/bin/env python
import sys
sys.path.insert(0, '/c/Users/Lenovo/OneDrive/Documents/QATool')

from core.openapi_parser import OpenAPIParser

# Test auto_discover avec la Django app
parser = OpenAPIParser("http://127.0.0.1:8000")
result = parser.auto_discover()

if result:
    print(f"✅ AUTO-DISCOVER SUCCESS: {result}")
    print(f"Spec type: {parser._spec_version}")
    print(f"Spec keys: {list(parser._spec.keys())}")
    
    # Test basic parsing
    endpoints = parser.list_endpoints()
    print(f"Endpoints found: {len(endpoints)}")
    for ep in endpoints[:3]:
        print(f"  - {ep['method'].upper()} {ep['path']}")
else:
    print("❌ AUTO-DISCOVER FAILED")
