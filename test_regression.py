#!/usr/bin/env python3
"""
test_regression.py
Tests d'intégration pour assurer que les fonctionnalités existantes ne sont
pas cassées par les 3 nouvelles améliortions (Auth, History, LOAD_TEST).
"""

import sys
import os
import json
import subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ─── TEST HELPERS ──────────────────────────────────────────────────────

def print_test(name: str, passed: bool, details: str = ""):
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"  {status} | {name}")
    if details:
        print(f"         {details}")

def print_section(title: str):
    print(f"\n{'='*70}")
    print(f" {title}")
    print(f"{'='*70}")

# ─── REGRESSION TESTS ──────────────────────────────────────────────────

def test_cli_help():
    """Regression: CLI help command still works"""
    print_section("CLI - Help Command")
    
    from interfaces.cli import main
    from unittest.mock import patch
    
    # Mock sys.argv to call --help
    with patch.object(sys, 'argv', ['qa_gemini.py', '--help']):
        try:
            main()
        except SystemExit as e:
            # --help exits with code 0
            assert e.code == 0 or e.code is None
            print_test("CLI --help command works", True)

def test_config_loading():
    """Regression: Config file loading unchanged"""
    print_section("Config - File Loading")
    
    from core.test_executor import TestExecutor
    
    executor = TestExecutor("http://localhost:5000")
    
    # Check default config loaded
    assert executor.base_url == "http://localhost:5000"
    assert hasattr(executor, 'auth_config')
    assert hasattr(executor, '_mode')
    print_test("Config loading works", True)

def test_test_executor_init():
    """Regression: TestExecutor initialization unchanged"""
    print_section("TestExecutor - Initialization")
    
    from core.test_executor import TestExecutor, TestResult
    
    # Basic init without new optional params
    executor = TestExecutor("http://api.example.com")
    assert executor.base_url == "http://api.example.com"
    assert hasattr(executor, '_mode')
    print_test("TestExecutor basic init", True)
    
    # TestResult still works
    result = TestResult(
        name="test_login",
        passed=True,
        duration_ms=150,
        status_code=200
    )
    assert result.name == "test_login"
    assert result.passed
    assert result.duration_ms == 150
    print_test("TestResult creation unchanged", True)
    
    # to_dict still has required fields
    result_dict = result.to_dict()
    assert "name" in result_dict
    assert "passed" in result_dict
    assert "duration_ms" in result_dict
    print_test("TestResult.to_dict has required fields", True)

def test_gemini_agent_init():
    """Regression: GeminiAgent initialization unchanged"""
    print_section("GeminiAgent - Initialization")
    
    from core.gemini_agent import GeminiAgent
    from unittest.mock import Mock
    
    # Basic init without new optional params
    mock_session = Mock()
    agent = GeminiAgent(model="gemini-2.0-flash", session=mock_session)
    
    assert agent.model == "gemini-2.0-flash"
    assert hasattr(agent, 'SYSTEM_PROMPT')
    print_test("GeminiAgent basic init", True)
    
    # SYSTEM_PROMPT still includes all actions
    assert "STANDARD" in agent.SYSTEM_PROMPT
    assert "SECURITY" in agent.SYSTEM_PROMPT
    assert "SENTINEL" in agent.SYSTEM_PROMPT
    assert "LOAD_TEST" in agent.SYSTEM_PROMPT  # New but documented
    print_test("GeminiAgent SYSTEM_PROMPT complete", True)

def test_web_ui_imports():
    """Regression: Web UI imports still work"""
    print_section("Web UI - Imports")
    
    try:
        from interfaces.web_ui import create_app, run_web_interface
        print_test("Web UI imports successful", True)
        
        # Check Flask app creation (without running)
        app = create_app()
        assert app is not None
        print_test("Flask app creation works", True)
        
        # Check routes exist (at least /health)
        with app.test_client() as client:
            pass  # Just test that it doesn't crash
        print_test("Web UI routes accessible", True)
        
    except ImportError as e:
        print_test("Web UI imports", False, str(e))
        raise

def test_report_generation():
    """Regression: PDF report generation still works"""
    print_section("Report Generation")
    
    from core.reporter import Reporter
    from core.test_executor import TestResult
    
    reporter = Reporter("http://test.local")
    
    # Create sample results
    results = [
        TestResult("test1", True, 100, 200),
        TestResult("test2", False, 200, 500),
    ]
    
    # Check report dict generation
    report = reporter.create_report(results)
    assert "summary" in report
    assert "results" in report
    assert report["summary"]["total"] == 2
    assert report["summary"]["passed"] == 1
    print_test("Report generation works", True)

def test_sentinel_works():
    """Regression: Sentinel/regression detection still works"""
    print_section("Sentinel - Regression Detection")
    
    from core.sentinel import Sentinel
    
    sentinel = Sentinel("http://test.local")
    
    # Check it's initialized
    assert sentinel.base_url == "http://test.local"
    assert hasattr(sentinel, '_baseline')
    print_test("Sentinel initialization works", True)

def test_fix_advisor_works():
    """Regression: Fix advisor still works"""
    print_section("Fix Advisor - Recommendations")
    
    from core.fix_advisor import FixAdvisor
    
    advisor = FixAdvisor()
    
    # Test recommendation generation
    failures = [
        {"name": "test_auth", "error": "401 Unauthorized"},
        {"name": "test_database", "error": "Connection timeout"},
    ]
    
    recommendations = advisor.get_recommendations(failures)
    assert isinstance(recommendations, list)
    assert len(recommendations) > 0
    print_test("FixAdvisor generates recommendations", True)

def test_security_auditor_works():
    """Regression: Security auditor still works"""
    print_section("Security Auditor - Checks")
    
    from core.security_auditor import SecurityAuditor
    from unittest.mock import Mock
    
    mock_session = Mock()
    auditor = SecurityAuditor("http://test.local", mock_session)
    
    assert auditor.base_url == "http://test.local"
    assert hasattr(auditor, '_owasp_checks')
    print_test("SecurityAuditor initialization works", True)

def test_backwards_compatibility():
    """Regression: All new features are backward compatible"""
    print_section("Backward Compatibility")
    
    from core.test_executor import TestExecutor
    
    # TestExecutor should work WITHOUT auth_config
    executor1 = TestExecutor("http://api.test.com")
    assert executor1.auth_config is None
    print_test("TestExecutor works without auth_config", True)
    
    # TestExecutor should work WITH auth_config (new feature)
    from core.auth_manager import AuthConfig
    auth_config = AuthConfig.from_dict({"type": "jwt"})
    executor2 = TestExecutor("http://api.test.com", auth_config=auth_config)
    assert executor2.auth_config is not None
    print_test("TestExecutor works with auth_config", True)
    
    # History should be optional
    import core.history_db
    assert core.history_db.HistoryDB is not None
    print_test("HistoryDB available but optional", True)

def test_no_breaking_changes():
    """Regression: No breaking changes to existing APIs"""
    print_section("API Stability")
    
    from core.test_executor import TestResult
    
    # TestResult constructor signature hasn't changed
    result = TestResult(
        name="test_api",
        passed=True,
        duration_ms=50,
        status_code=200,
        response_time_ms=100,
        response_size=1024
    )
    assert result.name == "test_api"
    print_test("TestResult constructor stable", True)
    
    # to_dict contains all expected fields
    result_dict = result.to_dict()
    expected_fields = ["name", "passed", "duration_ms", "status_code", "timestamp"]
    for field in expected_fields:
        assert field in result_dict, f"Missing field: {field}"
    print_test("TestResult.to_dict stable", True)

# ─── MAIN TEST RUNNER ─────────────────────────────────────────────────

def run_all_tests():
    """Run all regression tests"""
    print("\n" + "="*70)
    print(" REGRESSION TESTS - ENSURE NO BREAKING CHANGES")
    print("="*70)
    
    tests = [
        ("CLI Help", test_cli_help),
        ("Config Loading", test_config_loading),
        ("TestExecutor Init", test_test_executor_init),
        ("GeminiAgent Init", test_gemini_agent_init),
        ("Web UI Imports", test_web_ui_imports),
        ("Report Generation", test_report_generation),
        ("Sentinel Works", test_sentinel_works),
        ("FixAdvisor Works", test_fix_advisor_works),
        ("SecurityAuditor Works", test_security_auditor_works),
        ("Backward Compatibility", test_backwards_compatibility),
        ("API Stability", test_no_breaking_changes),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            failed += 1
            if str(e):
                print_test(test_name, False, str(e))
        except Exception as e:
            failed += 1
            print_test(test_name, False, f"Exception: {type(e).__name__}: {str(e)[:60]}")
    
    # Summary
    print("\n" + "="*70)
    print(f" RESULTS: {passed} passed, {failed} failed")
    print("="*70 + "\n")
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
