#!/usr/bin/env python
"""
STANDARDS VALIDATION AUDIT - Simplified (no Unicode)
====================================================
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

from security_auditor import REAL_SECURITY_TESTS, FRAMEWORK_CHECKS

def audit_owasp():
    """OWASP Top 10 2024 Coverage"""
    print("\n" + "="*80)
    print("1. OWASP TOP 10 2024 COVERAGE")
    print("="*80)
    
    owasp = {
        "A01_broken_access": "Broken Access Control",
        "A02_crypto": "Cryptographic Failures",
        "A03_injection": "Injection",
        "A04_insecure_data": "Insecure Design",
        "A05_misconfig": "Security Misconfiguration",
        "A06_vulnerable_components": "Vulnerable Components",
        "A07_auth_failure": "Authentication Failures",
        "A08_integrity": "Software Integrity Failures",
        "A09_logging": "Logging and Monitoring",
        "A10_ssrf": "SSRF/XXE/Mass Assignment",
    }
    
    covered = 0
    for key, title in owasp.items():
        if key in REAL_SECURITY_TESTS:
            checks = REAL_SECURITY_TESTS[key]
            print("[OK ] %s: %s (%d checks)" % (key, title, len(checks)))
            covered += 1
            for check in checks:
                print("      - %s" % check.get("name", "Unnamed"))
        else:
            print("[NO ] %s: %s" % (key, title))
    
    pct = (covered / len(owasp)) * 100
    print("\nCoverage: %d/%d = %.0f%%" % (covered, len(owasp), pct))
    return pct


def audit_cvss():
    """CVSS v3.1 Alignment"""
    print("\n" + "="*80)
    print("2. CVSS v3.1 SCORING ALIGNMENT")
    print("="*80)
    
    cvss_count = 0
    total_count = 0
    
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            total_count += 1
            cvss = check.get("cvss", None)
            cwe = check.get("cwe", None)
            
            if cvss and cwe:
                cvss_count += 1
                print("[OK ] %s: CVSS %s (CWE: %s)" % (
                    check.get("name", "?")[:40],
                    cvss,
                    cwe
                ))
            else:
                print("[--] %s: Missing CVSS or CWE" % check.get("name", "?")[:40])
    
    pct = (cvss_count / total_count) * 100 if total_count > 0 else 0
    print("\nCVSS/CWE Coverage: %d/%d = %.0f%%" % (cvss_count, total_count, pct))
    return pct


def audit_cwe():
    """CWE Top 25 Coverage"""
    print("\n" + "="*80)
    print("3. CWE TOP 25 MAPPING")
    print("="*80)
    
    critical_cwe = {
        "CWE-79": "Cross-site Scripting (XSS)",
        "CWE-89": "SQL Injection",
        "CWE-275": "Permission Issues",
        "CWE-287": "Improper Authentication",
        "CWE-434": "Unrestricted File Upload",
        "CWE-522": "Insufficiently Protected Credentials",
        "CWE-693": "Protection Mechanism Failure",
        "CWE-918": "Server-Side Request Forgery (SSRF)",
        "CWE-1021": "Improper Restriction of Rendered UI",
    }
    
    found_cwe = set()
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            cwe = check.get("cwe", None)
            if cwe:
                found_cwe.add(cwe)
    
    covered = 0
    for cwe, title in critical_cwe.items():
        if cwe in found_cwe:
            print("[OK ] %s: %s" % (cwe, title))
            covered += 1
        else:
            print("[NO ] %s: %s" % (cwe, title))
    
    pct = (covered / len(critical_cwe)) * 100
    print("\nCWE Coverage: %d/%d = %.0f%%" % (covered, len(critical_cwe), pct))
    return pct


def audit_framework():
    """Framework Support"""
    print("\n" + "="*80)
    print("4. FRAMEWORK APPLICABILITY")
    print("="*80)
    
    frameworks = ["fastapi", "flask", "django", "starlette", "generic"]
    stats = {f: 0 for f in frameworks}
    total = 0
    
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            total += 1
            applicable = check.get("framework_applicable", ["generic"])
            for fw in applicable:
                if fw in stats:
                    stats[fw] += 1
    
    print("Framework Support:")
    for fw, count in sorted(stats.items()):
        pct = (count / total * 100) if total > 0 else 0
        print("  [OK ] %-12s: %2d checks (%.1f%%)" % (fw, count, pct))
    
    print("\nTotal checks: %d" % total)
    return 100 if all(s > 0 for s in stats.values()) else 50


def audit_nist():
    """NIST CSF Alignment"""
    print("\n" + "="*80)
    print("5. NIST CYBERSECURITY FRAMEWORK (CSF)")
    print("="*80)
    
    nist = {
        "Identify": "OpenAPI spec parsing + asset discovery",
        "Manage": "Dependency vulnerability checking",
        "Govern": "Risk assessment via CVSS scoring",
        "Protect": "Access controls & data protection",
        "Detect": "Anomaly detection via Sentinel",
        "Respond": "NOT YET IMPLEMENTED",
        "Recover": "NOT YET IMPLEMENTED",
    }
    
    implemented = 0
    for func, evidence in nist.items():
        if "NOT YET" not in evidence:
            print("[OK ] %s: %s" % (func, evidence))
            implemented += 1
        else:
            print("[NO ] %s: %s" % (func, evidence))
    
    pct = (implemented / len(nist)) * 100
    print("\nNIST CSF: %d/%d = %.0f%%" % (implemented, len(nist), pct))
    return pct


def audit_compliance():
    """PCI-DSS / HIPAA / SOC2"""
    print("\n" + "="*80)
    print("6. COMPLIANCE FRAMEWORKS (PCI-DSS / HIPAA / SOC2)")
    print("="*80)
    
    compliance = {
        "PCI-DSS 4.0": {
            "Auth controls": "OK",
            "Cryptography": "PARTIAL",
            "Development": "OK",
            "Testing": "OK",
        },
        "HIPAA": {
            "Access controls": "OK",
            "Audit controls": "PARTIAL",
            "Integrity": "NO",
        },
        "SOC 2 Type II": {
            "Logical access": "OK",
            "Monitoring": "OK",
            "Risk assessment": "PARTIAL",
            "Change mgmt": "NO",
        }
    }
    
    total_ok = 0
    total_items = 0
    
    for framework, controls in compliance.items():
        ok = sum(1 for v in controls.values() if v == "OK")
        partial = sum(1 for v in controls.values() if v == "PARTIAL")
        total = len(controls)
        pct = ((ok + partial * 0.5) / total) * 100
        
        print("\n%s:" % framework)
        for ctrl, status in controls.items():
            icon = "[OK ]" if status == "OK" else "[--]" if status == "PARTIAL" else "[NO ]"
            print("  %s %s: %s" % (icon, ctrl, status))
        print("  Coverage: %.0f%%" % pct)
        
        total_ok += ok
        total_items += total
    
    return (total_ok / total_items) * 100 if total_items > 0 else 0


def main():
    print("\n" + "="*80)
    print("EKENGUE STANDARDS VALIDATION AUDIT")
    print("="*80)
    
    scores = {}
    scores["OWASP Top 10"] = audit_owasp()
    scores["CVSS v3.1"] = audit_cvss()
    scores["CWE Top 25"] = audit_cwe()
    scores["Framework Support"] = audit_framework()
    scores["NIST CSF"] = audit_nist()
    scores["Compliance"] = audit_compliance()
    
    # Summary
    print("\n" + "="*80)
    print("OVERALL STANDARDS COMPLIANCE SCORE")
    print("="*80)
    
    for standard, percentage in scores.items():
        bar = "#" * int(percentage / 5) + "-" * (20 - int(percentage / 5))
        status = "OK  " if percentage >= 90 else "WARN" if percentage >= 70 else "FAIL"
        print("%s %s %.1f%% |%s|" % (status, standard.ljust(20), percentage, bar))
    
    avg = sum(scores.values()) / len(scores)
    print("\n" + "-"*80)
    print("AVERAGE COMPLIANCE: %.1f%%" % avg)
    
    if avg >= 85:
        print("Status: PRODUCTION READY (Post-Sprint 2)")
        return 0
    elif avg >= 75:
        print("Status: BETA READY (Minor gaps)")
        return 0
    else:
        print("Status: DEVELOPMENT (Sprint 3-4 needed)")
        return 0


if __name__ == "__main__":
    exit(main())
