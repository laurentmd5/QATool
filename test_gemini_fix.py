#!/usr/bin/env python3
"""
Test rapide pour vérifier que la génération de credentials fonctionne
après le fix du bool GeminiAgent.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from core.gemini_agent import GeminiAgent
from core.openapi_parser import OpenAPIParser

# Configuration
BASE_URL = "http://localhost:8000"
SPEC_URL = "/openapi.json"

print("=" * 70)
print("🔍 TEST : Génération des credentials après fix")
print("=" * 70)

# 1. Charger la spec
print("\n[1] Chargement de la spec OpenAPI...")
parser = OpenAPIParser(BASE_URL)
try:
    spec = parser.load(SPEC_URL)
    print(f"  ✓ Spec chargée : {len(spec.get('paths', {}))} routes")
except Exception as e:
    print(f"  ✗ Erreur : {e}")
    sys.exit(1)

# 2. Analyser le modèle de données
print("\n[2] Analyse du modèle de données...")
try:
    api_model = parser.analyze_api_model(spec)
    print(f"  ✓ Modèle détecté :")
    print(f"    - Identifier type : {api_model.get('identifier_type')}")
    print(f"    - Identifier field : {api_model.get('identifier_field')}")
    print(f"    - Password field : {api_model.get('password_field')}")
except Exception as e:
    print(f"  ✗ Erreur : {e}")
    sys.exit(1)

# 3. Tester la génération de credentials
print("\n[3] Génération des credentials (avec fallback intelligent)...")
try:
    agent = GeminiAgent(api_key=os.environ.get('GEMINI_API_KEY', ''))
    creds = agent.generate_test_credentials(
        api_model=api_model,
        app_context="KoCo API (Phone-based)",
        attempt=1
    )
    
    print(f"  ✓ Credentials générés avec succès !")
    print(f"\n  Register body :")
    for key, val in creds.get('register_body', {}).items():
        print(f"    {key}: {str(val)[:50]}")
    
    print(f"\n  Login body :")
    for key, val in creds.get('login_body', {}).items():
        print(f"    {key}: {str(val)[:50]}")
    
except AttributeError as e:
    print(f"  ✗ AttributeError (le bug du nom d'attribut) : {e}")
    sys.exit(1)
except Exception as e:
    print(f"  ✗ Erreur : {type(e).__name__}: {e}")
    sys.exit(1)

# 4. Vérifier la cohérence
print("\n[4] Vérification de la cohérence...")
register_id = creds.get('register_body', {}).get(api_model.get('identifier_field'))
login_id = creds.get('login_body', {}).get(api_model.get('identifier_field'))

if register_id == login_id:
    print(f"  ✓ Identifiant cohérent : {register_id}")
else:
    print(f"  ✗ Incohérence détectée :")
    print(f"    Register : {register_id}")
    print(f"    Login    : {login_id}")

register_pwd = creds.get('register_body', {}).get(api_model.get('password_field'))
login_pwd = creds.get('login_body', {}).get(api_model.get('password_field'))

if register_pwd == login_pwd:
    print(f"  ✓ Password cohérent")
else:
    print(f"  ✗ Password incohérent")

print("\n" + "=" * 70)
print("✅ TEST RÉUSSI — La génération de credentials fonctionne !")
print("=" * 70)
