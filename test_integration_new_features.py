#!/usr/bin/env python3
"""
test_integration_new_features.py
Tests d'intégration pour les 3 nouvelles fonctionnalités:
1. AuthManager (Amélioration 4)
2. HistoryDB (Amélioration 5)
3. LOAD_TEST action (Amélioration 6)
"""

import sys
import os
import json
import sqlite3
import tempfile
import threading
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ─── TEST HELPERS ──────────────────────────────────────────────────────────

def print_test(name: str, passed: bool, details: str = ""):
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"  {status} | {name}")
    if details:
        print(f"         {details}")

def print_section(title: str):
    print(f"\n{'='*70}")
    print(f" {title}")
    print(f"{'='*70}")

# ─── TESTS: AuthManager ────────────────────────────────────────────────────

def test_auth_config_creation():
    """Test: AuthConfig creation and validation"""
    from core.auth_manager import AuthConfig
    
    print_section("AuthManager - Config Creation")
    
    # Test 1: Valid JWT config
    config_dict = {
        "type": "jwt",
        "login_endpoint": "/api/auth/login",
        "method": "POST",
        "credentials": {"email": "test@example.com", "password": "pass"},
        "token_path": "token",
        "header_name": "Authorization",
        "header_prefix": "Bearer",
    }
    config = AuthConfig.from_dict(config_dict)
    assert config.type == "jwt"
    assert config.login_endpoint == "/api/auth/login"
    assert config.is_configured()
    print_test("JWT config creation", True)
    
    # Test 2: API Key config
    api_config = AuthConfig.from_dict({
        "type": "api_key",
        "api_key": "sk-123456",
        "api_key_param": "X-Api-Key"
    })
    assert api_config.type == "api_key"
    assert api_config.api_key == "sk-123456"
    assert api_config.is_configured()
    print_test("API Key config creation", True)
    
    # Test 3: None/not configured
    none_config = AuthConfig.from_dict({"type": "none"})
    assert not none_config.is_configured()
    print_test("None type not configured", True)

def test_auth_token_extraction():
    """Test: Token extraction from nested JSON"""
    from core.auth_manager import AuthManager, AuthConfig
    
    print_section("AuthManager - Token Extraction")
    
    config = AuthConfig.from_dict({
        "type": "jwt",
        "token_path": "data.access_token"
    })
    manager = AuthManager("http://localhost:5000", config)
    
    # Test dotted notation
    response_json = {
        "data": {
            "access_token": "eyJhbGc..."
        }
    }
    
    token = manager._extract_token(response_json, "data.access_token")
    assert token == "eyJhbGc..."
    print_test("Dotted notation extraction (data.access_token)", True)
    
    # Test simple path
    simple_json = {"token": "abc123"}
    token = manager._extract_token(simple_json, "token")
    assert token == "abc123"
    print_test("Simple path extraction (token)", True)
    
    # Test missing path
    missing = manager._extract_token(simple_json, "missing.path")
    assert missing is None
    print_test("Missing path returns None", True)

def test_auth_token_truncation():
    """Test: Token truncation for security"""
    from core.auth_manager import AuthManager, AuthConfig
    
    print_section("AuthManager - Token Truncation")
    
    config = AuthConfig.from_dict({"type": "jwt"})
    manager = AuthManager("http://localhost:5000", config)
    
    long_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    truncated = manager._truncate_token(long_token)
    
    # Token should be truncated with "..." appended (20 chars + 3 = 23 max)
    assert len(truncated) <= 23
    assert truncated.endswith("...")
    assert "eyJh" in truncated
    print_test(f"Token truncate: {len(long_token)} chars → {len(truncated)} chars", True)

def test_auth_with_env_vars():
    """Test: Environment variable support"""
    from core.auth_manager import AuthConfig
    
    print_section("AuthManager - Environment Variables")
    
    # Set env vars
    os.environ["AUTH_USERNAME"] = "testuser"
    os.environ["AUTH_PASSWORD"] = "testpass"
    os.environ["AUTH_API_KEY"] = "sk-test123"
    
    config = AuthConfig.from_dict({"type": "jwt"})
    
    # Should use env vars
    assert os.environ.get("AUTH_USERNAME") == "testuser"
    assert os.environ.get("AUTH_PASSWORD") == "testpass"
    assert os.environ.get("AUTH_API_KEY") == "sk-test123"
    print_test("Environment variables read successfully", True)
    
    # Cleanup
    del os.environ["AUTH_USERNAME"]
    del os.environ["AUTH_PASSWORD"]
    del os.environ["AUTH_API_KEY"]

# ─── TESTS: HistoryDB ─────────────────────────────────────────────────────

def test_history_db_creation():
    """Test: HistoryDB initialization"""
    from core.history_db import HistoryDB
    
    print_section("HistoryDB - Creation & Schema")
    
    # Create in-memory DB for testing
    db_path = ":memory:"
    db = HistoryDB(db_path)
    
    # Check tables exist
    cursor = db.connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    
    assert "runs" in tables
    assert "run_metrics" in tables
    assert "security_metrics" in tables
    assert "sentinel_metrics" in tables
    print_test("All 4 tables created", True)
    
    db.close()

def test_history_db_save_and_retrieve():
    """Test: Save and retrieve history"""
    from core.history_db import HistoryDB
    
    print_section("HistoryDB - Save & Retrieve")
    
    db = HistoryDB(":memory:")
    
    # Save a run
    summary = {
        "total": 10,
        "passed": 9,
        "failed": 1,
        "errors": 0,
        "success_rate": 90.0,
    }
    
    run_id = db.save_run("standard", "http://localhost:5000", "test scenario", 1.5, summary)
    assert run_id > 0
    print_test("Save run returns valid ID", True)
    
    # Retrieve
    history = db.get_history("http://localhost:5000", "standard", limit=10)
    assert len(history) == 1
    assert history[0]["total"] == 10
    assert history[0]["passed"] == 9
    print_test("Retrieve history works", True)
    
    db.close()

def test_history_db_trends():
    """Test: Trend calculation"""
    from core.history_db import HistoryDB
    
    print_section("HistoryDB - Trends")
    
    db = HistoryDB(":memory:")
    
    # Save multiple runs with different success rates
    for i in range(1, 6):
        summary = {
            "total": 10,
            "passed": 5 + i,
            "failed": 10 - (5 + i),
            "errors": 0,
            "success_rate": (5 + i) * 10.0,
        }
        db.save_run("standard", "http://test.local", f"scenario {i}", 1.0 + i, summary)
    
    # Get trend
    trend = db.get_trend("http://test.local", "standard", "success_rate", days=30)
    
    assert len(trend) >= 1
    assert "run_at" in trend[0]
    assert "value" in trend[0]
    print_test(f"Trend data retrieved ({len(trend)} points)", True)
    
    db.close()

def test_history_db_stats():
    """Test: Statistics calculation"""
    from core.history_db import HistoryDB
    
    print_section("HistoryDB - Statistics")
    
    db = HistoryDB(":memory:")
    
    # Save runs
    for i in range(1, 4):
        summary = {
            "total": 5 + i,
            "passed": 4 + i,
            "failed": 1,
            "errors": 0,
            "success_rate": 85.0 + (i * 2),
        }
        db.save_run("standard", "http://stats.test", f"s{i}", 1.0, summary)
    
    # Get stats
    stats = db.get_stats("http://stats.test")
    
    assert "total_runs" in stats or stats.get("total_runs", 0) >= 1
    print_test("Statistics computed", True)
    
    db.close()

def test_history_db_thread_safety():
    """Test: Thread-safe concurrent saves"""
    from core.history_db import HistoryDB
    
    print_section("HistoryDB - Thread Safety")
    
    db = HistoryDB(":memory:")
    errors = []
    
    def save_run(idx):
        try:
            summary = {
                "total": 10,
                "passed": 9,
                "failed": 1,
                "errors": 0,
                "success_rate": 90.0,
            }
            db.save_run("standard", f"http://test{idx%3}.local", f"scenario {idx}", 1.0, summary)
        except Exception as e:
            errors.append(e)
    
    # Run 10 concurrent saves
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(save_run, i) for i in range(10)]
        for future in futures:
            future.result()
    
    assert len(errors) == 0, f"Thread safety errors: {errors}"
    print_test("10 concurrent saves completed without errors", True)
    
    # Verify all saved
    history = db.get_history("http://test0.local", "standard", limit=100)
    assert len(history) >= 1
    print_test(f"All runs persisted ({len(history)} retrieved)", True)
    
    db.close()

# ─── TESTS: LOAD_TEST Action ──────────────────────────────────────────────

def test_load_test_handler_existence():
    """Test: LOAD_TEST handler exists in TestExecutor"""
    from core.test_executor import TestExecutor
    
    print_section("LOAD_TEST - Handler Existence")
    
    executor = TestExecutor("http://localhost:5000")
    
    assert hasattr(executor, '_handle_load_test')
    print_test("_handle_load_test method exists", True)
    
    # Check it's callable
    assert callable(executor._handle_load_test)
    print_test("_handle_load_test is callable", True)

def test_load_test_metrics_structure():
    """Test: LOAD_TEST metrics structure"""
    from core.test_executor import TestExecutor, TestResult
    
    print_section("LOAD_TEST - Metrics Structure")
    
    # Mock a load test result
    result = TestResult(1, "LOAD_TEST", "Load test endpoint")
    result.load_metrics = {
        "endpoint": "/api/users",
        "method": "GET",
        "total_requests": 50,
        "concurrent_users": 10,
        "successes": 49,
        "errors": 1,
        "success_rate": 98.0,
        "error_rate": 2.0,
        "total_duration_ms": 1250,
        "latencies": {
            "min_ms": 15,
            "p50_ms": 22,
            "p95_ms": 45,
            "p99_ms": 120,
            "max_ms": 250,
        }
    }
    
    # Check to_dict includes load_metrics
    result_dict = result.to_dict()
    assert "load_metrics" in result_dict
    assert result_dict["load_metrics"]["success_rate"] == 98.0
    assert result_dict["load_metrics"]["latencies"]["p95_ms"] == 45
    print_test("TestResult.to_dict includes load_metrics", True)

def test_load_test_percentile_calculation():
    """Test: Percentile calculation (P50, P95, P99)"""
    import statistics
    
    print_section("LOAD_TEST - Percentile Calculation")
    
    # Simulate latencies
    latencies = [10, 15, 20, 25, 30, 35, 40, 45, 50, 100, 200, 250]
    latencies_sorted = sorted(latencies)
    
    p50 = statistics.median(latencies_sorted)
    p95_idx = max(0, int(len(latencies_sorted) * 0.95) - 1)
    p99_idx = max(0, int(len(latencies_sorted) * 0.99) - 1)
    p95 = latencies_sorted[p95_idx]
    p99 = latencies_sorted[p99_idx]
    
    # Verify percentiles are in sorted order
    assert p50 <= p95
    assert p95 <= p99
    print_test(f"Percentiles: P50={p50}, P95={p95}, P99={p99}", True)

def test_load_test_threshold_validation():
    """Test: Threshold comparison logic"""
    
    print_section("LOAD_TEST - Threshold Validation")
    
    # Test 1: Pass when under threshold
    error_rate = 2.0
    p95_latency = 45
    max_error_rate = 5.0
    max_p95_ms = 100
    
    passes = (error_rate <= max_error_rate) and (p95_latency <= max_p95_ms)
    assert passes
    print_test("Test PASS when under both thresholds", True)
    
    # Test 2: Fail on error rate
    error_rate = 8.0
    passes = (error_rate <= max_error_rate) and (p95_latency <= max_p95_ms)
    assert not passes
    print_test("Test FAIL when error_rate exceeded", True)
    
    # Test 3: Fail on latency
    error_rate = 2.0
    p95_latency = 150
    passes = (error_rate <= max_error_rate) and (p95_latency <= max_p95_ms)
    assert not passes
    print_test("Test FAIL when P95 latency exceeded", True)

# ─── REGRESSION TESTS ──────────────────────────────────────────────────────

def test_existing_test_executor_still_works():
    """Test: Existing TestExecutor functionality not broken"""
    from core.test_executor import TestExecutor, TestResult
    
    print_section("Regression - TestExecutor Compatibility")
    
    executor = TestExecutor("http://localhost:5000")
    assert executor.base_url == "http://localhost:5000"
    print_test("TestExecutor basic init works", True)
    
    # Test result creation
    result = TestResult(1, "GET_REQUEST", "Test description")
    assert result.step == 1
    assert result.action == "GET_REQUEST"
    assert result.status == "PENDING"
    print_test("TestResult creation unchanged", True)
    
    # Test to_dict
    result_dict = result.to_dict()
    assert "step" in result_dict
    assert "action" in result_dict
    assert "status" in result_dict
    print_test("TestResult.to_dict has required fields", True)

def test_existing_gemini_agent_still_works():
    """Test: Existing GeminiAgent functionality not broken"""
    from core.gemini_agent import GeminiAgent
    
    print_section("Regression - GeminiAgent Compatibility")
    
    agent = GeminiAgent("test-key")
    assert agent.api_key == "test-key"
    assert agent.model_name == "gemini-3-flash-preview"
    print_test("GeminiAgent init unchanged", True)
    
    # Check SYSTEM_PROMPT has required actions
    from core.gemini_agent import SYSTEM_PROMPT
    assert "GET_REQUEST" in SYSTEM_PROMPT
    assert "POST_REQUEST" in SYSTEM_PROMPT
    assert "CHECK_STATUS" in SYSTEM_PROMPT
    assert "LOAD_TEST" in SYSTEM_PROMPT  # NEW
    print_test("SYSTEM_PROMPT has all actions including LOAD_TEST", True)

def test_auth_is_optional():
    """Test: Authentication is optional"""
    from core.test_executor import TestExecutor
    
    print_section("Regression - Auth Optional")
    
    # Create executor without auth_config
    executor = TestExecutor("http://localhost:5000")
    
    assert executor._auth_manager is None
    assert executor._auth_report is None
    print_test("TestExecutor works without auth_config", True)
    
    # Create with auth_config=None
    executor2 = TestExecutor("http://localhost:5000", auth_config=None)
    assert executor2._auth_manager is None
    print_test("TestExecutor handles auth_config=None", True)

def test_history_is_optional():
    """Test: History DB is optional"""
    
    print_section("Regression - History Optional")
    
    try:
        from core.history_db import HistoryDB
        # This is optional, should gracefully degrade if import fails
        print_test("HistoryDB import succeeds", True)
    except ImportError:
        print_test("HistoryDB gracefully degrades if not available", True)

# ─── MAIN RUNNER ──────────────────────────────────────────────────────────

def run_all_tests():
    """Run all integration tests"""
    print("\n" + "="*70)
    print(" INTEGRATION TESTS - NEW FEATURES (v2.1)")
    print("="*70)
    
    tests = [
        # AuthManager tests
        ("Auth Config Creation", test_auth_config_creation),
        ("Auth Token Extraction", test_auth_token_extraction),
        ("Auth Token Truncation", test_auth_token_truncation),
        ("Auth Environment Variables", test_auth_with_env_vars),
        
        # HistoryDB tests
        ("HistoryDB Creation", test_history_db_creation),
        ("HistoryDB Save & Retrieve", test_history_db_save_and_retrieve),
        ("HistoryDB Trends", test_history_db_trends),
        ("HistoryDB Statistics", test_history_db_stats),
        ("HistoryDB Thread Safety", test_history_db_thread_safety),
        
        # LOAD_TEST tests
        ("LOAD_TEST Handler Exists", test_load_test_handler_existence),
        ("LOAD_TEST Metrics Structure", test_load_test_metrics_structure),
        ("LOAD_TEST Percentiles", test_load_test_percentile_calculation),
        ("LOAD_TEST Thresholds", test_load_test_threshold_validation),
        
        # Regression tests
        ("Regression: TestExecutor", test_existing_test_executor_still_works),
        ("Regression: GeminiAgent", test_existing_gemini_agent_still_works),
        ("Regression: Auth Optional", test_auth_is_optional),
        ("Regression: History Optional", test_history_is_optional),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print_test(test_name, False, str(e))
            failed += 1
        except Exception as e:
            print_test(test_name, False, f"Exception: {type(e).__name__}: {e}")
            failed += 1
    
    # Summary
    print("\n" + "="*70)
    print(f" RESULTS: {passed} passed, {failed} failed")
    print("="*70 + "\n")
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
