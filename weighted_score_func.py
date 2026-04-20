"""
Weighted test scoring function for TASK 4
This will be added to the end of core/test_executor.py
"""

from typing import List, Dict, Any

def calculate_weighted_test_score(results: List[Any]) -> Dict[str, Any]:
    """
    Calcule le score pondéré selon NIST.
    
    Poids:
    - CRITICAL: 50% du score
    - HIGH: 30%
    - MEDIUM: 15%
    - LOW: 5%
    
    Args:
        results: List of TestResult objects (or dicts with to_dict() method)
        
    Returns:
        dict: {
            "score": int (0-100),
            "pass_rate": float,
            "by_severity": dict,
            "total_tests": int
        }
    """
    severity_weights = {
        "CRITICAL": 0.50,
        "HIGH": 0.30,
        "MEDIUM": 0.15,
        "LOW": 0.05,
        "INFO": 0.0
    }
    
    # Convert TestResult objects to dicts if needed
    results_dict = []
    for result in results:
        if hasattr(result, 'to_dict'):
            results_dict.append(result.to_dict())
        else:
            results_dict.append(result)
    
    by_severity = {}
    for result in results_dict:
        severity = result.get("severity", "LOW")
        if severity not in by_severity:
            by_severity[severity] = {"pass": 0, "fail": 0, "total": 0}
        
        by_severity[severity]["total"] += 1
        if result.get("status") == "PASS":
            by_severity[severity]["pass"] += 1
        else:
            by_severity[severity]["fail"] += 1
    
    # Calculer score pondéré
    weighted_score = 0.0
    for severity in severity_weights:
        if severity not in by_severity:
            continue
        
        stats = by_severity[severity]
        if stats["total"] == 0:
            continue
        
        pass_rate = stats["pass"] / stats["total"]
        weight = severity_weights[severity]
        weighted_score += weight * pass_rate
    
    # Score 0-100
    final_score = int(weighted_score * 100)
    
    # Calculate overall pass rate
    total_pass = sum(1 for r in results_dict if r.get("status") == "PASS")
    total_tests = len(results_dict)
    overall_pass_rate = total_pass / total_tests if total_tests > 0 else 0.0
    
    return {
        "score": final_score,
        "pass_rate": overall_pass_rate,
        "by_severity": by_severity,
        "total_tests": total_tests,
    }
