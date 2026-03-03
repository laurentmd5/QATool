#!/usr/bin/env python3
"""
run_all_tests.py
Exécute toutes les phases de tests et génère un rapport.
"""

import subprocess
import json
from datetime import datetime
from pathlib import Path

def run_test_suite(test_file, name):
    """Execute a pytest suite and capture results."""
    print(f"\n{'='*80}")
    print(f"Running: {name}")
    print(f"File: {test_file}")
    print(f"{'='*80}\n")
    
    try:
        result = subprocess.run(
            ["python", "-m", "pytest", test_file, "-v", "--tb=short", "-q"],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        
        # Count results
        passed = result.stdout.count(" PASSED")
        failed = result.stdout.count(" FAILED")
        
        return {
            "name": name,
            "file": test_file,
            "passed": passed,
            "failed": failed,
            "status": "PASS" if failed == 0 else "FAIL",
            "returncode": result.returncode
        }
    
    except subprocess.TimeoutExpired:
        print(f"❌ Test suite timed out (>120s)")
        return {
            "name": name,
            "file": test_file,
            "status": "TIMEOUT",
            "error": "Test execution timeout"
        }
    
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return {
            "name": name,
            "file": test_file,
            "status": "ERROR",
            "error": str(e)
        }

def main():
    """Main test runner."""
    
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║           QATool v2 - COMPREHENSIVE TEST EXECUTION REPORT                 ║
║                                                                            ║
║  Category: Units + Integration + E2E                                       ║
║  Timestamp: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """                                         ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    results = []
    
    # ════════════════════════════════════════════════════════════════════════════
    # PHASE 1: Unit Tests (Simplified)
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("PHASE 1: SIMPLIFIED COMPREHENSIVE TESTS")
    print("         (Unit + Integration + E2E Scenarios)")
    print("="*80)
    
    r1 = run_test_suite(
        "test_comprehensive_simplified.py",
        "Comprehensive Functional Tests"
    )
    results.append(r1)
    
    # ════════════════════════════════════════════════════════════════════════════
    # PHASE 2: Existing E2E Tests
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("PHASE 2: EXISTING TEST SUITES")
    print("         (Regression + Flow Validation)")
    print("="*80)
    
    r2 = run_test_suite(
        "test_all_flows.py",
        "All Program Flows"
    )
    results.append(r2)
    
    # ════════════════════════════════════════════════════════════════════════════
    # PHASE 3: E2E Realistic Scenarios
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("PHASE 3: E2E REALISTIC SCENARIOS")
    print("="*80)
    
    r3 = run_test_suite(
        "test_e2e_realistic.py",
        "Realistic User Scenarios"
    )
    results.append(r3)
    
    # ════════════════════════════════════════════════════════════════════════════
    # GENERATE REPORT
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("TEST EXECUTION SUMMARY")
    print("="*80 + "\n")
    
    total_passed = 0
    total_failed = 0
    all_passed = True
    
    for result in results:
        print(f"\n{result['name']}")
        print(f"  File: {result['file']}")
        
        if "passed" in result:
            print(f"  ✅ Passed: {result['passed']}")
            print(f"  ❌ Failed: {result['failed']}")
            print(f"  Status: {result['status']}")
            
            total_passed += result.get("passed", 0)
            total_failed += result.get("failed", 0)
            
            if result["status"] != "PASS":
                all_passed = False
        else:
            print(f"  Status: {result['status']}")
            if "error" in result:
                print(f"  Error: {result['error']}")
            all_passed = False
    
    # Save report
    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_passed": total_passed,
            "total_failed": total_failed,
            "all_passed": all_passed
        },
        "results": results
    }
    
    with open("test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print("\n" + "="*80)
    print(f"\n📊 OVERALL: {total_passed} PASSED, {total_failed} FAILED")
    print(f"📄 Report saved to: test_report.json")
    print(f"\n{'✅ ALL TESTS PASSED!' if all_passed else '❌ SOME TESTS FAILED'}")
    print("\n" + "="*80)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())
