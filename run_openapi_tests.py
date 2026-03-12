#!/usr/bin/env python3
"""
run_openapi_tests.py
═════════════════════════════════════════════════════════════════════════════════
Script pour tester le FIX JWT Injection Intelligente et le workflow OpenAPI complet

Lance:
  1. Tests unitaires (detect_auth_scheme + inject_token)
  2. Tests de workflow complet (3 APIs différentes: phone, email, api_key)
  3. Rapport d'exécution complet

Utilisation:
  python run_openapi_tests.py
  python run_openapi_tests.py --verbose
  python run_openapi_tests.py --unit-only
  python run_openapi_tests.py --workflow-only
"""

import sys
import subprocess
import argparse
from pathlib import Path


def print_header(title):
    """Affiche un header formaté"""
    print("\n" + "=" * 80)
    print(f"🧪 {title}")
    print("=" * 80 + "\n")


def run_tests(test_file, verbose=False):
    """Lance les tests pytest sur un fichier"""
    cmd = ["pytest", test_file, "-v", "--tb=short"]
    
    if verbose:
        cmd.append("-s")
    
    result = subprocess.run(cmd, cwd=Path(__file__).parent)
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(
        description="Tester le FIX JWT Injection & OpenAPI Workflow"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Afficher stdout (messages de test)"
    )
    parser.add_argument(
        "--unit-only",
        action="store_true",
        help="Exécuter seulement les tests unitaires"
    )
    parser.add_argument(
        "--workflow-only",
        action="store_true",
        help="Exécuter seulement les tests de workflow"
    )
    
    args = parser.parse_args()
    
    base_path = Path(__file__).parent
    tests_dir = base_path / "tests"
    unit_tests = tests_dir / "test_jwt_injection_fix.py"
    workflow_tests = tests_dir / "test_openapi_workflow_complete.py"
    
    results = {}
    
    # ─────────────────────────────────────────────────────────────────────────
    # TESTS UNITAIRES
    # ─────────────────────────────────────────────────────────────────────────
    if not args.workflow_only:
        print_header("TESTS UNITAIRES — JWT Injection Intelligente")
        print(f"Fichier: {unit_tests.name}\n")
        print("Classes testées:")
        print("  ✓ TestDetectAuthScheme (9 tests)")
        print("    - Bearer Token, API Key (header/query), Basic Auth")
        print("    - OAuth2, Custom schemes, OpenID Connect")
        print("    - Pattern matching, no auth")
        print("")
        print("  ✓ TestInjectToken (9 tests)")
        print("    - Injection Bearer, API Key, Basic, Custom, OAuth2")
        print("    - Session headers sync, token preview")
        print("")
        print("  ✓ TestIntegrationAuthSchemeAndInjection (3 tests)")
        print("    - Full flow: detect + inject")
        print("    - Fallback on detection error")
        print("")
        print("  ✓ TestRobustness (4 tests)")
        print("    - Malformed schemes, exceptions")
        print("    - Very long tokens, special characters")
        print("")
        
        success = run_tests(str(unit_tests), args.verbose)
        results['unit'] = success
        
        if success:
            print("\n✅ TESTS UNITAIRES: SUCCESS")
        else:
            print("\n❌ TESTS UNITAIRES: FAILED")
    
    # ─────────────────────────────────────────────────────────────────────────
    # TESTS DE WORKFLOW COMPLET
    # ─────────────────────────────────────────────────────────────────────────
    if not args.unit_only:
        print_header("TESTS DE WORKFLOW COMPLET — OpenAPI Mode")
        print(f"Fichier: {workflow_tests.name}\n")
        print("Classes testées:")
        print("  ✓ TestPhoneBasedAPIWorkflow (2 tests)")
        print("    - Complete workflow avec phone-based API (KoCo)")
        print("    - Retry on invalid credentials (401)")
        print("")
        print("  ✓ TestEmailBasedAPIWorkflow (1 test)")
        print("    - Complete workflow avec email-based API")
        print("")
        print("  ✓ TestAPIKeyWorkflow (1 test)")
        print("    - Detection et injection d'API Key")
        print("")
        print("  ✓ TestMultipleAPIsCompatibility (1 test)")
        print("    - Même code compatible avec 3 APIs différentes")
        print("")
        print("  ✓ TestErrorHandling (2 tests)")
        print("    - Missing securitySchemes")
        print("    - Malformed spec")
        print("")
        
        success = run_tests(str(workflow_tests), args.verbose)
        results['workflow'] = success
        
        if success:
            print("\n✅ TESTS DE WORKFLOW: SUCCESS")
        else:
            print("\n❌ TESTS DE WORKFLOW: FAILED")
    
    # ─────────────────────────────────────────────────────────────────────────
    # RÉSUMÉ FINAL
    # ─────────────────────────────────────────────────────────────────────────
    print_header("RÉSUMÉ FINAL")
    
    if results:
        for test_type, success in results.items():
            status = "✅ PASS" if success else "❌ FAIL"
            label = "Tests Unitaires" if test_type == 'unit' else "Tests Workflow"
            print(f"{status:10} | {label}")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print(f"\nTotal: {passed}/{total} catégories réussies")
    
    if all(results.values()):
        print("\n🎉 TOUS LES TESTS: SUCCESS!")
        return 0
    else:
        print("\n⚠️  CERTAINS TESTS ONT ÉCHOUÉ")
        return 1


if __name__ == '__main__':
    sys.exit(main())
