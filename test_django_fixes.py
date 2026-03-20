#!/usr/bin/env python3
"""
test_django_fixes.py
═════════════════════════════════════════════════════════════════════════════
Validation test suite for 3 Django Calendar API fixes:
  FIX 1: password_confirm field generation
  FIX 2: simplejwt token endpoint detection
  FIX 3: Endpoint deduplication for DRF specs
"""

import json
import sys
from pathlib import Path

# Add core modules to path
sys.path.insert(0, str(Path(__file__).parent / 'core'))
sys.path.insert(0, str(Path(__file__).parent / 'interfaces'))

from gemini_agent import GeminiAgent
from openapi_parser import OpenAPIParser


def test_fix_1_password_confirm_detection():
    """
    FIX 1A: Test that _generate_field_value detects password_confirm fields
    and returns the same value as the password field.
    """
    print("\n" + "="*80)
    print("TEST FIX 1A: password_confirm field detection in _generate_field_value()")
    print("="*80)
    
    agent = GeminiAgent(api_key="dummy")  # Init without needing real API
    
    # Test data
    identifier_value = "test_user@test.com"
    password_value = "TestPassword123!"
    suffix = "20260319"
    
    # Test cases for password_confirm detection
    test_cases = [
        ("password_confirm", {"type": "string"}, password_value),
        ("confirm_password", {"type": "string"}, password_value),
        ("password2", {"type": "string"}, password_value),
        ("password_repeat", {"type": "string"}, password_value),
        ("re_password", {"type": "string"}, password_value),
        ("retype_password", {"type": "string"}, password_value),
        ("password_verification", {"type": "string"}, password_value),
    ]
    
    results = []
    for field_name, field_info, expected_value in test_cases:
        result = agent._generate_field_value(
            field_name, field_info, "email", identifier_value, password_value, suffix
        )
        status = "✓ PASS" if result == expected_value else "✗ FAIL"
        results.append(status)
        print(f"  {status}: {field_name} → {result} (expected: {expected_value})")
    
    if all("PASS" in r for r in results):
        print("\n✅ FIX 1A VALIDATION: All password_confirm patterns detected correctly")
        return True
    else:
        print("\n❌ FIX 1A VALIDATION FAILED")
        return False


def test_fix_1_gemini_prompt_rule():
    """
    FIX 1B: Test that the Gemini prompt includes rule 8 about confirmation passwords.
    """
    print("\n" + "="*80)
    print("TEST FIX 1B: Gemini prompt includes password_confirm rule")
    print("="*80)
    
    # Read the gemini_agent.py file to check for the rule
    gemini_file = Path(__file__).parent / 'core' / 'gemini_agent.py'
    with open(gemini_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check for the rule in the prompt
    required_phrases = [
        "CONFIRMATION PASSWORD",
        "password_confirm, confirm_password, password2",
        "DOIT être IDENTIQUE au champ password principal",
        'Exemple : {"password": "Test123!", "password_confirm": "Test123!"}'
    ]
    
    found_phrases = []
    for phrase in required_phrases:
        if phrase in content:
            found_phrases.append(f"✓ Found: {phrase[:60]}...")
        else:
            found_phrases.append(f"✗ Missing: {phrase[:60]}...")
    
    for phrase_result in found_phrases:
        print(f"  {phrase_result}")
    
    if all("✓" in r for r in found_phrases):
        print("\n✅ FIX 1B VALIDATION: Gemini prompt includes password_confirm rule")
        return True
    else:
        print("\n❌ FIX 1B VALIDATION FAILED")
        return False


def test_fix_1_credentials_coherence():
    """
    FIX 1C: Test that _ensure_credentials_coherence() correctly matches confirm fields
    with password fields.
    """
    print("\n" + "="*80)
    print("TEST FIX 1C: _ensure_credentials_coherence() fixes password_confirm fields")
    print("="*80)
    
    agent = GeminiAgent(api_key="dummy")
    
    # Scenario: Gemini generated mismatched password_confirm
    api_model = {
        'identifier_type': 'email',
        'identifier_field': 'email',
        'password_field': 'password',
        'register_fields': {},
        'login_fields': {},
    }
    
    data = {
        'register_body': {
            'email': 'test@test.com',
            'password': 'Test123456!',
            'password_confirm': 'WrongPassword123!',  # WRONG - different from password
        },
        'login_body': {
            'email': 'test@test.com',
            'password': 'Test123456!',
        }
    }
    
    # Call the coherence check
    corrected = agent._ensure_credentials_coherence(data, api_model)
    
    # Verify that password_confirm was fixed
    reg = corrected['register_body']
    password = reg.get('password')
    confirm = reg.get('password_confirm')
    
    status = "✓ PASS" if password == confirm else "✗ FAIL"
    print(f"  {status}: password_confirm fixed to match password")
    print(f"    password:         {password}")
    print(f"    password_confirm: {confirm}")
    
    if password == confirm:
        print("\n✅ FIX 1C VALIDATION: Confirm fields correctly matched")
        return True
    else:
        print("\n❌ FIX 1C VALIDATION FAILED")
        return False


def test_fix_2_simplejwt_detection():
    """
    FIX 2: Test that detect_auth_routes correctly identifies simplejwt endpoints.
    """
    print("\n" + "="*80)
    print("TEST FIX 2: simplejwt token endpoint detection")
    print("="*80)
    
    # Mock spec with simplejwt endpoints
    spec = {
        'paths': {
            '/api/users/register/': {
                'post': {
                    'operationId': 'create_user',
                    'summary': 'Register a new user',
                    'tags': ['auth'],
                    'requestBody': {
                        'content': {
                            'application/json': {
                                'schema': {'type': 'object', 'properties': {}}
                            }
                        }
                    },
                    'responses': {'201': {'description': 'Created'}}
                }
            },
            '/auth/token/': {
                'post': {
                    'operationId': 'token_obtain_pair',
                    'summary': 'Obtain access and refresh tokens',
                    'tags': ['auth'],
                    'requestBody': {
                        'content': {
                            'application/json': {
                                'schema': {'type': 'object', 'properties': {}}
                            }
                        }
                    },
                    'responses': {'200': {'description': 'OK'}}
                }
            },
            '/auth/token/refresh/': {
                'post': {
                    'operationId': 'token_refresh',
                    'summary': 'Refresh access token',
                    'tags': ['auth'],
                    'requestBody': {
                        'content': {
                            'application/json': {
                                'schema': {'type': 'object', 'properties': {}}
                            }
                        }
                    },
                    'responses': {'200': {'description': 'OK'}}
                }
            }
        }
    }
    
    parser = OpenAPIParser(base_url="http://localhost:8000")
    parser._spec = spec
    
    auth_routes = parser.detect_auth_routes(spec)
    
    print("\n  Detected auth routes:")
    print(f"    register: {auth_routes.get('register', {}).get('path') if auth_routes.get('register') else '✗ Not detected'}")
    print(f"    login:    {auth_routes.get('login', {}).get('path') if auth_routes.get('login') else '✗ Not detected'}")
    print(f"    refresh:  {auth_routes.get('refresh', {}).get('path') if auth_routes.get('refresh') else '✗ Not detected'}")
    
    # Verify detection
    register_ok = auth_routes.get('register', {}).get('path') == '/api/users/register/' if auth_routes.get('register') else False
    login_ok = auth_routes.get('login', {}).get('path') == '/auth/token/' if auth_routes.get('login') else False
    refresh_ok = auth_routes.get('refresh', {}).get('path') == '/auth/token/refresh/' if auth_routes.get('refresh') else False
    
    print("\n  Validation:")
    print(f"    {'✓' if register_ok else '✗'} register endpoint detected")
    print(f"    {'✓' if login_ok else '✗'} login endpoint detected correctly as /auth/token/")
    print(f"    {'✓' if refresh_ok else '✗'} refresh endpoint NOT confused with login")
    
    if register_ok and login_ok and refresh_ok:
        print("\n✅ FIX 2 VALIDATION: simplejwt endpoints detected correctly")
        return True
    else:
        print("\n❌ FIX 2 VALIDATION FAILED")
        return False


def test_fix_3_endpoint_deduplication():
    """
    FIX 3: Test that _deduplicate_endpoints() removes duplicate paths.
    """
    print("\n" + "="*80)
    print("TEST FIX 3: Endpoint deduplication for DRF specs")
    print("="*80)
    
    # Mock endpoints list simulating DRF duplicate /api/... and /...
    endpoints = [
        {
            'path': '/api/calendar/events/',
            'method': 'GET',
            'summary': 'List calendar events',
            'security': [],
            'parameters': [],
            'request_body': None,
            'responses': {},
            'tags': [],
        },
        {
            'path': '/calendar/events/',
            'method': 'GET',
            'summary': 'List calendar events',
            'security': [],
            'parameters': [],
            'request_body': None,
            'responses': {},
            'tags': [],
        },
        {
            'path': '/api/users/attendees/',
            'method': 'GET',
            'summary': 'List attendees',
            'security': [],
            'parameters': [],
            'request_body': None,
            'responses': {},
            'tags': [],
        },
        {
            'path': '/users/attendees/',
            'method': 'GET',
            'summary': 'List attendees',
            'security': [],
            'parameters': [],
            'request_body': None,
            'responses': {},
            'tags': [],
        },
    ]
    
    print(f"\n  Before deduplication: {len(endpoints)} endpoints")
    for ep in endpoints:
        print(f"    • {ep['method']} {ep['path']}")
    
    parser = OpenAPIParser(base_url="http://localhost:8000")
    deduplicated = parser._deduplicate_endpoints(endpoints)
    
    print(f"\n  After deduplication: {len(deduplicated)} endpoints")
    for ep in deduplicated:
        print(f"    • {ep['method']} {ep['path']}")
    
    # Expected: should keep only /api/ versions (more specific)
    expected_paths = {'/api/calendar/events/', '/api/users/attendees/'}
    actual_paths = {ep['path'] for ep in deduplicated}
    
    if actual_paths == expected_paths:
        print(f"\n  ✓ Correctly kept /api/* versions (more specific)")
        print("\n✅ FIX 3 VALIDATION: Endpoints deduplicated correctly")
        return True
    else:
        print(f"\n  ✗ Unexpected result: {actual_paths}")
        print(f"     Expected: {expected_paths}")
        print("\n❌ FIX 3 VALIDATION FAILED")
        return False


def main():
    """Run all validation tests."""
    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "  EKENGUE — Django Calendar API Fixes Validation Test Suite".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)
    
    tests = [
        ("FIX 1A: password_confirm detection", test_fix_1_password_confirm_detection),
        ("FIX 1B: Gemini prompt rule", test_fix_1_gemini_prompt_rule),
        ("FIX 1C: credentials coherence", test_fix_1_credentials_coherence),
        ("FIX 2: simplejwt detection", test_fix_2_simplejwt_detection),
        ("FIX 3: endpoint deduplication", test_fix_3_endpoint_deduplication),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test raised exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "█"*80)
    print("█ SUMMARY".ljust(80) + "█")
    print("█"*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {test_name}")
    
    print(f"\n  Total: {passed}/{total} tests passed\n")
    
    if passed == total:
        print("█"*80)
        print("██ 🎉 ALL FIXES VALIDATED SUCCESSFULLY 🎉".center(80) + "█")
        print("█ Ready for E2E testing against live APIs (Calendar + KoCo)".ljust(80) + "█")
        print("█"*80)
        return 0
    else:
        print("█"*80)
        print("██ ⚠️  SOME TESTS FAILED — Review implementation".center(80))
        print("█"*80)
        return 1


if __name__ == "__main__":
    sys.exit(main())
