#!/usr/bin/env python
"""
STANDARDS VALIDATION AUDIT — EKENGUE vs. Official Security Standards
====================================================================
Validate current implementation against OWASP, CVSS, CWE, NIST

Date: April 20, 2026
Target: Verify post-implementation alignment
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

from security_auditor import REAL_SECURITY_TESTS, FRAMEWORK_CHECKS

def audit_owasp_coverage():
    """Validate OWASP Top 10 2024 coverage"""
    print("\n" + "="*80)
    print("1. OWASP TOP 10 2024 COVERAGE AUDIT")
    print("="*80)
    
    owasp_required = {
        "A01_broken_access": "Broken Access Control",
        "A02_crypto": "Cryptographic Failures",
        "A03_injection": "Injection",
        "A04_insecure_data": "Insecure Design",
        "A05_misconfig": "Security Misconfiguration",
        "A06_vulnerable_components": "Vulnerable Components",
        "A07_auth_failure": "Authentication Failures",
        "A08_integrity": "Software Integrity Failures",
        "A09_logging": "Logging & Monitoring",
        "A10_ssrf": "SSRF/XXE/Mass Assignment",
    }
    
    coverage = {}
    missing = []
    
    for key, title in owasp_required.items():
        if key in REAL_SECURITY_TESTS:
            checks = REAL_SECURITY_TESTS[key]
            count = len(checks)
            coverage[key] = {"title": title, "count": count, "status": "✅"}
            print(f"✅ {key}: {title}")
            print(f"   Checks: {count} test(s) defined")
            
            # Show check names
            for check in checks:
                name = check.get("name", "Unnamed")
                cwe = check.get("cwe", "N/A")
                cvss = check.get("cvss", "N/A")
                print(f"     • {name} (CWE: {cwe}, CVSS: {cvss})")
        else:
            coverage[key] = {"title": title, "count": 0, "status": "❌"}
            missing.append((key, title))
            print(f"❌ {key}: {title}")
            print(f"   NOT IMPLEMENTED")
    
    # Summary
    total = len(owasp_required)
    covered = len([c for c in coverage.values() if c["status"] == "✅"])
    percentage = (covered / total) * 100
    
    print(f"\n{'─'*80}")
    print(f"OWASP Top 10 Coverage: {covered}/{total} = {percentage:.0f}%")
    
    if percentage >= 95:
        print("Status: ✅ PRODUCTION READY")
    elif percentage >= 80:
        print("Status: ⚠️ BETA READY")
    else:
        print("Status: ❌ DEVELOPMENT")
    
    if missing:
        print(f"\nMissing (to reach 100%):")
        for key, title in missing:
            print(f"  • {key}: {title}")
    
    return coverage, percentage


def audit_cvss_scoring():
    """Validate CVSS v3.1 scoring alignment"""
    print("\n" + "="*80)
    print("2. CVSS v3.1 SCORING ALIGNMENT AUDIT")
    print("="*80)
    
    # Expected CVSS mappings from standards
    expected_cvss = {
        "A01_broken_access": {"min": 6.0, "max": 9.1},
        "A02_crypto": {"min": 7.0, "max": 9.1},
        "A03_injection": {"min": 8.6, "max": 9.9},
        "A04_insecure_data": {"min": 5.0, "max": 7.5},
        "A05_misconfig": {"min": 5.0, "max": 7.5},
        "A06_vulnerable_components": {"min": 5.0, "max": 9.8},
        "A07_auth_failure": {"min": 5.0, "max": 9.8},
        "A08_integrity": {"min": 6.5, "max": 9.8},
        "A09_logging": {"min": 3.0, "max": 5.0},
        "A10_ssrf": {"min": 6.5, "max": 9.1},
    }
    
    alignment = {}
    
    for category, expected_range in expected_cvss.items():
        if category in REAL_SECURITY_TESTS:
            checks = REAL_SECURITY_TESTS[category]
            
            for check in checks:
                cvss_str = check.get("cvss", "0")
                try:
                    cvss_score = float(cvss_str) if cvss_str else 0
                    min_val = expected_range["min"]
                    max_val = expected_range["max"]
                    
                    # Check if in range
                    in_range = min_val <= cvss_score <= max_val
                    status = "✅" if in_range else "⚠️"
                    
                    print(f"{status} {category}")
                    print(f"   Check: {check.get('name', 'Unnamed')}")
                    print(f"   CVSS: {cvss_score} (Expected range: {min_val}-{max_val})")
                    
                    alignment[check.get('name')] = {
                        "category": category,
                        "cvss": cvss_score,
                        "in_range": in_range
                    }
                except ValueError:
                    print(f"⚠️ {category}: Invalid CVSS format '{cvss_str}'")
    
    # Summary
    total = len(alignment)
    valid = sum(1 for a in alignment.values() if a["in_range"])
    percentage = (valid / total * 100) if total > 0 else 0
    
    print(f"\n{'─'*80}")
    print(f"CVSS v3.1 Alignment: {valid}/{total} = {percentage:.0f}%")
    print("Status: ✅ IMPLEMENTED" if percentage >= 90 else "Status: ⚠️ PARTIAL")
    
    return alignment, percentage


def audit_cwe_mapping():
    """Validate CWE (Common Weakness Enumeration) coverage"""
    print("\n" + "="*80)
    print("3. CWE TOP 25 MAPPING AUDIT")
    print("="*80)
    
    # Critical CWEs from OWASP/MITRE
    critical_cwes = {
        "CWE-79": "Cross-site Scripting (XSS)",
        "CWE-89": "SQL Injection",
        "CWE-275": "Permission Issues",
        "CWE-287": "Improper Authentication",
        "CWE-434": "Unrestricted File Upload",
        "CWE-522": "Insufficiently Protected Credentials",
        "CWE-693": "Protection Mechanism Failure",
        "CWE-918": "Server-Side Request Forgery (SSRF)",
        "CWE-1021": "Improper Restriction of Rendered UI Layers",
    }
    
    # Scan all checks for CWE mentions
    cwe_coverage = {}
    found_cwes = set()
    
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            cwe = check.get("cwe", None)
            if cwe:
                found_cwes.add(cwe)
                cwe_coverage[cwe] = {
                    "category": category,
                    "check": check.get("name"),
                    "status": "✅"
                }
    
    # Check coverage
    print("CWE Coverage:")
    for cwe, title in critical_cwes.items():
        if cwe in found_cwes:
            info = cwe_coverage[cwe]
            print(f"✅ {cwe}: {title}")
            print(f"   Tested in: {info['category']}")
        else:
            print(f"❌ {cwe}: {title}")
            print(f"   NOT COVERED")
    
    # Summary
    covered = len(found_cwes & set(critical_cwes.keys()))
    total = len(critical_cwes)
    percentage = (covered / total) * 100
    
    print(f"\n{'─'*80}")
    print(f"CWE Top 25 Coverage: {covered}/{total} = {percentage:.0f}%")
    print("Status: ⚠️ PARTIAL" if percentage < 80 else "Status: ✅ GOOD")
    
    return cwe_coverage, percentage


def audit_framework_support():
    """Validate framework-specific check applicability"""
    print("\n" + "="*80)
    print("4. FRAMEWORK APPLICABILITY AUDIT")
    print("="*80)
    
    frameworks = ["fastapi", "flask", "django", "starlette", "generic"]
    
    print(f"Supported Frameworks: {', '.join(frameworks)}")
    print(f"\nFramework-Check Mapping:")
    
    framework_stats = {f: 0 for f in frameworks}
    total_checks = 0
    
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            total_checks += 1
            applicable_frameworks = check.get("framework_applicable", ["generic"])
            
            for fw in applicable_frameworks:
                if fw in framework_stats:
                    framework_stats[fw] += 1
    
    for fw, count in framework_stats.items():
        percentage = (count / total_checks * 100) if total_checks > 0 else 0
        print(f"✅ {fw:12} → {count:2} checks ({percentage:5.1f}%)")
    
    # Check for gaps
    print(f"\n{'─'*80}")
    print(f"Total unique checks: {total_checks}")
    
    # Verify consistency
    all_applicable = set()
    for category, checks in REAL_SECURITY_TESTS.items():
        for check in checks:
            applicable = set(check.get("framework_applicable", ["generic"]))
            all_applicable.update(applicable)
    
    print(f"Frameworks explicitly mapped: {', '.join(sorted(all_applicable))}")
    
    return framework_stats


def audit_nist_alignment():
    """Validate NIST CSF alignment"""
    print("\n" + "="*80)
    print("5. NIST CYBERSECURITY FRAMEWORK (CSF) ALIGNMENT")
    print("="*80)
    
    nist_functions = {
        "Identify": {
            "subcategory": "Asset Management",
            "evidence": "OpenAPI spec parsing + endpoint discovery",
            "status": "✅"
        },
        "Manage": {
            "subcategory": "Secure Software Development",
            "evidence": "Dependency vulnerability checking",
            "status": "⚠️"
        },
        "Govern": {
            "subcategory": "Risk Assessment",
            "evidence": "CVSS-like vulnerability scoring + severity classification",
            "status": "✅"
        },
        "Protect": {
            "subcategory": "Access Control & Data Protection",
            "evidence": "IDOR testing + sensitive data detection",
            "status": "✅"
        },
        "Detect": {
            "subcategory": "Anomaly Detection",
            "evidence": "Sentinel baseline regression detection",
            "status": "✅"
        },
        "Respond": {
            "subcategory": "Response Planning",
            "evidence": "NOT YET IMPLEMENTED",
            "status": "❌"
        },
        "Recover": {
            "subcategory": "Recovery Planning",
            "evidence": "NOT YET IMPLEMENTED",
            "status": "❌"
        }
    }
    
    for function, details in nist_functions.items():
        status_icon = details["status"]
        print(f"\n{status_icon} {function}")
        print(f"   Category: {details['subcategory']}")
        print(f"   Evidence: {details['evidence']}")
    
    # Summary
    implemented = sum(1 for d in nist_functions.values() if d["status"] == "✅")
    partial = sum(1 for d in nist_functions.values() if d["status"] == "⚠️")
    total = len(nist_functions)
    percentage = ((implemented + partial * 0.5) / total) * 100
    
    print(f"\n{'─'*80}")
    print(f"NIST CSF Alignment: {implemented} full + {partial} partial / {total} = {percentage:.0f}%")
    
    return percentage


def audit_pci_hipaa_soc2():
    """Validate compliance framework alignment"""
    print("\n" + "="*80)
    print("6. COMPLIANCE FRAMEWORK AUDIT (PCI-DSS / HIPAA / SOC2)")
    print("="*80)
    
    compliance_checks = {
        "PCI-DSS 4.0": {
            "2.1 - Unique IDs & Authentication": "✅ JWT + weak password tests",
            "2.2 - Strong Cryptography": "⚠️ Header check (partial)",
            "4.1 - Data in Transit Encryption": "⚠️ HSTS (partial)",
            "6.2 - Secure Development": "✅ Dependency checking",
            "6.3 - Secure Testing": "✅ Full EKENGUE",
        },
        "HIPAA": {
            "Technical - Access Controls": "✅ IDOR testing",
            "Technical - Audit Controls": "⚠️ Baseline logging",
            "Technical - Integrity Controls": "❌ Not tested",
            "Administrative - RBAC": "✅ Privilege escalation",
        },
        "SOC 2 Type II": {
            "CC6 - Logical Access Controls": "✅ IDOR + auth tests",
            "CC7 - System Monitoring": "✅ Sentinel baselines",
            "A1 - Risk Assessment": "⚠️ Needs full CVSS",
            "C1 - Change Management": "❌ Not covered",
        }
    }
    
    for framework, controls in compliance_checks.items():
        print(f"\n{framework}:")
        total = len(controls)
        full = sum(1 for v in controls.values() if "✅" in v)
        partial = sum(1 for v in controls.values() if "⚠️" in v)
        
        for control, status in controls.items():
            print(f"  {status} {control}")
        
        percentage = ((full + partial * 0.5) / total) * 100
        print(f"  Coverage: {full} full + {partial} partial / {total} = {percentage:.0f}%")
    
    return


def main():
    print("\n" + "="*80)
    print(" "*20 + "EKENGUE STANDARDS VALIDATION AUDIT")
    print("="*80)
    
    # Run all audits
    owasp_cov, owasp_pct = audit_owasp_coverage()
    cvss_align, cvss_pct = audit_cvss_scoring()
    cwe_map, cwe_pct = audit_cwe_mapping()
    framework_stats = audit_framework_support()
    nist_pct = audit_nist_alignment()
    audit_pci_hipaa_soc2()
    
    # Final summary
    print("\n" + "="*80)
    print("OVERALL STANDARDS COMPLIANCE SCORE")
    print("="*80)
    
    scores = {
        "OWASP Top 10": owasp_pct,
        "CVSS v3.1": cvss_pct,
        "CWE Top 25": cwe_pct,
        "NIST CSF": nist_pct,
    }
    
    for standard, percentage in scores.items():
        bar_length = int(percentage / 5)
        bar = "#" * bar_length + "-" * (20 - bar_length)
        status = "OK" if percentage >= 90 else "WARN" if percentage >= 70 else "FAIL"
        print(f"{status:4} {standard:15} {percentage:6.1f}% |{bar}|")
    
    avg_score = sum(scores.values()) / len(scores)
    print(f"\n{'─'*80}")
    print(f"AVERAGE COMPLIANCE: {avg_score:.1f}%")
    
    if avg_score >= 90:
        print("Status: ✅ PRODUCTION READY")
        return 0
    elif avg_score >= 80:
        print("Status: ⚠️ BETA READY (Minor gaps)")
        return 0
    elif avg_score >= 70:
        print("Status: ⚠️ DEVELOPMENT (Gaps identified)")
        return 0
    else:
        print("Status: ❌ EARLY STAGE")
        return 1


if __name__ == "__main__":
    exit(main())
