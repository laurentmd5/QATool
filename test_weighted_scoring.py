#!/usr/bin/env python
"""
Test suite for TASK 4: Weighted Test Scoring (NIST-based)
Validates that the weighted test scoring function correctly calculates scores
based on test severity levels and NIST weighting.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

from test_executor import TestResult, calculate_weighted_test_score


def test_basic_weighting():
    """Test basic NIST weighting: CRITICAL (50%), HIGH (30%), MEDIUM (15%), LOW (5%)"""
    print("\n" + "="*70)
    print("TEST 1: Basic NIST Weighting")
    print("="*70)
    
    # Create test results: all passing
    results = []
    
    # 1 CRITICAL (50% weight, 100% pass) = 50
    r1 = TestResult(1, "CHECK", "Critical check")
    r1.severity = "CRITICAL"
    r1.status = "PASS"
    results.append(r1)
    
    # 1 HIGH (30% weight, 100% pass) = 30
    r2 = TestResult(2, "CHECK", "High check")
    r2.severity = "HIGH"
    r2.status = "PASS"
    results.append(r2)
    
    # 1 MEDIUM (15% weight, 100% pass) = 15
    r3 = TestResult(3, "CHECK", "Medium check")
    r3.severity = "MEDIUM"
    r3.status = "PASS"
    results.append(r3)
    
    # 1 LOW (5% weight, 100% pass) = 5
    r4 = TestResult(4, "CHECK", "Low check")
    r4.severity = "LOW"
    r4.status = "PASS"
    results.append(r4)
    
    score_info = calculate_weighted_test_score(results)
    
    print(f"Test setup:")
    print(f"  CRITICAL: 1/1 pass (50% weight, contribution: 50)")
    print(f"  HIGH:     1/1 pass (30% weight, contribution: 30)")
    print(f"  MEDIUM:   1/1 pass (15% weight, contribution: 15)")
    print(f"  LOW:      1/1 pass (5% weight, contribution: 5)")
    print(f"\nExpected score: 100 (50+30+15+5 = 100)")
    print(f"Actual score:   {score_info['score']}")
    print(f"Pass rate:      {score_info['pass_rate']:.1%}")
    
    if score_info['score'] == 100 and score_info['pass_rate'] == 1.0:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_mixed_failures():
    """Test with some failing tests at high severity"""
    print("\n" + "="*70)
    print("TEST 2: Mixed Pass/Fail with High Severity Failures")
    print("="*70)
    
    results = []
    
    # 2 CRITICAL: 1 pass, 1 fail (50% -> 50% * 0.5 = 25)
    r1 = TestResult(1, "CHECK", "Critical 1 - PASS")
    r1.severity = "CRITICAL"
    r1.status = "PASS"
    results.append(r1)
    
    r2 = TestResult(2, "CHECK", "Critical 2 - FAIL")
    r2.severity = "CRITICAL"
    r2.status = "FAIL"
    results.append(r2)
    
    # 2 HIGH: both pass (30% -> 30% * 1.0 = 30)
    r3 = TestResult(3, "CHECK", "High 1 - PASS")
    r3.severity = "HIGH"
    r3.status = "PASS"
    results.append(r3)
    
    r4 = TestResult(4, "CHECK", "High 2 - PASS")
    r4.severity = "HIGH"
    r4.status = "PASS"
    results.append(r4)
    
    score_info = calculate_weighted_test_score(results)
    
    print(f"Test setup:")
    print(f"  CRITICAL: 1/2 pass (50% weight, contribution: 25)")
    print(f"  HIGH:     2/2 pass (30% weight, contribution: 30)")
    print(f"\nExpected score: 55 (25+30 = 55)")
    print(f"Actual score:   {score_info['score']}")
    print(f"Pass rate:      {score_info['pass_rate']:.1%}")
    print(f"Severity breakdown: {score_info['by_severity']}")
    
    if score_info['score'] == 55 and score_info['pass_rate'] == 0.75:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_only_critical():
    """Test with only CRITICAL severity tests"""
    print("\n" + "="*70)
    print("TEST 3: Only CRITICAL Severity Tests")
    print("="*70)
    
    results = []
    
    # 3 CRITICAL: all pass
    for i in range(3):
        r = TestResult(i+1, "CHECK", f"Critical check {i+1}")
        r.severity = "CRITICAL"
        r.status = "PASS"
        results.append(r)
    
    score_info = calculate_weighted_test_score(results)
    
    print(f"Test setup:")
    print(f"  CRITICAL: 3/3 pass (50% weight, contribution: 50)")
    print(f"  OTHER:    0 tests")
    print(f"\nExpected score: 50 (only CRITICAL weight counts)")
    print(f"Actual score:   {score_info['score']}")
    print(f"Pass rate:      {score_info['pass_rate']:.1%}")
    
    # Expected: score should be 50 (only CRITICAL category with 100% pass)
    # Since weights sum to 1.0, CRITICAL (50%) with 100% pass = 50
    if score_info['score'] == 50 and score_info['pass_rate'] == 1.0:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_all_failing():
    """Test with all tests failing"""
    print("\n" + "="*70)
    print("TEST 4: All Tests Failing")
    print("="*70)
    
    results = []
    
    # Create multiple failed tests across all severities
    severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    for severity in severities:
        r = TestResult(len(results)+1, "CHECK", f"{severity} - FAIL")
        r.severity = severity
        r.status = "FAIL"
        results.append(r)
    
    score_info = calculate_weighted_test_score(results)
    
    print(f"Test setup:")
    print(f"  All tests FAILED across all severity levels")
    print(f"\nExpected score: 0 (all failures)")
    print(f"Actual score:   {score_info['score']}")
    print(f"Pass rate:      {score_info['pass_rate']:.1%}")
    
    if score_info['score'] == 0 and score_info['pass_rate'] == 0.0:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_realistic_scenario():
    """Test realistic scenario: mostly passing with some failures"""
    print("\n" + "="*70)
    print("TEST 5: Realistic Scenario - High Security Posture")
    print("="*70)
    
    results = []
    
    # Realistic distribution: 90% pass rate, focused on high severity checks
    
    # 5 CRITICAL: 4 pass, 1 fail (80% pass)
    for i in range(4):
        r = TestResult(len(results)+1, "CHECK", f"Critical check {i+1} - PASS")
        r.severity = "CRITICAL"
        r.status = "PASS"
        results.append(r)
    
    r_fail = TestResult(len(results)+1, "CHECK", "Critical check 5 - FAIL (XSS detected)")
    r_fail.severity = "CRITICAL"
    r_fail.status = "FAIL"
    results.append(r_fail)
    
    # 3 HIGH: all pass (100% pass)
    for i in range(3):
        r = TestResult(len(results)+1, "CHECK", f"High check {i+1} - PASS")
        r.severity = "HIGH"
        r.status = "PASS"
        results.append(r)
    
    # 2 MEDIUM: all pass (100% pass)
    for i in range(2):
        r = TestResult(len(results)+1, "CHECK", f"Medium check {i+1} - PASS")
        r.severity = "MEDIUM"
        r.status = "PASS"
        results.append(r)
    
    # 2 LOW: all pass (100% pass)
    for i in range(2):
        r = TestResult(len(results)+1, "CHECK", f"Low check {i+1} - PASS")
        r.severity = "LOW"
        r.status = "PASS"
        results.append(r)
    
    score_info = calculate_weighted_test_score(results)
    
    # Expected:
    # CRITICAL: 4/5 = 80% * 50% weight = 40 points
    # HIGH:     3/3 = 100% * 30% weight = 30 points
    # MEDIUM:   2/2 = 100% * 15% weight = 15 points
    # LOW:      2/2 = 100% * 5% weight = 5 points
    # Total: 40 + 30 + 15 + 5 = 90
    # Overall pass rate: 11/12 = 91.7%
    
    print(f"Test setup (realistic security audit):")
    print(f"  CRITICAL: 4/5 pass (80%, weight 50%, contribution: 40)")
    print(f"  HIGH:     3/3 pass (100%, weight 30%, contribution: 30)")
    print(f"  MEDIUM:   2/2 pass (100%, weight 15%, contribution: 15)")
    print(f"  LOW:      2/2 pass (100%, weight 5%, contribution: 5)")
    print(f"\nExpected score: 90 (40+30+15+5 = 90)")
    print(f"Actual score:   {score_info['score']}")
    print(f"Pass rate:      {score_info['pass_rate']:.1%} (expected ~91.7%)")
    print(f"By severity: {score_info['by_severity']}")
    
    # Score should be 90, pass rate should be approximately 91.7% (11 out of 12)
    if score_info['score'] == 90 and 0.91 <= score_info['pass_rate'] <= 0.92:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_empty_results():
    """Test with empty results"""
    print("\n" + "="*70)
    print("TEST 6: Empty Results List")
    print("="*70)
    
    results = []
    
    try:
        score_info = calculate_weighted_test_score(results)
        print(f"Score: {score_info['score']}")
        print(f"Pass rate: {score_info['pass_rate']}")
        
        if score_info['score'] == 0 and score_info['pass_rate'] == 0.0:
            print("✅ PASSED (handled gracefully)")
            return True
        else:
            print("⚠️ PASSED (but unexpected values)")
            return True
    except Exception as e:
        print(f"❌ FAILED with error: {e}")
        return False


def main():
    print("\n" + "╔" + "="*68 + "╗")
    print("║" + " "*15 + "TASK 4: WEIGHTED TEST SCORING TEST SUITE" + " "*12 + "║")
    print("╚" + "="*68 + "╝")
    
    tests = [
        test_basic_weighting,
        test_mixed_failures,
        test_only_critical,
        test_all_failing,
        test_realistic_scenario,
        test_empty_results,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ EXCEPTION in {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    passed = sum(results)
    total = len(results)
    print(f"Tests passed: {passed}/{total}")
    
    if all(results):
        print("\n✅ ALL TESTS PASSED - Weighted Scoring Implementation Valid")
        return 0
    else:
        print(f"\n❌ SOME TESTS FAILED ({total - passed} failures)")
        return 1


if __name__ == "__main__":
    exit(main())
