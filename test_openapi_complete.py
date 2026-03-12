#!/usr/bin/env python3
"""
Test OpenAPI complet contre KoCo avec le flux d'authentification adaptatif.
Similaire à ce qu'EKENGUE fait, mais scriptisé.
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))

from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor

BASE_URL = "http://localhost:8000"
SPEC_URL = "/openapi.json"

print("=" * 80)
print("🚀 TEST OPENAPI COMPLET — KoCo API avec Authentification Adaptative")
print("=" * 80)

# 1. Charger la spec
print("\n[📋] Chargement de la spec OpenAPI...")
parser = OpenAPIParser(BASE_URL)
spec = parser.load(SPEC_URL)
print(f"  ✓ Chargée : {spec.get('info', {}).get('title', 'Unknown')} ({spec.get('info', {}).get('version', '?')})")

# 2. Analyser le modèle
print("\n[🔍] Analyse du modèle de données...")
api_model = parser.analyze_api_model(spec)
print(f"  ✓ Identifier type : {api_model.get('identifier_type')}")

# 3. Détecter les routes d'auth
print("\n[🔐] Détection des routes d'authentification...")
auth_routes = parser.detect_auth_routes(spec)
if auth_routes.get('register') and auth_routes.get('login'):
    print(f"  ✓ Register : {auth_routes['register']['path']}")
    print(f"  ✓ Login    : {auth_routes['login']['path']}")
else:
    print(f"  ✗ Pas de routes d'authentification détectées")

# 4. Générer le plan de test OpenAPI
print("\n[📝] Génération du plan de test...")
plan = parser.generate_test_plan(spec)
steps = plan.get('steps', [])
print(f"  ✓ Plan généré : {len(steps)} étapes")

# 5. Exécuter l'authentification
print("\n[🤖] Exécution du flux d'authentification...")
agent = GeminiAgent(api_key=os.environ.get('GEMINI_API_KEY', ''))
executor = TestExecutor(BASE_URL)

auth_result = executor.run_auth_flow(
    auth_routes=auth_routes,
    agent=agent,
    api_model=api_model,
    app_context=spec.get('info', {}).get('title', ''),
    max_attempts=3
)

if auth_result.get('success'):
    token = auth_result.get('token')
    print(f"  ✅ Authentification réussie !")
    print(f"     - Token obtenu : {token[:40]}...")
    print(f"     - Tentatives  : {auth_result.get('attempts')}")
    executor.session.headers.update({'Authorization': f'Bearer {token}'})
else:
    print(f"  ❌ Authentification échouée")
    if auth_result.get('error'):
        print(f"     - Erreur : {auth_result.get('error')}")

# 6. Exécuter tous les tests OpenAPI
print("\n[▶️ ] Exécution des tests OpenAPI...")
results = []
passed = 0
failed = 0

for step_idx, step in enumerate(steps[:35], 1):  # Limiter à 35 pour la rapidité
    method = step.get('method', 'GET').upper()
    endpoint = step.get('endpoint', '/')
    description = step.get('description', '')
    
    try:
        result = executor.execute_step(step)
        status = result.get('status', 'UNKNOWN')
        is_pass = result.get('pass', False)
        
        if is_pass:
            passed += 1
            icon = "✓"
        else:
            failed += 1
            icon = "✗"
        
        message = result.get('message', '')[:80]
        timing_ms = result.get('timing_ms', 0)
        
        print(f"{icon} [{step_idx:2d}/35] {method:6s} {endpoint:40s} → {status:4s} | {message}")
        
        results.append({
            'step': step_idx,
            'method': method,
            'endpoint': endpoint,
            'status': status,
            'pass': is_pass,
            'message': result.get('message', '')
        })
        
    except Exception as e:
        failed += 1
        print(f"✗ [{step_idx:2d}/35] {method:6s} {endpoint:40s} → ERROR | {str(e)[:60]}")
        results.append({
            'step': step_idx,
            'method': method,
            'endpoint': endpoint,
            'status': 'ERROR',
            'pass': False,
            'message': str(e)
        })

# 7. Résumé
print("\n" + "=" * 80)
print("📊 RÉSUMÉ")
print("=" * 80)
total = passed + failed
success_rate = (passed / total * 100) if total > 0 else 0
print(f"  ✓ Réussis  : {passed}/{total} ({success_rate:.1f}%)")
print(f"  ✗ Échoués  : {failed}/{total}")

if success_rate >= 70:
    print("\n  ✅ SUCCÈS — Au moins 70% des tests réussis !")
elif success_rate >= 30:
    print("\n  ⚠️  PROBLÈMES — Moins de 70% de réussite")
else:
    print("\n  ❌ CRITIQUE — Moins de 30% de réussite")

print("=" * 80)

# 8. Sauvegarder les résultats
output_file = "test_results_adaptive_auth.json"
with open(output_file, 'w') as f:
    json.dump({
        'timestamp': str(os.popen('date').read()).strip(),
        'api': spec.get('info', {}).get('title', ''),
        'auth_success': auth_result.get('success'),
        'tests_passed': passed,
        'tests_failed': failed,
        'success_rate': success_rate,
        'results': results
    }, f, indent=2, ensure_ascii=False)

print(f"\n💾 Résultats sauvegardés : {output_file}")
