#!/usr/bin/env python3
"""Test fixes 1 & 2 for FK UUID resolution and intelligent param inference"""

import re
from core.test_executor import ContextStore, TestExecutor

def test_fix1_uuid_fk_resolution():
    """Test Fix 1: UUID FK resolution in _resolve_body_fk"""
    print("=" * 70)
    print("TEST FIX 1: UUID FK Resolution")
    print("=" * 70)
    
    executor = TestExecutor("http://localhost:8000")
    executor.context._store['calendar_id'] = 'f47ac10b-58cc-4372-a567-0e02b2c3d479'
    
    # Body with UUID placeholder (what Gemini generates)
    body = {
        'calendar': '550e8400-e29b-41d4-a716-446655440000',  # Placeholder UUID
        'title': 'Test Event',
        'start': '2026-03-20T10:00:00Z',
        'end': '2026-03-20T11:00:00Z'
    }
    
    # Resolve FK
    resolved = executor._resolve_body_fk(body)
    
    print(f"Original calendar field: {body['calendar']}")
    print(f"Resolved calendar field: {resolved['calendar']}")
    print(f"Expected:               f47ac10b-58cc-4372-a567-0e02b2c3d479")
    
    success = 'f47ac10b' in resolved['calendar']
    print(f"\n{'✅' if success else '❌'} UUID FK Resolution: {'PASS' if success else 'FAIL'}")
    return success

def test_fix2_intelligent_param_inference():
    """Test Fix 2: Intelligent param inference via Strategy 0"""
    print("\n" + "=" * 70)
    print("TEST FIX 2: Intelligent Param Inference")
    print("=" * 70)
    
    ctx = ContextStore()
    
    # Simulate different resource types
    test_cases = [
        {
            'name': 'recurrence_rules',
            'store': {'recurrence_rule_id': 'rrule-uuid-12345'},
            'endpoint': '/api/calendar/recurrence-rules/{id}/',
            'expected': 'rrule-uuid-12345'
        },
        {
            'name': 'reminders',
            'store': {'reminder_id': 'reminder-uuid-67890'},
            'endpoint': '/api/calendar/reminders/{id}/',
            'expected': 'reminder-uuid-67890'
        },
        {
            'name': 'attendees',
            'store': {'attendee_id': 'attendee-uuid-abcde'},
            'endpoint': '/api/calendar/attendees/{id}/',
            'expected': 'attendee-uuid-abcde'
        }
    ]
    
    all_pass = True
    for test in test_cases:
        ctx._store = test['store'].copy()
        resolved = ctx.resolve(test['endpoint'])
        
        expected_full = test['endpoint'].replace('{id}', test['expected'])
        success = test['expected'] in resolved
        
        print(f"\nResource: {test['name']}")
        print(f"  Endpoint: {test['endpoint']}")
        print(f"  Store:    {test['store']}")
        print(f"  Resolved: {resolved}")
        print(f"  Expected: {expected_full}")
        print(f"  {'✅' if success else '❌'} {test['name']}: {'PASS' if success else 'FAIL'}")
        
        all_pass = all_pass and success
    
    return all_pass

def test_fix2_generic_id_fallback():
    """Test that generic {id} still works when no specific param found"""
    print("\n" + "=" * 70)
    print("TEST FIX 2: Generic ID Fallback")
    print("=" * 70)
    
    ctx = ContextStore()
    ctx._store['id'] = 'generic-uuid-99999'
    
    # Unknown resource type - should still resolve from generic 'id'
    endpoint = '/api/unknown/{id}/'
    resolved = ctx.resolve(endpoint)
    
    expected = '/api/unknown/generic-uuid-99999/'
    success = 'generic-uuid-99999' in resolved
    
    print(f"Endpoint: {endpoint}")
    print(f"Store:    {ctx.all()}")
    print(f"Resolved: {resolved}")
    print(f"Expected: {expected}")
    print(f"\n{'✅' if success else '❌'} Generic ID Fallback: {'PASS' if success else 'FAIL'}")
    
    return success

if __name__ == '__main__':
    results = []
    
    try:
        results.append(("Fix 1: UUID FK Resolution", test_fix1_uuid_fk_resolution()))
    except Exception as e:
        print(f"❌ Fix 1 ERROR: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Fix 1: UUID FK Resolution", False))
    
    try:
        results.append(("Fix 2: Intelligent Param Inference", test_fix2_intelligent_param_inference()))
    except Exception as e:
        print(f"❌ Fix 2 ERROR: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Fix 2: Intelligent Param Inference", False))
    
    try:
        results.append(("Fix 2: Generic ID Fallback", test_fix2_generic_id_fallback()))
    except Exception as e:
        print(f"❌ Generic ID ERROR: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Fix 2: Generic ID Fallback", False))
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for test_name, passed in results:
        print(f"{'✅' if passed else '❌'} {test_name}: {'PASS' if passed else 'FAIL'}")
    
    all_passed = all(p for _, p in results)
    print(f"\n{'🎉' if all_passed else '❌'} Overall: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    
    exit(0 if all_passed else 1)
