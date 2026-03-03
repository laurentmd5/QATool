"""
test_all_comprehensive.py
Master test runner - exécute tous les tests: unitaires, intégration, E2E
Génère un rapport exhaustif de couverture.
"""

import subprocess
import json
import os
from datetime import datetime
from pathlib import Path


class TestReportGenerator:
    """Générateur de rapport de test exhaustif."""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "suites": {},
            "summary": {
                "total_suites": 0,
                "total_tests": 0,
                "total_passed": 0,
                "total_failed": 0,
                "total_errors": 0,
                "overall_pass_rate": 0.0
            }
        }
    
    def run_test_suite(self, suite_name: str, test_file: str, description: str):
        """Exécute une suite de tests et capture les résultats."""
        
        print(f"\n{'='*80}")
        print(f"  SUITE: {suite_name}")
        print(f"  {description}")
        print(f"{'='*80}\n")
        
        try:
            # Run with pytest-json output
            cmd = [
                "python", "-m", "pytest",
                test_file,
                "-v",
                "--tb=short",
                "-s",
                "--json-report",
                f"--json-report-file={test_file}.json",
                "--json-report-omit=log"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            # Parse json report if available
            json_file = f"{test_file}.json"
            if os.path.exists(json_file):
                with open(json_file, 'r') as f:
                    report = json.load(f)
                    
                    suite_result = {
                        "file": test_file,
                        "status": "PASS" if report.get("summary", {}).get("total_passed") == report.get("summary", {}).get("total") else "FAIL",
                        "total": len(report.get("tests", [])),
                        "passed": report.get("summary", {}).get("total_passed", 0),
                        "failed": report.get("summary", {}).get("total_failed", 0),
                        "errors": report.get("summary", {}).get("total_error", 0),
                        "duration": report.get("duration", 0)
                    }
            else:
                # Fallback: parse stdout
                passed = result.stdout.count(" PASSED")
                failed = result.stdout.count(" FAILED")
                total = passed + failed
                
                suite_result = {
                    "file": test_file,
                    "status": "PASS" if failed == 0 else "FAIL",
                    "total": total,
                    "passed": passed,
                    "failed": failed,
                    "errors": 0,
                    "duration": 0
                }
            
            self.results["suites"][suite_name] = suite_result
            
            # Print summary
            status_icon = "✅" if suite_result["status"] == "PASS" else "❌"
            print(f"\n{status_icon} {suite_name}: {suite_result['passed']}/{suite_result['total']} passed")
            
            if suite_result["failed"] > 0:
                print(f"   ⚠️  {suite_result['failed']} failed")
            
            if suite_result["errors"] > 0:
                print(f"   ⚠️  {suite_result['errors']} errors")
            
            return suite_result
            
        except subprocess.TimeoutExpired:
            print(f"❌ {suite_name}: TIMEOUT (>120s)")
            self.results["suites"][suite_name] = {
                "file": test_file,
                "status": "TIMEOUT",
                "error": "Test execution timeout"
            }
            return None
        
        except Exception as e:
            print(f"❌ {suite_name}: ERROR - {str(e)}")
            self.results["suites"][suite_name] = {
                "file": test_file,
                "status": "ERROR",
                "error": str(e)
            }
            return None
    
    def calculate_summary(self):
        """Calcule le résumé global."""
        total_tests = 0
        total_passed = 0
        total_failed = 0
        total_errors = 0
        
        for suite in self.results["suites"].values():
            if "total" in suite:
                total_tests += suite["total"]
                total_passed += suite.get("passed", 0)
                total_failed += suite.get("failed", 0)
                total_errors += suite.get("errors", 0)
        
        self.results["summary"]["total_suites"] = len(self.results["suites"])
        self.results["summary"]["total_tests"] = total_tests
        self.results["summary"]["total_passed"] = total_passed
        self.results["summary"]["total_failed"] = total_failed
        self.results["summary"]["total_errors"] = total_errors
        
        if total_tests > 0:
            self.results["summary"]["overall_pass_rate"] = (total_passed / total_tests) * 100
    
    def generate_report(self):
        """Génère le rapport final."""
        
        print(f"\n{'='*80}")
        print(f"  TEST REPORT SUMMARY")
        print(f"{'='*80}\n")
        
        summary = self.results["summary"]
        
        print(f"Total Test Suites: {summary['total_suites']}")
        print(f"Total Tests: {summary['total_tests']}")
        print(f"Passed: {summary['total_passed']}")
        print(f"Failed: {summary['total_failed']}")
        print(f"Errors: {summary['total_errors']}")
        print(f"Pass Rate: {summary['overall_pass_rate']:.1f}%\n")
        
        print("Suite Results:")
        print("-" * 80)
        
        for suite_name, suite_result in self.results["suites"].items():
            status_icon = "✅" if suite_result["status"] == "PASS" else "❌"
            
            if "total" in suite_result:
                print(f"{status_icon} {suite_name:40} {suite_result['passed']:3}/{suite_result['total']:3}")
            else:
                print(f"❌ {suite_name:40} {suite_result['status']}")
        
        print("-" * 80)
        
        # Save report to JSON
        report_file = "test_report_comprehensive.json"
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n📄 Report saved to: {report_file}")
        
        return summary["overall_pass_rate"]


# ══════════════════════════════════════════════════════════════════════════════
# MAIN TEST EXECUTION
# ══════════════════════════════════════════════════════════════════════════════

def main():
    """Exécute tous les suites de tests."""
    
    print("""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                  QATool v2 - COMPREHENSIVE TEST SUITE                         ║
║                                                                               ║
║  Testing: Units + Integration + End-to-End                                    ║
║  Coverage: All features and scenarios                                         ║
╚═══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    generator = TestReportGenerator()
    
    # ════════════════════════════════════════════════════════════════════════════
    # TIER 1: UNIT TESTS
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("TIER 1: UNIT TESTS (Individual Component Testing)")
    print("="*80)
    
    generator.run_test_suite(
        "Unit Tests - Core Components",
        "test_units_comprehensive.py",
        "AuthManager, TestExecutor, HistoryDB, Notifier, GeminiAgent"
    )
    
    # ════════════════════════════════════════════════════════════════════════════
    # TIER 2: INTEGRATION TESTS
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("TIER 2: INTEGRATION TESTS (Component Interaction)")
    print("="*80)
    
    generator.run_test_suite(
        "Integration Tests - Component Interaction",
        "test_integration_comprehensive.py",
        "Auth+Executor, Executor+History, History+Notifier, Gemini+Executor, CLI"
    )
    
    # ════════════════════════════════════════════════════════════════════════════
    # TIER 3: END-TO-END TESTS
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("TIER 3: END-TO-END TESTS (Complete User Scenarios)")
    print("="*80)
    
    generator.run_test_suite(
        "E2E Tests - Standard Testing",
        "test_e2e_comprehensive.py",
        "Complete testing workflows with auth, execution, and history"
    )
    
    # ════════════════════════════════════════════════════════════════════════════
    # TIER 4: EXISTING TEST SUITES
    # ════════════════════════════════════════════════════════════════════════════
    
    print("\n" + "="*80)
    print("TIER 4: EXISTING TEST SUITES (Regression & Coverage)")
    print("="*80)
    
    generator.run_test_suite(
        "All Flows Tests",
        "test_all_flows.py",
        "8 major usage flows (standard, security, sentinel, etc.)"
    )
    
    # ════════════════════════════════════════════════════════════════════════════
    # GENERATE FINAL REPORT
    # ════════════════════════════════════════════════════════════════════════════
    
    generator.calculate_summary()
    pass_rate = generator.generate_report()
    
    # Exit code based on pass rate
    if pass_rate == 100.0:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    elif pass_rate >= 90.0:
        print("\n⚠️  SOME TESTS FAILED (Pass Rate < 100%)")
        return 1
    else:
        print("\n❌ CRITICAL FAILURES DETECTED")
        return 1


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
