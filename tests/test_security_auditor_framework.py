"""
Unit Tests for Framework-Aware Security Auditor

Tests that security checks are filtered correctly by framework.

Run with:
    pytest tests/test_security_auditor_framework.py -v
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from core.security_auditor import (
    SecurityAuditor,
    is_applicable_to_framework,
    FRAMEWORK_CHECKS
)


class TestFrameworkApplicability:
    """Test suite for framework-aware security checks."""
    
    def test_generic_check_applies_to_all_frameworks(self):
        """Test that OWASP Top 10 checks apply to all frameworks."""
        for fw in ["fastapi", "flask", "django", "starlette", "generic"]:
            assert is_applicable_to_framework("A01_broken_access", fw) == True
            assert is_applicable_to_framework("A03_injection", fw) == True
            assert is_applicable_to_framework("A05_misconfig", fw) == True
    
    def test_flask_specific_check_only_on_flask(self):
        """Test Flask-specific checks only apply to Flask."""
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "flask") == True
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "fastapi") == False
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "django") == False
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "generic") == False
    
    def test_django_specific_check_only_on_django(self):
        """Test Django-specific checks only apply to Django."""
        assert is_applicable_to_framework("DJANGO_CSRF_MISSING", "django") == True
        assert is_applicable_to_framework("DJANGO_CSRF_MISSING", "flask") == False
        assert is_applicable_to_framework("DJANGO_CSRF_MISSING", "fastapi") == False
    
    def test_fastapi_starlette_specific_checks(self):
        """Test FastAPI/Starlette-specific checks."""
        assert is_applicable_to_framework("FASTAPI_STARLETTE_ONLY", "fastapi") == True
        assert is_applicable_to_framework("FASTAPI_STARLETTE_ONLY", "starlette") == True
        assert is_applicable_to_framework("FASTAPI_STARLETTE_ONLY", "flask") == False
    
    def test_empty_framework_defaults_to_generic(self):
        """Test that empty framework defaults to generic."""
        assert is_applicable_to_framework("A01_broken_access", "") == True
        assert is_applicable_to_framework("A01_broken_access", None) == True
    
    def test_unknown_check_id_defaults_to_generic(self):
        """Test that unknown check IDs default to generic framework."""
        assert is_applicable_to_framework("UNKNOWN_CHECK", "generic") == True
        assert is_applicable_to_framework("UNKNOWN_CHECK", "fastapi") == False


class TestSecurityAuditorFrameworkParam:
    """Test suite for SecurityAuditor framework parameter."""
    
    def test_auditor_accepts_framework_param(self):
        """Test that SecurityAuditor __init__ accepts framework parameter."""
        auditor = SecurityAuditor("http://localhost:8000", framework="fastapi")
        assert auditor.framework == "fastapi"
    
    def test_auditor_defaults_to_generic_framework(self):
        """Test that SecurityAuditor defaults to 'generic' framework."""
        auditor = SecurityAuditor("http://localhost:8000")
        assert auditor.framework == "generic"
    
    def test_auditor_accepts_all_frameworks(self):
        """Test that SecurityAuditor accepts all framework names."""
        for fw in ["fastapi", "flask", "django", "starlette", "generic"]:
            auditor = SecurityAuditor("http://localhost:8000", framework=fw)
            assert auditor.framework == fw
    
    def test_auditor_handles_none_framework(self):
        """Test that SecurityAuditor treats None framework as generic."""
        auditor = SecurityAuditor("http://localhost:8000", framework=None)
        assert auditor.framework == "generic"


class TestRunAuditFiltering:
    """Test suite for run_audit() framework filtering."""
    
    def test_run_audit_accepts_audit_plan(self):
        """Test that run_audit accepts and processes audit plan."""
        auditor = SecurityAuditor("http://localhost:8000", framework="flask")
        
        # Mock audit plan
        audit_plan = {
            "owasp_checks": [
                {
                    "id": "A01",
                    "category": "Broken Access Control",
                    "checks": [
                        {
                            "check_id": "A01-001",
                            "name": "IDOR",
                            "severity": "HIGH",
                            "endpoint": "/api/users/1",
                            "expected_blocked": True
                        }
                    ]
                }
            ]
        }
        
        with patch.object(auditor, '_run_check'):
            results = auditor.run_audit(audit_plan)
            assert isinstance(results, list)


class TestRunRealSecurityTestsFiltering:
    """Test suite for run_real_security_tests() framework filtering."""
    
    def test_run_real_tests_exists(self):
        """Test that run_real_security_tests method exists."""
        auditor = SecurityAuditor("http://localhost:8000", framework="fastapi")
        # Just verify the method is callable
        assert callable(getattr(auditor, 'run_real_security_tests', None))


class TestIntegration:
    """Integration tests for framework-aware security auditing."""
    
    def test_framework_detection_to_auditor_flow(self):
        """Test that framework detection properly feeds into SecurityAuditor."""
        from core.framework_detector import FrameworkDetector
        
        detector = FrameworkDetector()
        
        # Simulate detection of FastAPI
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"server": "uvicorn"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detector.detect("http://localhost:8000")
        
        # Create auditor with detected framework
        auditor = SecurityAuditor("http://localhost:8000", framework=framework)
        
        # Verify auditor uses the framework
        assert auditor.framework == "fastapi"
        assert is_applicable_to_framework("A01_broken_access", auditor.framework)
