#!/usr/bin/env python3
"""
Test du flux d'authentification complet (register → login → JWT)
contre l'API KoCo après les fixes.
"""

import sys
import os
import requests
import json

sys.path.insert(0, os.path.dirname(__file__))

from core.gemini_agent import GeminiAgent
from core.openapi_parser import OpenAPIParser
from core.test_executor import TestExecutor

BASE_URL = "http://localhost:8000"
SPEC_URL = "/openapi.json"

print("=" * 70)
print("⚡ TEST : Authentification complète (register → login → JWT)")
print("=" * 70)

# 1. Charger et analyser
print("\n[1️⃣ ] Chargement et analyse...")
parser = OpenAPIParser(BASE_URL)
spec = parser.load(SPEC_URL)
api_model = parser.analyze_api_model(spec)
auth_routes = parser.detect_auth_routes(spec)

print(f"  ✓ Routes d'auth détectées :")
print(f"    - Register : {auth_routes.get('register')}")
print(f"    - Login    : {auth_routes.get('login')}")

# 2. Générer les credentials
print("\n[2️⃣ ] Génération des credentials...")
agent = GeminiAgent(api_key=os.environ.get('GEMINI_API_KEY', ''))
credentials = agent.generate_test_credentials(
    api_model=api_model,
    app_context="KoCo API",
    attempt=1
)

print(f"  ✓ Credentials générés :")
print(f"    - Phone    : {credentials['register_body'].get('phone')}")
print(f"    - Password : {credentials['register_body'].get('password')}")

# 3. Exécuter le flux d'authentification
print("\n[3️⃣ ] Exécution du flux d'authentification...")
executor = TestExecutor(BASE_URL)
result = executor.run_auth_flow(
    auth_routes=auth_routes,
    agent=agent,
    api_model=api_model,
    app_context="KoCo API",
    max_attempts=3
)

print(f"\n  Résultat :")
print(f"    - Succès : {result.get('success')}")
print(f"    - Token  : {result.get('token')[:30]}..." if result.get('token') else "    - Token  : None")
print(f"    - Tentatives : {result.get('attempts')}")

if result.get('error'):
    print(f"    - Erreur : {result.get('error')}")

# 4. Vérifier le token en authentifiant une requête
if result.get('success') and result.get('token'):
    print("\n[4️⃣ ] Authentification d'une requête protégée...")
    
    headers = {
        'Authorization': f'Bearer {result["token"]}'
    }
    
    try:
        resp = requests.get(
            f"{BASE_URL}/api/v1/users/me",
            headers=headers,
            timeout=5
        )
        
        if resp.status_code == 200:
            print(f"  ✓ GET /api/v1/users/me → {resp.status_code}")
            user_data = resp.json()
            print(f"    - User ID : {user_data.get('id')}")
            print(f"    - Phone  : {user_data.get('phone')}")
        else:
            print(f"  ✗ GET /api/v1/users/me → {resp.status_code}")
            print(f"    Réponse : {resp.text[:200]}")
    except Exception as e:
        print(f"  ✗ Erreur : {e}")
else:
    print("\n[❌] Auth non réussie, impossible de tester les routes protégées")

print("\n" + "=" * 70)
if result.get('success'):
    print("✅ AUTH COMPLÈTE — JWT obtenu et fonctionnel !")
else:
    print("⚠️  AUTH ÉCHOUÉE — Voir détails ci-dessus")
print("=" * 70)
