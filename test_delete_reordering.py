#!/usr/bin/env python3
"""Validate DELETE step reordering fix"""

from core.openapi_parser import OpenAPIParser

# Load spec and generate plan
parser = OpenAPIParser('http://localhost:8000')
parser.load('http://localhost:8000/api/docs/?format=openapi')

# Generate plan
plan = parser.generate_test_plan(mode='standard')

# Analyze step order
steps = plan.get('steps', [])
print('=' * 70)
print('STEP ORDER ANALYSIS - DELETE REORDERING FIX')
print('=' * 70)
print(f'Total steps: {len(steps)}\n')

# Find first and last DELETE
first_delete_idx = None
last_non_delete_idx = None

for i, step in enumerate(steps):
    if step.get('action') == 'DELETE_REQUEST':
        if first_delete_idx is None:
            first_delete_idx = i
    else:
        last_non_delete_idx = i

# Count DELETE steps
delete_count = sum(1 for s in steps if s.get('action') == 'DELETE_REQUEST')

print(f'DELETE operations: {delete_count}')
print(f'First DELETE at step: {first_delete_idx + 1 if first_delete_idx is not None else "N/A"}')
print(f'Last non-DELETE at step: {last_non_delete_idx + 1 if last_non_delete_idx is not None else "N/A"}')

if first_delete_idx is not None and last_non_delete_idx is not None:
    if first_delete_idx > last_non_delete_idx:
        print(f'\n✅ PASS: All DELETEs are at the end (step {first_delete_idx + 1}+)')
        result = True
    else:
        print(f'\n❌ FAIL: DELETEs are NOT at the end')
        result = False
else:
    print('\n⚠️  WARNING: Could not determine DELETE position')
    result = False

# Show the middle section (creates) and last section (deletes)
print(f'\n' + '=' * 70)
print('STEP SEQUENCE: MIDDLE (Creates) → END (Deletes)')
print('=' * 70)

# Find transition point
transition = first_delete_idx if first_delete_idx else len(steps)

print(f'\n=== LAST CREATE OPERATIONS (before {transition}) ===')
for step in steps[max(0, transition - 5):transition]:
    endpoint = step.get('endpoint', '')
    action = step.get('action', '').replace('_REQUEST', '')
    step_num = step.get('step')
    print(f'Step {step_num:2d}: {action:6} {endpoint}')

print(f'\n=== BEGIN DELETE OPERATIONS (step {transition + 1}) ===')
for step in steps[transition:min(transition + 8, len(steps))]:
    endpoint = step.get('endpoint', '')
    action = step.get('action', '').replace('_REQUEST', '')
    step_num = step.get('step')
    print(f'Step {step_num:2d}: {action:6} {endpoint}')

if transition < len(steps) - 1:
    print(f'  ... ({len(steps) - transition - 8} more DELETE operations)')
    # Show last two
    for step in steps[-2:]:
        endpoint = step.get('endpoint', '')
        action = step.get('action', '').replace('_REQUEST', '')
        step_num = step.get('step')
        print(f'Step {step_num:2d}: {action:6} {endpoint}')

print('\n' + '=' * 70)
print('DEPENDENCY PRESERVATION CHECK')
print('=' * 70)

# Check: Calendar created before Event created, both before Event deleted
calendar_create = next((s for s in steps if 'POST /api/calendar/calendars/' in s.get('endpoint', '')), None)
event_create = next((s for s in steps if s.get('endpoint', '') == '/api/calendar/events/' and s.get('action') == 'POST_REQUEST'), None)
calendar_delete = next((s for s in steps if '/api/calendar/calendars/{id}/' in s.get('endpoint', '') and s.get('action') == 'DELETE_REQUEST'), None)

if calendar_create and event_create and calendar_delete:
    cal_step = calendar_create.get('step')
    evt_step = event_create.get('step')
    cal_del_step = calendar_delete.get('step')
    
    print(f'Calendar creation: Step {cal_step}')
    print(f'Event creation:    Step {evt_step}')
    print(f'Calendar deletion: Step {cal_del_step}')
    
    if cal_step < evt_step < cal_del_step:
        print('\n✅ PASS: Dependency order preserved (Calendar → Event → Delete Calendar)')
    else:
        print('\n❌ FAIL: Dependency order violated!')
        result = False
else:
    print('⚠️  Could not find dependencies to verify')

print('\n' + '=' * 70)
exit(0 if result else 1)
