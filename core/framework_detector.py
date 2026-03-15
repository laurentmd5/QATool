"""
Framework Detection Module — Fingerprinting API Server

Detects FastAPI, Flask, Django, Starlette, or generic API frameworks
by inspecting HTTP headers, endpoints, and response patterns.

Usage:
    detector = FrameworkDetector()
    framework, confidence = detector.detect(base_url, app_desc="FastAPI")
    
    # Result: ("fastapi", 0.95)
"""

import requests
import logging
from typing import Tuple
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class FrameworkDetector:
    """Detects API framework via multiple fingerprinting techniques."""
    
    # Signature database for framework detection
    SIGNATURES = {
        "fastapi": {
            "headers": ["server:uvicorn", "x-powered-by:fastapi"],
            "endpoints": ["/openapi.json", "/docs", "/redoc"],
            "response_patterns": ["title", "version", "paths", "components"],
            "confidence": 0.9
        },
        "flask": {
            "headers": ["server:werkzeug", "server:flask"],
            "endpoints": ["/swagger.json", "/.well-known/swagger.json"],
            "response_patterns": ["swagger", "paths", "definitions"],
            "confidence": 0.85
        },
        "django": {
            "headers": ["server:django", "x-powered-by:django"],
            "endpoints": ["/api/schema/", "/api/docs/"],
            "response_patterns": ["openapi", "paths", "components"],
            "confidence": 0.8
        },
        "starlette": {
            "headers": ["server:uvicorn", "asgi"],
            "endpoints": ["/openapi.json"],
            "response_patterns": ["openapi", "paths"],
            "confidence": 0.75
        }
    }
    
    def detect(self, base_url: str, app_desc: str = "", verbose: bool = False) -> Tuple[str, float]:
        """
        Detect the framework of an API.
        
        Detection order (priority):
        1. app_description parameter (highest priority, 95% confidence)
        2. HTTP Server headers (85% confidence)
        3. OpenAPI/Swagger endpoints (75% confidence)
        4. Fallback to generic (0% confidence)
        
        Args:
            base_url (str): Base URL of the API (e.g., "http://localhost:8000")
            app_desc (str, optional): Application description (e.g., "FastAPI service")
            verbose (bool, optional): Log detection details
            
        Returns:
            Tuple[str, float]: (framework, confidence)
                - framework: "fastapi", "flask", "django", "starlette", or "generic"
                - confidence: 0.0 to 1.0 (1.0 = 100% certain)
                
        Examples:
            >>> detector = FrameworkDetector()
            >>> framework, conf = detector.detect("http://localhost:8000", "FastAPI")
            >>> print(f"{framework} ({conf:.0%})")
            fastapi (95%)
            
            >>> framework, conf = detector.detect("http://localhost:5000")
            >>> print(f"{framework} ({conf:.0%})")
            flask (80%)
        """
        
        # STEP 1: Check app_desc (highest priority)
        if app_desc:
            desc_lower = app_desc.lower()
            for fw_name in ["fastapi", "flask", "django", "starlette"]:
                if fw_name in desc_lower:
                    if verbose:
                        logger.info(f"✅ Detected {fw_name} from app_description (confidence: 95%)")
                    return (fw_name, 0.95)
        
        # STEP 2: Check HTTP headers
        server_header = None
        x_powered_by = None
        
        try:
            resp = requests.head(base_url, timeout=3, allow_redirects=True)
            server_header = resp.headers.get("server", "").lower()
            x_powered_by = resp.headers.get("x-powered-by", "").lower()
            
            if verbose:
                logger.debug(f"📡 Server: {server_header}, X-Powered-By: {x_powered_by}")
            
            # Quick checks for distinctive headers
            if "uvicorn" in server_header:
                if "django" in x_powered_by:
                    return ("django", 0.8)
                else:
                    # uvicorn usually FastAPI or Starlette
                    return ("fastapi", 0.85)
            elif "werkzeug" in server_header:
                return ("flask", 0.8)
            elif "django" in x_powered_by:
                return ("django", 0.8)
            
        except Exception as e:
            if verbose:
                logger.warning(f"⚠️ Failed to check headers: {e}")
        
        # STEP 3: Check OpenAPI/Swagger endpoints
        framework_scores = {}
        
        for framework, sig in self.SIGNATURES.items():
            score = 0.0
            
            for endpoint in sig["endpoints"]:
                spec_url = urljoin(base_url, endpoint)
                try:
                    resp = requests.get(spec_url, timeout=2)
                    
                    if resp.status_code == 200:
                        content_type = resp.headers.get("content-type", "").lower()
                        
                        # Check if JSON response
                        if "application/json" in content_type:
                            try:
                                data = resp.json()
                                
                                # Verify expected keys for this framework
                                if any(key in data for key in sig["response_patterns"]):
                                    score += 0.4
                                    if verbose:
                                        logger.info(f"✅ Found {framework} spec at {endpoint}")
                            except Exception:
                                pass
                
                except Exception:
                    # Endpoint not found, continue
                    pass
            
            if score > 0:
                framework_scores[framework] = score
        
        # Choose framework with highest score
        if framework_scores:
            best_fw = max(framework_scores, key=framework_scores.get)
            confidence = min(0.85, framework_scores[best_fw])
            if verbose:
                logger.info(f"✅ Detected {best_fw} from OpenAPI endpoints (confidence: {confidence:.0%})")
            return (best_fw, confidence)
        
        # FALLBACK: No signature matched, assume generic
        if verbose:
            logger.info(f"⚠️ No framework signature detected, falling back to 'generic'")
        return ("generic", 0.0)
    
    def get_detection_details(self, base_url: str, app_desc: str = "") -> dict:
        """
        Get detailed detection results including all signature checks.
        
        Useful for debugging and understanding why a framework was detected.
        
        Args:
            base_url (str): Base URL of the API
            app_desc (str, optional): Application description
            
        Returns:
            dict: {
                "framework": "fastapi",
                "confidence": 0.95,
                "method": "app_description",
                "details": {
                    "headers": {...},
                    "endpoints": [...],
                    "signatures_matched": [...]
                }
            }
        """
        framework, confidence = self.detect(base_url, app_desc, verbose=True)
        
        # Collect details
        details = {
            "framework": framework,
            "confidence": confidence,
            "method": self._get_detection_method(confidence),
        }
        
        return details
    
    @staticmethod
    def _get_detection_method(confidence: float) -> str:
        """Infer detection method from confidence level."""
        if confidence >= 0.95:
            return "app_description"
        elif confidence >= 0.80:
            return "http_headers"
        elif confidence >= 0.40:
            return "openapi_endpoints"
        else:
            return "fallback"


def detect_framework(base_url: str, app_desc: str = "", verbose: bool = False) -> Tuple[str, float]:
    """
    Convenience function for framework detection.
    
    Usage:
        framework, confidence = detect_framework("http://localhost:8000", "FastAPI API")
    """
    detector = FrameworkDetector()
    return detector.detect(base_url, app_desc, verbose=verbose)


# Framework compatibility checks
FRAMEWORK_APPLICABLE_CHECKS = {
    "fastapi": [
        "A01_broken_access",
        "A03_injection",
        "A06_vulnerable_components",
        "A07_auth_failure",
        "A04_insecure_data",
    ],
    "flask": [
        "A01_broken_access",
        "A03_injection",
        "A06_vulnerable_components",
        "A07_auth_failure",  # Flask has session management
        "A04_insecure_data",
    ],
    "django": [
        "A01_broken_access",
        "A03_injection",
        "A06_vulnerable_components",
        "A07_auth_failure",  # Django has auth system
        "A04_insecure_data",
    ],
    "starlette": [
        "A01_broken_access",
        "A03_injection",
        "A06_vulnerable_components",
        "A07_auth_failure",
        "A04_insecure_data",
    ],
    "generic": [
        "A01_broken_access",
        "A03_injection",
        "A06_vulnerable_components",
        "A07_auth_failure",
        "A04_insecure_data",
    ]
}


# Framework-specific vulnerability types
FRAMEWORK_SPECIFIC_VULNS = {
    "flask": [
        "FLASK_SESSION_FIXATION",
        "FLASK_DEBUG_MODE",
        "FLASK_WEAK_SECRET_KEY",
    ],
    "django": [
        "DJANGO_CSRF_MISSING",
        "DJANGO_DEBUG_MODE",
        "DJANGO_SECRET_KEY_EXPOSED",
    ],
    "fastapi": [
        "FASTAPI_DEPENDENCY_INJECTION_ABUSE",
        "FASTAPI_CORS_MISCONFIGURATION",
    ],
    "generic": []
}


def is_applicable_to_framework(vuln_type: str, framework: str) -> bool:
    """
    Check if a vulnerability type is applicable to a framework.
    
    Args:
        vuln_type (str): Vulnerability type (e.g., "FLASK_SESSION_FIXATION")
        framework (str): Framework name (e.g., "fastapi", "flask")
        
    Returns:
        bool: True if applicable, False if not applicable to this framework
        
    Examples:
        >>> is_applicable_to_framework("FLASK_SESSION_FIXATION", "fastapi")
        False
        
        >>> is_applicable_to_framework("FLASK_SESSION_FIXATION", "flask")
        True
    """
    # Framework-specific vulns must match
    for fw_name, vuln_list in FRAMEWORK_SPECIFIC_VULNS.items():
        if vuln_type in vuln_list and fw_name != framework:
            return False
    
    # Generic vulns apply to all
    return True


if __name__ == "__main__":
    # Quick test
    import sys
    
    logging.basicConfig(level=logging.INFO)
    
    if len(sys.argv) > 1:
        url = sys.argv[1]
        app_desc = sys.argv[2] if len(sys.argv) > 2 else ""
        
        framework, confidence = detect_framework(url, app_desc, verbose=True)
        print(f"\n🎯 Framework: {framework}")
        print(f"📊 Confidence: {confidence:.0%}")
    else:
        print("Usage: python framework_detector.py <url> [app_description]")
        print("Example: python framework_detector.py http://localhost:8000 'FastAPI service'")
