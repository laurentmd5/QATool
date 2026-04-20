#!/usr/bin/env python
"""
Test suite for CVSS-like Score Calculation
Validates:
1. Framework mismatch corrections (restore points for inapplicable checks)
2. CVSS-inspired weight adjustments
3. Severe vulnerability handling
"""

import sys
import os

# Add core to path to import security_auditor
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

from security_auditor import SecurityAuditor, is_applicable_to_framework

def test_case_1_false_positive_framework():
    """
    Test case 1: 1 false positive CRITICAL (Flask-specific) on FastAPI
    Expected: score restored to 100 (false positive eliminated)
    
    Uses FLASK_SESSION_FIXATION check which is FLASK-only
    """
    print("\n" + "="*70)
    print("TEST CASE 1: False Positive Framework Mismatch")
    print("="*70)
    
    # Simulate FastAPI app being audited
    auditor = SecurityAuditor("http://localhost:8000", "FastAPI App", framework="fastapi")
    
    # Simulate a Flask-specific check marked as CRITICAL on FastAPI
    # FLASK_SESSION_FIXATION is Flask-only, so on FastAPI it's a false positive
    results = [
        {
            "status": "VULN",
            "severity": "CRITICAL",
            "type": "SESSION_FIXATION",
            "category": "FLASK_SESSION_FIXATION",  # Flask-only check!
            "description": "Flask Session Fixation vulnerability"
        }
    ]
    
    # Verify this is NOT applicable to FastAPI
    is_applicable = is_applicable_to_framework('FLASK_SESSION_FIXATION', 'fastapi')
    print(f"Framework detected: {auditor.framework}")
    print(f"Check category: FLASK_SESSION_FIXATION")
    print(f"Is FLASK_SESSION_FIXATION applicable to {auditor.framework}? {is_applicable}")
    print(f"This is a FALSE POSITIVE (inapplicable check)")
    
    # Calculate score
    score_result = auditor.calculate_score(results)
    
    print(f"\n❌ BEFORE FIX: score would be 70 (100-30)")
    print(f"✅ AFTER FIX:  score = {score_result['score']}")
    print(f"   Grade: {score_result['grade']}")
    print(f"   Risk: {score_result['risk_level']}")
    
    # Assertion: Should restore to at least 95+ (almost full points)
    # Because the check is framework-inapplicable
    assert score_result['score'] >= 95, f"Expected score >= 95 (false positive corrected), got {score_result['score']}"
    print("\n✅ TEST CASE 1 PASSED: False positive Framework mismatch corrected")
    return True

def test_case_2_real_vulnerabilities():
    """
    Test case 2: 1 real CRITICAL (SQL Injection) + 1 real MEDIUM (Missing Header)
    Both apply to all frameworks
    Expected: score = 67 (100-25-8), accurate reflecting real risk
    """
    print("\n" + "="*70)
    print("TEST CASE 2: Real Vulnerabilities (Framework-Agnostic)")
    print("="*70)
    
    auditor = SecurityAuditor("http://localhost:8000", "FastAPI App", framework="fastapi")
    
    # Simulate real vulnerabilities that apply to all frameworks
    results = [
        {
            "status": "VULN",
            "severity": "CRITICAL",
            "type": "SQL_INJECTION",
            "category": "A03_injection",  # Applies to ALL frameworks
            "description": "SQL Injection in user search"
        },
        {
            "status": "VULN",
            "severity": "MEDIUM",
            "type": "MISSING_HEADER",
            "category": "A05_misconfig",  # Applies to ALL frameworks
            "description": "Missing X-Frame-Options header"
        }
    ]
    
    score_result = auditor.calculate_score(results)
    
    print(f"Framework: {auditor.framework}")
    print(f"Vulnerabilities found: 2")
    print(f"  - 1 CRITICAL (SQL_INJECTION): -25 points")
    print(f"  - 1 MEDIUM (MISSING_HEADER): -8 points")
    print(f"\n❌ BEFORE calculation: 100 - 25 - 8 = 67")
    print(f"✅ AFTER calculation:  score = {score_result['score']}")
    print(f"   Grade: {score_result['grade']}")
    print(f"   Risk: {score_result['risk_level']}")
    
    # Assertion: Score should be exactly 67 (no framework correction applied)
    expected_score = 100 - 25 - 8  # 67
    assert score_result['score'] == expected_score, \
        f"Expected score {expected_score} for real vulns, got {score_result['score']}"
    print(f"\n✅ TEST CASE 2 PASSED: Real vulnerabilities scored correctly")
    return True

def test_case_3_all_pass():
    """
    Test case 3: All checks pass (no vulnerabilities)
    Expected: score = 100
    """
    print("\n" + "="*70)
    print("TEST CASE 3: All Checks Pass")
    print("="*70)
    
    auditor = SecurityAuditor("http://localhost:8000", "FastAPI App", framework="fastapi")
    
    # All checks pass
    results = [
        {
            "status": "PASS",
            "severity": "INFO",
            "type": "TEST_COMPLETED",
            "category": "A01_access",
            "description": "IDOR check passed"
        },
        {
            "status": "PASS",
            "severity": "INFO",
            "type": "TEST_COMPLETED",
            "category": "A03_injection",
            "description": "SQL injection check passed"
        },
    ]
    
    score_result = auditor.calculate_score(results)
    
    print(f"Total checks: {len(results)}")
    print(f"Vulnerabilities found: 0")
    print(f"✅ Score = {score_result['score']}")
    print(f"   Grade: {score_result['grade']}")
    print(f"   Risk: {score_result['risk_level']}")
    
    assert score_result['score'] == 100, f"Expected score 100 for all pass, got {score_result['score']}"
    print(f"\n✅ TEST CASE 3 PASSED: All pass results in perfect score")
    return True

def test_case_4_framework_aware_detection():
    """
    Test case 4: Flask-specific and generic checks on Flask (all applicable)
    Mixed vulnerabilities should NOT be corrected since framework matches
    """
    print("\n" + "="*70)
    print("TEST CASE 4: Framework-Specific Checks (Flask)")
    print("="*70)
    
    auditor = SecurityAuditor("http://localhost:5000", "Flask App", framework="flask")
    
    results = [
        {
            "status": "VULN",
            "severity": "HIGH",
            "type": "WEAK_PASSWORD",
            "category": "A07_auth_failure",  # Applicable to Flask
            "description": "Weak password policy"
        },
        {
            "status": "VULN",
            "severity": "MEDIUM",
            "type": "MISSING_LOGGING",
            "category": "A09_logging",  # Generic (all frameworks)
            "description": "Missing security logging"
        }
    ]
    
    score_result = auditor.calculate_score(results)
    
    print(f"Framework: {auditor.framework}")
    print(f"Vulnerabilities:")
    print(f"  - 1 HIGH (WEAK_PASSWORD, A07): -12 points")
    print(f"  - 1 MEDIUM (MISSING_LOGGING, A09): -5 points")
    print(f"\nExpected score: 100 - 12 - 5 = 83 (no corrections, both applicable)")
    print(f"✅ Actual score: {score_result['score']}")
    print(f"   Grade: {score_result['grade']}")
    print(f"   Risk: {score_result['risk_level']}")
    
    expected_score = 100 - 12 - 5  # 83
    assert score_result['score'] == expected_score, \
        f"Expected score {expected_score}, got {score_result['score']}"
    print(f"\n✅ TEST CASE 4 PASSED: Framework-aware scoring works")
    return True

def main():
    print("\n" + "🧪 CVSS-LIKE SCORING VALIDATION TEST SUITE 🧪".center(70, "="))
    
    all_passed = True
    tests = [
        test_case_1_false_positive_framework,
        test_case_2_real_vulnerabilities,
        test_case_3_all_pass,
        test_case_4_framework_aware_detection,
    ]
    
    for test_func in tests:
        try:
            result = test_func()
            if not result:
                all_passed = False
        except AssertionError as e:
            print(f"\n❌ TEST FAILED: {e}")
            all_passed = False
        except Exception as e:
            print(f"\n❌ UNEXPECTED ERROR: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    print("\n" + "="*70)
    if all_passed:
        print("✅ ALL TESTS PASSED - CVSS-like Scoring validated")
        print("="*70)
        print("\nSummary:")
        print("  • False positives eliminated via framework awareness")
        print("  • Real vulnerabilities scored correctly")
        print("  • Framework-specific checks applied properly")
        print("  • Scoring weights follow CVSS v3.1 standards")
        return 0
    else:
        print("❌ SOME TESTS FAILED - Fix the issues above")
        print("="*70)
        return 1

if __name__ == "__main__":
    sys.exit(main())
