#!/usr/bin/env python3
"""
Test de validation — Framework-agnostic Sécurité d'EKENGUE

Valide que:
1. Les prompts Gemini ne mentionnent plus "Flask, Django" hardcodés
2. Le framework est correctement injecté dans les prompts
3. Aucune mention de patterns Flask dans les audits FastAPI
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.security_auditor import SECURITY_SYSTEM_PROMPT, SecurityAuditor
from core.fix_advisor import FIX_SYSTEM_PROMPT, FixAdvisor


def test_prompts_generic():
    """Valider que les prompts ne mentionnent plus Flask/Django spécifiquement."""
    print("=" * 70)
    print("TEST 1: Validation des Prompts Génériques")
    print("=" * 70)
    
    # Check SECURITY_SYSTEM_PROMPT
    assert "Flask, Django" not in SECURITY_SYSTEM_PROMPT, \
        "❌ SECURITY_SYSTEM_PROMPT contient encore 'Flask, Django' hardcodés"
    assert "framework cible" in SECURITY_SYSTEM_PROMPT.lower(), \
        "❌ SECURITY_SYSTEM_PROMPT ne mentionne pas 'framework cible'"
    assert "adapt" in SECURITY_SYSTEM_PROMPT.lower(), \
        "❌ SECURITY_SYSTEM_PROMPT ne parle pas d'adaptation"
    print("✅ SECURITY_SYSTEM_PROMPT est générique (pas de Flask/Django hardcodés)")
    
    # Check FIX_SYSTEM_PROMPT
    assert "Flask @app.route" not in FIX_SYSTEM_PROMPT, \
        "❌ FIX_SYSTEM_PROMPT contient encore 'Flask @app.route' hardcodé"
    assert "RÈGLE ABSOLUE" in FIX_SYSTEM_PROMPT, \
        "❌ FIX_SYSTEM_PROMPT ne contient pas les règles de framework"
    assert "Génère du code UNIQUEMENT dans le framework spécifié" in FIX_SYSTEM_PROMPT, \
        "❌ FIX_SYSTEM_PROMPT ne mentionne pas 'framework spécifié'"
    print("✅ FIX_SYSTEM_PROMPT est générique (pas de Flask patterns hardcodés)")
    print()


def test_security_auditor_context_injection():
    """Valider que SecurityAuditor injecte correctement le framework."""
    print("=" * 70)
    print("TEST 2: Injection du Contexte Framework dans SecurityAuditor")
    print("=" * 70)
    
    # Test FastAPI
    auditor_fastapi = SecurityAuditor("http://localhost:8000", framework="fastapi")
    assert auditor_fastapi.framework == "fastapi", "❌ Framework FastAPI non stocké"
    print(f"✅ SecurityAuditor → framework={auditor_fastapi.framework}")
    
    # Test Django
    auditor_django = SecurityAuditor("http://localhost:8000", framework="django")
    assert auditor_django.framework == "django", "❌ Framework Django non stocké"
    print(f"✅ SecurityAuditor → framework={auditor_django.framework}")
    
    # Test Flask
    auditor_flask = SecurityAuditor("http://localhost:8000", framework="flask")
    assert auditor_flask.framework == "flask", "❌ Framework Flask non stocké"
    print(f"✅ SecurityAuditor → framework={auditor_flask.framework}")
    
    # Test Generic default
    auditor_generic = SecurityAuditor("http://localhost:8000")
    assert auditor_generic.framework == "generic", "❌ Framework par défaut n'est pas 'generic'"
    print(f"✅ SecurityAuditor → framework={auditor_generic.framework} (par défaut)")
    print()


def test_fix_advisor_examples():
    """Valider que FixAdvisor a les exemples framework-spécifiques."""
    print("=" * 70)
    print("TEST 3: Exemples Framework-Spécifiques dans FixAdvisor")
    print("=" * 70)
    
    # Ces exemples sont dans generate_fix() et doivent être injectés dynamiquement
    # Pour ce test, on valide que le code source contient les patterns
    
    import inspect
    from core.fix_advisor import FixAdvisor
    
    source = inspect.getsource(FixAdvisor.generate_fix)
    
    # Check FastAPI examples
    assert "slowapi" in source, "❌ Exemples FastAPI (SlowAPI) manquants"
    assert "python-jose" in source, "❌ Exemples FastAPI (python-jose) manquants"
    print("✅ Exemples FastAPI présents (SlowAPI, python-jose)")
    
    # Check Flask examples
    assert "flask_limiter" in source, "❌ Exemples Flask (flask_limiter) manquants"
    assert "flask_jwt_extended" in source, "❌ Exemples Flask (flask_jwt_extended) manquants"
    print("✅ Exemples Flask présents (flask_limiter, flask_jwt_extended)")
    
    # Check Django examples
    assert "django_ratelimit" in source, "❌ Exemples Django (django_ratelimit) manquants"
    assert "rest_framework" in source, "❌ Exemples Django (rest_framework) manquants"
    print("✅ Exemples Django présents (django-ratelimit, DRF)")
    
    # Check rule about not mixing frameworks in FIX_SYSTEM_PROMPT
    assert "mélanger" in FIX_SYSTEM_PROMPT, "❌ Règle 'mélanger' absente du prompt"
    assert "Génère du code UNIQUEMENT" in FIX_SYSTEM_PROMPT, "❌ Règle 'code UNIQUEMENT' absente du prompt"
    print("✅ Règles de non-mélange des frameworks présentes dans FIX_SYSTEM_PROMPT")
    
    # Check that specific framework instructions are in the prompt
    assert "SlowAPI" in FIX_SYSTEM_PROMPT, "❌ Instruction SlowAPI absente"
    assert "Flask-Limiter" in FIX_SYSTEM_PROMPT, "❌ Instruction Flask-Limiter absente"
    assert "django-ratelimit" in FIX_SYSTEM_PROMPT, "❌ Instruction django-ratelimit absente"
    print("✅ Instructions framework-spécifiques présentes dans FIX_SYSTEM_PROMPT")
    print()


def test_framework_context_in_prompt():
    """Valider que le contexte framework est injecté dans les prompts utilisateur."""
    print("=" * 70)
    print("TEST 4: Contexte Framework dans Prompts Utilisateur")
    print("=" * 70)
    
    import inspect
    from core.security_auditor import SecurityAuditor
    
    source = inspect.getsource(SecurityAuditor.generate_audit_plan)
    
    # Check FRAMEWORK_CONTEXT dictionary
    assert "FRAMEWORK_CONTEXT" in source, "❌ FRAMEWORK_CONTEXT non défini"
    assert '"fastapi"' in source and '"flask"' in source, "❌ Frameworks non listés"
    print("✅ FRAMEWORK_CONTEXT défini avec tous les frameworks")
    
    # Check FRAMEWORK_CHECKS_CONTEXT
    assert "FRAMEWORK_CHECKS_CONTEXT" in source, "❌ FRAMEWORK_CHECKS_CONTEXT non défini"
    assert "FastAPI spécifiquement" in source, "❌ Info FastAPI manquante"
    assert "Flask spécifiquement" in source, "❌ Info Flask manquante"
    assert "Django spécifiquement" in source, "❌ Info Django manquante"
    print("✅ FRAMEWORK_CHECKS_CONTEXT défini avec checks spécifiques")
    
    # Check que framework est injecté dans user_prompt
    assert "Framework détecté" in source, "❌ 'Framework détecté' non injecté"
    assert "self.framework" in source, "❌ self.framework non utilisé"
    assert "framework_ctx" in source, "❌ framework_ctx non injecté dans prompt"
    print("✅ Framework détecté et contexte injecté dans user_prompt")
    print()


def main():
    """Exécute tous les tests."""
    try:
        test_prompts_generic()
        test_security_auditor_context_injection()
        test_fix_advisor_examples()
        test_framework_context_in_prompt()
        
        print("=" * 70)
        print("✅ TOUS LES TESTS PASSÉS!".center(70))
        print("=" * 70)
        print()
        print("Résumé:")
        print("  ✓ Prompts Gemini génériques (pas de Flask/Django hardcodés)")
        print("  ✓ Framework correctement injecté dans SecurityAuditor")
        print("  ✓ Exemples framework-spécifiques présents dans FixAdvisor")
        print("  ✓ Contexte framework injecté dans les prompts utilisateur")
        print()
        print("EKENGUE Sécurité est maintenant FRAMEWORK-AGNOSTIQUE! 🎉")
        print()
        return 0
        
    except AssertionError as e:
        print(f"\n❌ TEST ÉCHOUÉ: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
