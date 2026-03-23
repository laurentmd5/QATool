#!/usr/bin/env python
"""
Test cross-resource dependency sorting in _sort_steps()
Validates that POST /attendees/ comes AFTER POST /events/, etc.
"""

import sys
sys.path.insert(0, '.')

from core.openapi_parser import OpenAPIParser

# Create parser
parser = OpenAPIParser('http://localhost:8000')

# Mock some test steps (simulating what generate_test_plan creates)
test_steps = [
    # Resource: attendees (comes first in spec, but depends on events)
    {'step': 1, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/attendees/', 'description': 'List attendees'},
    {'step': 2, 'action': 'POST_REQUEST', 'endpoint': '/api/calendar/attendees/', 'body': {'event': '550e8400-...', 'email': 'a@test.com'}, 'description': 'Create attendee'},
    {'step': 3, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/attendees/{id}/', 'description': 'Get attendee'},
    
    # Resource: calendars (no dependencies)
    {'step': 4, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/calendars/', 'description': 'List calendars'},
    {'step': 5, 'action': 'POST_REQUEST', 'endpoint': '/api/calendar/calendars/', 'body': {'name': 'Test', 'color': '#fff'}, 'description': 'Create calendar'},
    {'step': 6, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/calendars/{id}/', 'description': 'Get calendar'},
    
    # Resource: events (depends on calendars)
    {'step': 7, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/events/', 'description': 'List events'},
    {'step': 8, 'action': 'POST_REQUEST', 'endpoint': '/api/calendar/events/', 'body': {'calendar': '550e8400-...', 'title': 'Test'}, 'description': 'Create event'},
    {'step': 9, 'action': 'GET_REQUEST', 'endpoint': '/api/calendar/events/{id}/', 'description': 'Get event'},
    
    # DELETE operations
    {'step': 10, 'action': 'DELETE_REQUEST', 'endpoint': '/api/calendar/calendars/{id}/', 'description': 'Delete calendar'},
    {'step': 11, 'action': 'DELETE_REQUEST', 'endpoint': '/api/calendar/events/{id}/', 'description': 'Delete event'},
]

print("=" * 80)
print("TEST: Cross-Resource Dependency Sorting")
print("=" * 80)

print("\nBEFORE SORTING:")
print("-" * 80)
for step in test_steps:
    action = step['action'].replace('_REQUEST', '')
    endpoint = step['endpoint']
    body_info = f" (body: {list(step.get('body', {}).keys())})" if step.get('body') else ""
    print(f"Step {step['step']:2}: {action:6} {endpoint:50} {body_info}")

# Apply sorting
sorted_steps = parser._sort_steps(test_steps)

print("\n\nAFTER SORTING:")
print("-" * 80)
for step in sorted_steps:
    action = step['action'].replace('_REQUEST', '')
    endpoint = step['endpoint']
    body_info = f" (body: {list(step.get('body', {}).keys())})" if step.get('body') else ""
    print(f"Step {step['step']:2}: {action:6} {endpoint:50} {body_info}")

# Validation
print("\n\nVALIDATION:")
print("-" * 80)

step_positions = {step['step']: step for step in sorted_steps}

# Find positions
post_calendars_step = next((s['step'] for s in sorted_steps if 'POST' in s['action'] and 'calendars' in s['endpoint']), None)
post_events_step = next((s['step'] for s in sorted_steps if 'POST' in s['action'] and 'events' in s['endpoint']), None)
post_attendees_step = next((s['step'] for s in sorted_steps if 'POST' in s['action'] and 'attendees' in s['endpoint']), None)

print(f"\nDependency Chain:")
print(f"  POST /calendars/    at step {post_calendars_step}")
print(f"  POST /events/       at step {post_events_step}")
print(f"  POST /attendees/    at step {post_attendees_step}")

checks = [
    (post_calendars_step < post_events_step, "✅ Calendars created before Events", "❌ Events before Calendars!"),
    (post_events_step < post_attendees_step, "✅ Events created before Attendees", "❌ Attendees before Events!"),
    (post_calendars_step < post_attendees_step, "✅ Calendars created before Attendees", "❌ Attendees before Calendars!"),
]

all_pass = True
for condition, pass_msg, fail_msg in checks:
    if condition:
        print(f"  {pass_msg}")
    else:
        print(f"  {fail_msg}")
        all_pass = False

# Check DELETE at end
delete_steps = [s for s in sorted_steps if 'DELETE' in s['action']]
if delete_steps:
    first_delete = delete_steps[0]['step']
    last_non_delete = sorted_steps[-len(delete_steps)-1]['step'] if len(sorted_steps) > len(delete_steps) else 1
    print(f"\nDELETE Positioning:")
    print(f"  First DELETE at step {first_delete}")
    print(f"  Last non-DELETE at step {last_non_delete}")
    if first_delete > last_non_delete:
        print("  ✅ All DELETE at end")
    else:
        print("  ❌ DELETE not at end!")
        all_pass = False

print("\n" + "=" * 80)
if all_pass:
    print("🎉 ALL TESTS PASSED - Dependencies correctly ordered!")
else:
    print("🔴 TESTS FAILED - Dependency ordering issue")
print("=" * 80)
