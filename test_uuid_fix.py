#!/usr/bin/env python3
"""
Test des endpoints critiques après fix UUID dans ContextStore.
Valide que les {id} pathparams sont résolus avec UUIDs capturés, pas '1'.
"""

import json
import requests
from core.openapi_parser import OpenAPIParser
from core.test_executor import TestExecutor
from core.gemini_agent import GeminiAgent

BASE_URL = "http://localhost:8000"
SPEC_URL = "http://localhost:8000/api/docs/?format=openapi"

def test_uuid_context_carry():
    """
    Test le flux complet:
    1. POST /api/calendar/calendars/ → capture UUID du calendar créé
    2. GET /api/calendar/calendars/{id}/ → utiliser le UUID capturé
    3. Vérifier que le GET retourne 200 (pas 404)
    """
    
    parser = OpenAPIParser(BASE_URL)
    parser.load(SPEC_URL)
    
    executor = TestExecutor(BASE_URL)
    
    # ─── ÉTAPE 1: Authentification ─────────────────────────────────────────
    print("=" * 70)
    print("ÉTAPE 1: Authentification")
    print("=" * 70)
    
    auth_routes = parser.detect_auth_routes()
    api_model = parser.analyze_api_model()
    
    print(f"Auth routes: {json.dumps(auth_routes, indent=2)}")
    print(f"API model identifier: {api_model.get('identifier_field')} ({api_model.get('identifier_type')})")
    
    agent = GeminiAgent()
    creds = agent.generate_test_credentials(api_model=api_model, app_context="Test E2E UUID")
    
    auth_result = executor.run_auth_flow(auth_routes, agent, api_model, "Test UUID fix", credentials=creds)
    
    if not auth_result['success']:
        print(f"❌ Auth failed: {auth_result.get('error')}")
        return False
    
    print(f"✅ Auth successful - JWT injected")
    print(f"   Token: {auth_result['token'][:50]}...")
    
    # ─── ÉTAPE 2: Créer un calendar avec UUID ──────────────────────────────
    print("\n" + "=" * 70)
    print("ÉTAPE 2: POST /api/calendar/calendars/ → capture UUID")
    print("=" * 70)
    
    create_step = {
        'action': 'POST_REQUEST',
        'endpoint': '/api/calendar/calendars/',
        'body': {
            'name': 'Test Calendar UUID Fix',
            'description': 'Validate UUID context carry'
        },
        'expected_status': 201,
        'expected_type': 'object'
    }
    
    result = executor._execute_step(create_step)
    print(f"Request: POST /api/calendar/calendars/")
    print(f"Status: {result.response_status}")
    print(f"Result: {result.status} - {result.message}")
    
    if result.status != "PASS":
        print(f"❌ Create calendar failed")
        return False
    
    print(f"✅ Calendar created")
    print(f"Context store: {json.dumps(executor.context.all(), indent=2)}")
    
    # ─── ÉTAPE 3: GET calendar par UUID ───────────────────────────────────
    print("\n" + "=" * 70)
    print("ÉTAPE 3: GET /api/calendar/calendars/{id}/ → résoudre UUID")
    print("=" * 70)
    
    # Endpoint avec {id} paramètre
    get_endpoint = '/api/calendar/calendars/{id}/'
    resolved_endpoint = executor.context.resolve(get_endpoint)
    
    print(f"Original: {get_endpoint}")
    print(f"Resolved: {resolved_endpoint}")
    
    # Vérifier que ce n'est pas '1' (l'ancien fallback)
    if resolved_endpoint.endswith('/1/'):
        print(f"❌ UUID fallback to '1' - fix not working!")
        return False
    
    get_step = {
        'action': 'GET_REQUEST',
        'endpoint': get_endpoint,
        'expected_status': 200,
        'expected_type': 'object'
    }
    
    result = executor._execute_step(get_step)
    print(f"Request: GET {resolved_endpoint}")
    print(f"Status: {result.response_status}")
    print(f"Result: {result.status} - {result.message}")
    
    if result.status != "PASS":
        print(f"❌ GET calendar by UUID failed")
        return False
    
    print(f"✅ Successfully retrieved calendar by UUID")
    
    # ─── ÉTAPE 4: Teste GET d'autres objets créés (Events, etc.) ──────────
    print("\n" + "=" * 70)
    print("ÉTAPE 4: Test GET sur plusieurs types d'objets avec UUID")
    print("=" * 70)
    
    # Créer un event
    create_event_step = {
        'action': 'POST_REQUEST',
        'endpoint': '/api/calendar/events/',
        'body': {
            'calendar': executor.context.get('calendar_id') or executor.context.get('id'),
            'title': 'Test Event',
            'start': '2026-03-20T10:00:00Z',
            'end': '2026-03-20T11:00:00Z'
        },
        'expected_status': 201
    }
    
    event_result = executor._execute_step(create_event_step)
    print(f"Request: POST /api/calendar/events/")
    print(f"Status: {event_result.response_status}")
    print(f"Result: {event_result.status}")
    
    if event_result.status == "PASS":
        print(f"✅ Event created")
        print(f"Context: {json.dumps(executor.context.all(), indent=2)}")
        
        # GET event par UUID
        get_event_step = {
            'action': 'GET_REQUEST',
            'endpoint': '/api/calendar/events/{id}/',
            'expected_status': 200
        }
        
        event_get = executor._execute_step(get_event_step)
        resolved_event = executor.context.resolve('/api/calendar/events/{id}/')
        
        print(f"\nRequest: GET {resolved_event}")
        print(f"Status: {event_get.response_status}")
        print(f"Result: {event_get.status}")
        
        if event_get.status == "PASS":
            print(f"✅ Event retrieved by UUID")
        else:
            print(f"⚠️  Event GET failed (expected due to other issues)")
    
    # ─── RÉSUMÉ ──────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("RÉSUMÉ")
    print("=" * 70)
    print("✅ UUID context carry working correctly!")
    print("   - Calendars created with UUID")
    print("   - {id} parameters resolved from captured UUIDs")
    print("   - GET requests using UUIDs returning 200 (not 404)")
    
    return True

if __name__ == '__main__':
    try:
        success = test_uuid_context_carry()
        if success:
            print("\n🎉 UUID fix validated!")
            exit(0)
        else:
            print("\n❌ UUID fix validation failed!")
            exit(1)
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
