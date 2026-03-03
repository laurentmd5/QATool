#!/usr/bin/env python3
"""
run_tests_real.py
═══════════════════════════════════════════════════════════════════════════════
Script RÉEL pour exécuter tous les tests et sauvegarder les résultats.
Pas de rapport théorique - tests VRAIS avec résultats RÉELS.
═══════════════════════════════════════════════════════════════════════════════
"""

import subprocess
import json
import sys
import os
from datetime import datetime
from pathlib import Path

# Config
TEST_FILES = [
    "test_all_flows.py",
    "test_comprehensive_simplified.py",
    "test_e2e_realistic.py",
    "test_regression.py",
]

RESULTS_FILE = "TEST_RESULTS_REAL.json"
SUMMARY_FILE = "TEST_RESULTS_SUMMARY.txt"

def run_test_file(test_file: str) -> dict:
    """Exécute un fichier de test avec pytest et retourne les résultats."""
    print(f"\n{'='*80}")
    print(f"🧪 EXÉCUTION: {test_file}")
    print(f"{'='*80}")
    
    try:
        # Exécuter avec pytest
        result = subprocess.run(
            [sys.executable, "-m", "pytest", test_file, "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        output = result.stdout + result.stderr
        print(output)
        
        # Parser les résultats
        lines = output.split('\n')
        passed = failed = 0
        
        for line in lines:
            if ' PASSED' in line:
                passed += 1
            elif ' FAILED' in line:
                failed += 1
        
        # Chercher le résumé
        for line in lines:
            if 'passed' in line and '==' in line:
                print(f"✅ Ligne de résumé: {line}")
        
        return {
            "file": test_file,
            "status": "SUCCESS" if result.returncode == 0 else "FAILED",
            "return_code": result.returncode,
            "passed": passed,
            "failed": failed,
            "output": output[:5000],  # Limiter la taille
            "timestamp": datetime.now().isoformat()
        }
    
    except FileNotFoundError:
        print(f"⚠️ Fichier non trouvé: {test_file}")
        return {
            "file": test_file,
            "status": "NOT_FOUND",
            "passed": 0,
            "failed": 0,
            "error": f"File not found: {test_file}",
            "timestamp": datetime.now().isoformat()
        }
    
    except subprocess.TimeoutExpired:
        print(f"⏱️ TIMEOUT lors de l'exécution de {test_file}")
        return {
            "file": test_file,
            "status": "TIMEOUT",
            "passed": 0,
            "failed": 0,
            "error": "Test execution timeout",
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return {
            "file": test_file,
            "status": "ERROR",
            "passed": 0,
            "failed": 0,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


def main():
    """Exécute tous les tests et génère un rapport."""
    print("\n" + "="*80)
    print("🚀 EXÉCUTION RÉELLE DES TESTS")
    print("="*80)
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Répertoire: {os.getcwd()}")
    print(f"Python: {sys.executable}")
    print("="*80)
    
    # Exécuter chaque test
    all_results = []
    total_passed = 0
    total_failed = 0
    
    for test_file in TEST_FILES:
        if Path(test_file).exists():
            result = run_test_file(test_file)
            all_results.append(result)
            total_passed += result.get("passed", 0)
            total_failed += result.get("failed", 0)
        else:
            print(f"⚠️ Fichier manquant: {test_file}")
    
    # Résumé global
    print("\n" + "="*80)
    print("📊 RÉSUMÉ GLOBAL")
    print("="*80)
    print(f"Total des tests executés: {len(all_results)}")
    print(f"Tests PASSED: {total_passed}")
    print(f"Tests FAILED: {total_failed}")
    print(f"Score: {total_passed}/{total_passed + total_failed}")
    
    # Sauvegarder en JSON
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "total_passed": total_passed,
            "total_failed": total_failed,
            "test_files": len(all_results),
            "results": all_results
        }, f, indent=2, ensure_ascii=False)
    print(f"\n✅ Résultats JSON sauvegardés: {RESULTS_FILE}")
    
    # Sauvegarder un résumé texte
    with open(SUMMARY_FILE, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("RÉSUMÉ DES TESTS - QATool v2\n")
        f.write("="*80 + "\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Python: {sys.executable}\n")
        f.write(f"Répertoire: {os.getcwd()}\n\n")
        
        for result in all_results:
            f.write(f"\n{'─'*80}\n")
            f.write(f"Fichier: {result['file']}\n")
            f.write(f"Status: {result.get('status', 'UNKNOWN')}\n")
            f.write(f"Passed: {result.get('passed', 0)}\n")
            f.write(f"Failed: {result.get('failed', 0)}\n")
            if 'error' in result:
                f.write(f"Erreur: {result['error']}\n")
        
        f.write(f"\n{'='*80}\n")
        f.write(f"TOTAL: {total_passed} PASSED, {total_failed} FAILED\n")
        f.write(f"{'='*80}\n")
    
    print(f"✅ Résumé texte sauvegardé: {SUMMARY_FILE}")
    
    return 0 if total_failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
