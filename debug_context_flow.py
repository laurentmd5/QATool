#!/usr/bin/env python
"""
Debug script to trace context store behavior through test execution.
Identifies FK resolution failures and context carry issues.
"""

import sys
sys.path.insert(0, '.')

from core.test_executor import TestExecutor, ContextStore
from core.openapi_parser import OpenAPIParser

# Test ContextStore isolation
print("=" * 80)
print("TEST 1: ContextStore State Persistence")
print("=" * 80)

store = ContextStore()

# Simulate capturing event_id from step 15 (POST /events/)
store.capture_from_response(
    {'id': 'event-uuid-123', 'title': 'Test Event'},
    '/api/calendar/events/',
    'POST'
)
print("\n✓ After Step 15 (POST /events/) capture:")
print(f"  Store: {store.all()}")

# Now try to resolve attendees {id} using that context
# Attendees POST body first
attendees_body = {
    'event': '550e8400-e29b-41d4-a716-446655440000',  # Placeholder UUID
    'email': 'test@example.com'
}

print("\n✓ Attendees POST body (before FK resolution):")
print(f"  Body: {attendees_body}")

# We need TestExecutor to resolve FK
# Skip this test for now - we'll test with TestExecutor below
print(f"\n✓ Skipping ContextStore._resolve_body_fk() - it's a TestExecutor method")

print("\n" + "=" * 80)
print("TEST 2: Capture from List Response (Attendees List)")
print("=" * 80)

store2 = ContextStore()

# Simulate GET /attendees/ response
attendees_list = [
    {'id': 'att-uuid-1', 'event': 'event-uuid-123', 'email': 'a1@example.com'},
    {'id': 'att-uuid-2', 'event': 'event-uuid-123', 'email': 'a2@example.com'},
]

print("\n→ Capturing from attendees list response:")
store2.capture_from_response(attendees_list, '/api/calendar/attendees/', 'GET')
print(f"  Store: {store2.all()}")
print(f"  ✓ Captured: attendee_id = {store2.get('attendee_id')}")

print("\n" + "=" * 80)
print("TEST 3: Recurrence Rule ID Capture & Resolve")
print("=" * 80)

store3 = ContextStore()

# Simulate POST /recurrence-rules/ response
recurrence_response = {'id': 'rrule-uuid-456', 'freq': 'WEEKLY'}
store3.capture_from_response(recurrence_response, '/api/calendar/recurrence-rules/', 'POST')

print("\n✓ After POST /recurrence-rules/ capture:")
print(f"  Store: {store3.all()}")

# Now try to resolve GET /recurrence-rules/{id}/
resolved_endpoint = store3.resolve('/api/calendar/recurrence-rules/{id}/', 
                                   hint_endpoint='/api/calendar/recurrence-rules/')
print(f"\n✓ Resolving /recurrence-rules/{{id}}/:")
print(f"  Original: /api/calendar/recurrence-rules/{{id}}/")
print(f"  Resolved: {resolved_endpoint}")
print(f"  {'✓ CORRECT' if 'rrule-uuid-456' in resolved_endpoint else '✗ FAILED'}")

print("\n" + "=" * 80)
print("TEST 4: TestExecutor FK Resolution Flow")
print("=" * 80)

executor = TestExecutor('http://localhost:8000')

# First: capture event
executor.context.capture_from_response(
    {'id': 'real-event-uuid', 'title': 'Real Event'},
    '/api/calendar/events/',
    'POST'
)
print("\n✓ Step 15 (POST /events/) captured:")
print(f"  Context: {executor.context.all()}")

# Second: try to resolve attendees POST body
attendees_body = {
    'event': '550e8400-e29b-41d4-a716-446655440000',
    'email': 'attendee@test.com'
}
print("\n✓ Step 2 (POST /attendees/) body BEFORE resolution:")
print(f"  {attendees_body}")

# Call _resolve_body_fk
resolved = executor._resolve_body_fk(attendees_body)
print(f"\n✓ Step 2 (POST /attendees/) body AFTER _resolve_body_fk():")
print(f"  {resolved}")
print(f"  {'✓ event field RESOLVED' if resolved['event'] != attendees_body['event'] else '✗ event field NOT resolved (still placeholder)'}")

print("\n" + "=" * 80)
print("TEST 5: Context Param Name Derivation")
print("=" * 80)

store4 = ContextStore()

# Test endpoint_to_param_name
test_endpoints = [
    '/api/calendar/recurrence-rules/',
    '/api/calendar/reminders/',
    '/api/calendar/attendees/',
    '/api/users/',
    '/api/calendar/events/',
]

print("\nEndpoint → ParamName mapping:")
for ep in test_endpoints:
    param_name = store4._endpoint_to_param_name(ep)
    print(f"  {ep:40} → {param_name}")

print("\n" + "=" * 80)
print("TEST 6: Capture from Different Response Structures")
print("=" * 80)

# Case 1: Direct id field
store5a = ContextStore()
store5a.capture_from_response({'id': 'test-id-1', 'name': 'Test'}, '/api/test/', 'POST')
print(f"\n✓ Dict with 'id': {store5a.all()}")

# Case 2: UUID string (should also capture)
store5b = ContextStore()
store5b.capture_from_response({'uuid': 'abc-def-ghi', 'name': 'Test'}, '/api/test/', 'POST')
print(f"\n✓ Dict with 'uuid': {store5b.all()}")

# Case 3: List of objects
store5c = ContextStore()
store5c.capture_from_response([{'id': 'first-id', 'name': 'First'}], '/api/test/', 'GET')
print(f"\n✓ List of objects: {store5c.all()}")

print("\n" + "=" * 80)
print("DIAGNOSTIC COMPLETE")
print("=" * 80)
