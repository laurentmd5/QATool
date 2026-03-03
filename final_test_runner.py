#!/usr/bin/env python3
"""
Test execution and reporting - FINAL VERSION
Collecte les résultats réels de tous les tests.
"""

import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime

def run_pytest(files, output_file):
    """Exécute pytest et sauvegarde dans un fichier."""
    cmd = [sys.executable, "-m", "pytest"] + files + ["-v", "--tb=short"]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(result.stdout)
            f.write("\n\n=== STDERR ===\n")
            f.write(result.stderr)
        
        print(f"[OK] Résultats sauvegardés dans {output_file}")
        print(f"[INFO] Return code: {result.returncode}")
        
        # Parser les résultats
        passed = failed = 0
        for line in result.stdout.split('\n'):
            if ' PASSED' in line:
                passed += 1
            elif ' FAILED' in line:
                failed += 1
        
        return passed, failed, result.returncode
    
    except Exception as e:
        print(f"[ERROR] {e}")
        return 0, 0, 1

def main():
    print("[INFO] Exécution des tests...")
    print("[INFO] Date:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print()
    
    results = {}
    
    # Test 1: test_all_flows.py
    print("[1/4] test_all_flows.py")
    p, f, ret = run_pytest(["test_all_flows.py"], "test_output_flows.txt")
    results["test_all_flows.py"] = {"passed": p, "failed": f, "return_code": ret}
    print(f"      Result: {p} passed, {f} failed (code {ret})\n")
    
    # Test 2: test_comprehensive_simplified.py
    print("[2/4] test_comprehensive_simplified.py")
    p, f, ret = run_pytest(["test_comprehensive_simplified.py"], "test_output_simplified.txt")
    results["test_comprehensive_simplified.py"] = {"passed": p, "failed": f, "return_code": ret}
    print(f"      Result: {p} passed, {f} failed (code {ret})\n")
    
    # Test 3: test_e2e_realistic.py
    print("[3/4] test_e2e_realistic.py")
    if Path("test_e2e_realistic.py").exists():
        p, f, ret = run_pytest(["test_e2e_realistic.py"], "test_output_e2e.txt")
        results["test_e2e_realistic.py"] = {"passed": p, "failed": f, "return_code": ret}
        print(f"      Result: {p} passed, {f} failed (code {ret})\n")
    else:
        print("      [WARNING] File not found\n")
    
    # Test 4: test_regression.py
    print("[4/4] test_regression.py")
    if Path("test_regression.py").exists():
        p, f, ret = run_pytest(["test_regression.py"], "test_output_regression.txt")
        results["test_regression.py"] = {"passed": p, "failed": f, "return_code": ret}
        print(f"      Result: {p} passed, {f} failed (code {ret})\n")
    else:
        print("      [WARNING] File not found\n")
    
    # Résumé
    print("[SUMMARY]")
    print("=" * 70)
    total_passed = sum(r["passed"] for r in results.values())
    total_failed = sum(r["failed"] for r in results.values())
    
    for name, result in results.items():
        status = "[PASS]" if result["return_code"] == 0 else "[FAIL]"
        print(f"{status} {name:40} {result['passed']:2} passed, {result['failed']:2} failed")
    
    print("=" * 70)
    print(f"TOTAL: {total_passed} PASSED, {total_failed} FAILED")
    print()
    
    # Report JSON
    report = {
        "timestamp": datetime.now().isoformat(),
        "total_passed": total_passed,
        "total_failed": total_failed,
        "results": results
    }
    
    with open("TEST_REPORT_FINAL.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"[OK] Report saved: TEST_REPORT_FINAL.json")

if __name__ == "__main__":
    main()
