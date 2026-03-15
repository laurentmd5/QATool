"""
Unit Tests for Framework Detector

Tests framework detection accuracy and robustness.

Run with:
    pytest tests/test_framework_detector.py -v
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from core.framework_detector import (
    FrameworkDetector, 
    detect_framework,
    is_applicable_to_framework
)


class TestFrameworkDetector:
    """Test suite for FrameworkDetector class."""
    
    @pytest.fixture
    def detector(self):
        """Create a FrameworkDetector instance for testing."""
        return FrameworkDetector()
    
    # ========== STEP 1: App Description Detection ==========
    
    def test_detect_fastapi_from_app_desc(self, detector):
        """Test FastAPI detection from app_description parameter."""
        framework, confidence = detector.detect(
            base_url="http://example.com",
            app_desc="FastAPI with Gemini integration"
        )
        assert framework == "fastapi"
        assert confidence >= 0.95
    
    def test_detect_flask_from_app_desc(self, detector):
        """Test Flask detection from app_description."""
        framework, confidence = detector.detect(
            base_url="http://example.com",
            app_desc="Flask REST API with JWT auth"
        )
        assert framework == "flask"
        assert confidence >= 0.95
    
    def test_detect_django_from_app_desc(self, detector):
        """Test Django detection from app_description."""
        framework, confidence = detector.detect(
            base_url="http://example.com",
            app_desc="Django REST Framework service"
        )
        assert framework == "django"
        assert confidence >= 0.95
    
    def test_detect_case_insensitive(self, detector):
        """Test that app_description is case-insensitive."""
        framework, confidence = detector.detect(
            base_url="http://example.com",
            app_desc="FASTAPI SERVICE"
        )
        assert framework == "fastapi"
        assert confidence >= 0.95
    
    # ========== STEP 2: HTTP Header Detection ==========
    
    def test_detect_fastapi_from_server_header(self, detector):
        """Test FastAPI detection from uvicorn Server header."""
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"server": "uvicorn"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detector.detect("http://example.com")
            
            assert framework == "fastapi"
            assert confidence > 0.75
    
    def test_detect_flask_from_werkzeug_header(self, detector):
        """Test Flask detection from Werkzeug header."""
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"server": "Werkzeug/2.0.3"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detector.detect("http://example.com")
            
            assert framework == "flask"
            assert confidence > 0.75
    
    def test_detect_django_from_powered_by_header(self, detector):
        """Test Django detection from X-Powered-By header."""
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"x-powered-by": "Django/4.0"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detector.detect("http://example.com")
            
            assert framework == "django"
            assert confidence > 0.75
    
    def test_header_check_handles_network_timeout(self, detector):
        """Test graceful handling of network timeouts in header check."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            mock_head.side_effect = Exception("Connection timeout")
            mock_get.side_effect = Exception("Connection timeout")
            
            # Should not raise, fallback to generic
            framework, confidence = detector.detect("http://unreachable.local")
            # Will be "generic" if no endpoints respond
            assert framework == "generic"
            assert confidence == 0.0
    
    # ========== STEP 3: OpenAPI Endpoint Detection ==========
    
    def test_detect_fastapi_from_openapi_json(self, detector):
        """Test FastAPI detection from /openapi.json endpoint."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            
            # HEAD request fails or returns no useful header
            mock_head_resp = Mock()
            mock_head_resp.headers = {}
            mock_head.return_value = mock_head_resp
            
            # GET /openapi.json succeeds with FastAPI schema
            mock_get_resp = Mock()
            mock_get_resp.status_code = 200
            mock_get_resp.headers = {"content-type": "application/json"}
            mock_get_resp.json.return_value = {
                "openapi": "3.0.0",
                "title": "FastAPI App",
                "version": "0.1.0",
                "paths": {}
            }
            mock_get.return_value = mock_get_resp
            
            framework, confidence = detector.detect("http://localhost:8000")
            
            assert framework == "fastapi"
            assert confidence > 0.4
    
    def test_detect_flask_from_swagger_json(self, detector):
        """Test Flask detection from /swagger.json endpoint."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            
            mock_head_resp = Mock()
            mock_head_resp.headers = {}
            mock_head.return_value = mock_head_resp
            
            # Use side_effect to return different responses per URL
            def get_side_effect(url, **kwargs):
                resp = Mock()
                resp.status_code = 404
                resp.headers = {"content-type": "application/json"}
                
                # Only /swagger.json succeeds (Flask)
                if "/swagger.json" in url:
                    resp.status_code = 200
                    resp.json.return_value = {
                        "swagger": "2.0",
                        "info": {"title": "Flask API"},
                        "paths": {}
                    }
                else:
                    # FastAPI endpoints return 404
                    resp.json.side_effect = Exception("Not JSON")
                
                return resp
            
            mock_get.side_effect = get_side_effect
            
            framework, confidence = detector.detect("http://localhost:5000")
            
            assert framework == "flask"
            assert confidence > 0.4
    
    # ========== FALLBACK & EDGE CASES ==========
    
    def test_fallback_to_generic_no_signatures(self, detector):
        """Test fallback to 'generic' when no framework signature matches."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            
            # Headers not recognized
            mock_head_resp = Mock()
            mock_head_resp.headers = {"server": "unknown"}
            mock_head.return_value = mock_head_resp
            
            # All endpoints return 404
            mock_get_resp = Mock()
            mock_get_resp.status_code = 404
            mock_get.return_value = mock_get_resp
            
            framework, confidence = detector.detect("http://unknown.local")
            
            assert framework == "generic"
            assert confidence == 0.0
    
    def test_both_header_and_endpoint_checks_fail(self, detector):
        """Test robustness when both header and endpoint checks fail."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            
            mock_head.side_effect = Exception("Connection failed")
            mock_get.side_effect = Exception("Connection failed")
            
            framework, confidence = detector.detect("http://unreachable.local")
            
            # Should not raise an exception, return generic
            assert framework == "generic"
            assert confidence == 0.0
    
    # ========== API ==========
    
    def test_convenience_function_detect_framework(self):
        """Test convenience function detect_framework()."""
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"server": "uvicorn"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detect_framework("http://localhost:8000")
            
            assert framework == "fastapi"
            assert confidence > 0
    
    # ========== VULNERABILITY APPLICABILITY ==========
    
    def test_framework_specific_vuln_not_applicable(self):
        """Test Flask-specific vulns don't apply to FastAPI."""
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "fastapi") == False
        assert is_applicable_to_framework("FLASK_SESSION_FIXATION", "flask") == True
    
    def test_django_specific_vuln_not_applicable(self):
        """Test Django-specific vulns don't apply to Flask."""
        assert is_applicable_to_framework("DJANGO_CSRF_MISSING", "flask") == False
        assert is_applicable_to_framework("DJANGO_CSRF_MISSING", "django") == True
    
    def test_generic_vulns_apply_to_all(self):
        """Test generic vulnerability types apply to all frameworks."""
        for fw in ["fastapi", "flask", "django", "starlette", "generic"]:
            assert is_applicable_to_framework("A01_BROKEN_ACCESS", fw) == True
            assert is_applicable_to_framework("A03_INJECTION", fw) == True
    
    # ========== VERBOSITY & LOGGING ==========
    
    def test_verbose_flag_logs_detection(self, detector, caplog):
        """Test that verbose=True produces debug logs."""
        with patch("core.framework_detector.requests.head") as mock_head:
            mock_resp = Mock()
            mock_resp.headers = {"server": "uvicorn"}
            mock_head.return_value = mock_resp
            
            framework, confidence = detector.detect(
                "http://localhost:8000",
                verbose=True
            )
            
            # Just verify function doesn't raise
            assert framework == "fastapi"
    
    # ========== PRIORITY ORDER ==========
    
    def test_app_desc_takes_priority_over_headers(self, detector):
        """Test that app_description takes priority over HTTP headers."""
        with patch("core.framework_detector.requests.head") as mock_head:
            # Server header says Flask
            mock_resp = Mock()
            mock_resp.headers = {"server": "Werkzeug"}
            mock_head.return_value = mock_resp
            
            # But app_desc says FastAPI
            framework, confidence = detector.detect(
                "http://example.com",
                app_desc="FastAPI service"
            )
            
            # FastAPI should win because of priority
            assert framework == "fastapi"
            assert confidence >= 0.95
    
    def test_headers_take_priority_over_endpoints(self, detector):
        """Test that HTTP headers take priority over endpoint checking."""
        with patch("core.framework_detector.requests.head") as mock_head, \
             patch("core.framework_detector.requests.get") as mock_get:
            
            # Header clearly indicates FastAPI
            mock_head_resp = Mock()
            mock_head_resp.headers = {"server": "uvicorn"}
            mock_head.return_value = mock_head_resp
            
            # But endpoints return Flask-like response
            # (shouldn't matter because headers checked first)
            mock_get_resp = Mock()
            mock_get_resp.status_code = 200
            mock_get_resp.headers = {"content-type": "application/json"}
            mock_get_resp.json.return_value = {"swagger": "2.0"}
            mock_get.return_value = mock_get_resp
            
            framework, confidence = detector.detect("http://localhost:8000")
            
            # Should detect FastAPI from header
            assert framework == "fastapi"
            assert confidence >= 0.85


class TestFrameworkImpact:
    """Test framework detection impact on security auditor."""
    
    def test_flask_vulns_not_run_on_fastapi(self):
        """
        Integration test: Flask-specific vulns should be skipped on FastAPI.
        
        This is a placeholder for integration testing with SecurityAuditor.
        """
        # TODO: After SecurityAuditor integration, add real integration test
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
