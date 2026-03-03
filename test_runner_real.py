#!/usr/bin/env python3
"""
Test runner simple - Exécute les tests et affiche les résultats RÉELS.
"""

import subprocess
import sys
import json
from pathlib import Path

def execute_pytest(test_file):
    """Exécute pytest sur un fichier de test."""
    print(f"\n{'='*80}")
    print(f"[TEST] EXECUTION DE: {test_file}")
    print(f"{'='*80}\n")
    
    result = subprocess.run(
        [sys.executable, "-m", "pytest", test_file, "-v", "--tb=line"],
        capture_output=True,
        text=True,
        timeout=120
    )
    
    # Afficher la sortie
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)
    
    # Parser les résultats
    output_lines = result.stdout.split('\n')
    passed = sum(1 for line in output_lines if ' PASSED' in line)
    failed = sum(1 for line in output_lines if ' FAILED' in line)
    
    # Trouver la ligne de résumé
    for line in output_lines:
        if 'passed' in line or 'failed' in line:
            if '==' in line:
                print(f"\n[SUMMARY] {line}")
    
    return {
        "file": test_file,
        "passed": passed,
        "failed": failed,
        "returncode": result.returncode,
        "output": result.stdout
    }

def main():
    test_files = [
        "test_all_flows.py",
        "test_comprehensive_simplified.py",
        "test_e2e_realistic.py",
        "test_regression.py"
    ]
    
    print("\n" + "="*80)
    print("[REAL] EXECUTION REELLE DES TESTS - QATool v2")
    print("="*80)
    
    results = []
    total_passed = 0
    total_failed = 0
    
    for test_file in test_files:
        if Path(test_file).exists():
            try:
                result = execute_pytest(test_file)
                results.append(result)
                total_passed += result["passed"]
                total_failed += result["failed"]
            except Exception as e:
                print(f"[ERROR] Erreur avec {test_file}: {e}")
        else:
            print(f"[WARNING] Fichier manquant: {test_file}")
    
    # Résumé final
    print("\n" + "="*80)
    print("[SUMMARY] RESUME GLOBAL")
    print("="*80)
    
    for result in results:
        status = "[PASS]" if result["returncode"] == 0 else "[FAIL]"
        print(f"{status} | {result['file']:40} | {result['passed']:2} passed, {result['failed']:2} failed")
    
    print(f"\n{'─'*80}")
    print(f"TOTAL: {total_passed} PASSED, {total_failed} FAILED")
    if total_failed == 0:
        print(f"[SUCCESS] TOUS LES TESTS PASSENT!")
    else:
        print(f"[WARNING] {total_failed} tests ont échoué")
    print(f"{'─'*80}\n")
    
    # Sauvegarder en JSON
    with open("TEST_RESULTS_FINAL.json", "w") as f:
        json.dump({
            "total_passed": total_passed,
            "total_failed": total_failed,
            "test_files": len(results),
            "details": results
        }, f, indent=2)
    
    print("[OK] Résultats sauvegardés dans TEST_RESULTS_FINAL.json")

if __name__ == "__main__":
    main()
