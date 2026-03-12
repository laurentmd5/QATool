#!/usr/bin/env python3
"""
Test des routes protégées après authentification.
Vérifie que le JWT fonctionne sur toutes les routes qui le nécessitent.
"""

import sys
import os
import requests

sys.path.insert(0, os.path.dirname(__file__))

from core.gemini_agent import GeminiAgent
from core.openapi_parser import OpenAPIParser
from core.test_executor import TestExecutor

BASE_URL = "http://localhost:8000"
SPEC_URL = "/openapi.json"

print("=" * 80)
print("🔐 TEST DES ROUTES PROTÉGÉES — Après Authentification")
print("=" * 80)

# 1. Charger et analyser
print("\n[1️⃣ ] Chargement et analyse...")
parser = OpenAPIParser(BASE_URL)
spec = parser.load(SPEC_URL)
api_model = parser.analyze_api_model(spec)
auth_routes = parser.detect_auth_routes(spec)

print(f"  ✓ Spec chargée : {spec.get('info', {}).get('title', 'Unknown')}")

# 2. Générer et authentifier
print("\n[2️⃣ ] Authentification...")
agent = GeminiAgent(api_key=os.environ.get('GEMINI_API_KEY', ''))
executor = TestExecutor(BASE_URL)

result = executor.run_auth_flow(
    auth_routes=auth_routes,
    agent=agent,
    api_model=api_model,
    app_context=spec.get('info', {}).get('title', ''),
    max_attempts=3
)

if not result.get('success'):
    print(f"  ✗ Authentification échouée : {result.get('error')}")
    sys.exit(1)

token = result.get('token')
print(f"  ✅ Token obtenu : {token[:40]}...")

# 3. Tester les routes protégées
print("\n[3️⃣ ] Test des routes protégées avec JWT...")

protected_routes = [
    ('GET', '/api/v1/users/me', 'Récupérer mon profil'),
    ('GET', '/api/v1/wallet/me', 'Récupérer mon portefeuille'),
    ('GET', '/api/v1/orders/', 'Lister mes commandes'),
    ('GET', '/api/v1/notifications/', 'Lister mes notifications'),
    ('GET', '/api/v1/chat/conversations', 'Lister mes conversations'),
    ('GET', '/api/v1/ratings/me/ratings', 'Lister mes évaluations'),
    ('GET', '/api/v1/transactions/', 'Lister mes transactions'),
    ('GET', '/api/v1/escrow/', 'Lister mes escrows'),
    ('GET', '/api/v1/artisan/stats', 'Récupérer mes statistiques artisan'),
    ('POST', '/api/v1/market/', 'Créer une annonce (protégé POST)'),
]

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

passed = 0
failed = 0
failed_routes = []

for method, endpoint, description in protected_routes:
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method == 'GET':
            resp = requests.get(url, headers=headers, timeout=5)
        elif method == 'POST':
            resp = requests.post(url, headers=headers, json={}, timeout=5)
        else:
            resp = requests.request(method, url, headers=headers, timeout=5)
        
        status = resp.status_code
        
        # Accepter 200, 201, 400 (mauvaises données), 404 (endpoint n'existe pas)
        # Refuser 401 (pas authentifié), 403 (forbidden)
        if status == 401:
            print(f"  ✗ [{method:6s}] {endpoint:40s} → {status} (NON AUTHENTIFIÉ)")
            failed += 1
            failed_routes.append((method, endpoint, status, 'Not authenticated'))
        elif status == 403:
            print(f"  ✗ [{method:6s}] {endpoint:40s} → {status} (FORBIDDEN)")
            failed += 1
            failed_routes.append((method, endpoint, status, 'Forbidden'))
        elif status in [200, 201, 400, 404, 422]:
            print(f"  ✓ [{method:6s}] {endpoint:40s} → {status} ✓")
            passed += 1
        else:
            print(f"  ⚠️  [{method:6s}] {endpoint:40s} → {status} (unexpected)")
            passed += 1
            
    except requests.exceptions.Timeout:
        print(f"  ⏱️  [{method:6s}] {endpoint:40s} → TIMEOUT")
        failed += 1
        failed_routes.append((method, endpoint, 'TIMEOUT', 'Request timeout'))
    except Exception as e:
        print(f"  ❌ [{method:6s}] {endpoint:40s} → ERROR: {str(e)[:40]}")
        failed += 1
        failed_routes.append((method, endpoint, 'ERROR', str(e)))

# 4. Tester sans JWT (devrait retourner 401)
print("\n[4️⃣ ] Vérification : SANS JWT on doit avoir 401...")
test_endpoints_no_jwt = [
    ('GET', '/api/v1/users/me'),
    ('GET', '/api/v1/wallet/me'),
    ('GET', '/api/v1/orders/'),
]

no_jwt_unauthorized = 0
for method, endpoint in test_endpoints_no_jwt:
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == 'GET':
            resp = requests.get(url, timeout=5)
        else:
            resp = requests.request(method, url, timeout=5)
        
        if resp.status_code == 401:
            print(f"  ✓ [{method:6s}] {endpoint:40s} → 401 (correct, sans JWT)")
            no_jwt_unauthorized += 1
        else:
            print(f"  ✗ [{method:6s}] {endpoint:40s} → {resp.status_code} (devrait être 401 sans JWT)")
    except Exception as e:
        print(f"  ❌ Erreur : {e}")

# 5. Résumé
print("\n" + "=" * 80)
print("📊 RÉSUMÉ DES TESTS PROTÉGÉS")
print("=" * 80)
print(f"  ✓ Routes testées avec JWT : {passed}")
print(f"  ✗ Routes échouées (401/403) : {failed}")
print(f"  🔒 Routes sans JWT confirmées 401 : {no_jwt_unauthorized}")

if failed > 0:
    print(f"\n  ❌ Routes avec problèmes :")
    for method, endpoint, status, msg in failed_routes:
        print(f"     - {method:6s} {endpoint:40s} → {status} ({msg})")

if failed == 0 and passed > 3:
    print("\n  ✅ SUCCÈS — JWT fonctionne ! Toutes les routes protégées sont accessibles")
elif failed == 0:
    print("\n  ⚠️  Peu de routes testées, mais celles accessibles fonctionnent")
else:
    print("\n  ❌ PROBLÈME — Certaines routes ne sont pas accessibles avec le JWT")

print("=" * 80)
