"""
Unit tests for SecurityAuditor: HTTP logic, edge cases.
"""
import pytest
from unittest.mock import patch, MagicMock
import core.security_auditor as sa

@patch("core.security_auditor.requests.Session")
def test_test_idor_vulnerable(mock_session):
    mock_sess = MagicMock()
    mock_session.return_value = mock_sess
    # Simulate 2 endpoints returning 200 and long text
    mock_sess.get.side_effect = [MagicMock(status_code=200, text="x"*120), MagicMock(status_code=200, text="x"*120), MagicMock(status_code=404, text="")]
    result = sa.test_idor("https://test.com")
    assert result["vulnerable"] is True
    assert "Accès à 2 endpoints" in result["details"]

@patch("core.security_auditor.requests.Session")
def test_test_idor_not_vulnerable(mock_session):
    mock_sess = MagicMock()
    mock_session.return_value = mock_sess
    # All endpoints return 404
    mock_sess.get.side_effect = [MagicMock(status_code=404, text=""), MagicMock(status_code=404, text=""), MagicMock(status_code=404, text="")]
    result = sa.test_idor("https://test.com")
    assert result["vulnerable"] is False

@patch("core.security_auditor.requests.Session")
def test_test_horizontal_priv_escalation_vulnerable(mock_session):
    mock_sess = MagicMock()
    mock_session.return_value = mock_sess
    # /admin returns 200 and long text
    mock_sess.get.side_effect = [MagicMock(status_code=200, text="x"*60), MagicMock(status_code=404, text="")]
    result = sa.test_horizontal_priv_escalation("https://test.com")
    assert result["vulnerable"] is True
    assert "Accès au panel /admin" in result["details"]

@patch("core.security_auditor.requests.Session")
def test_test_horizontal_priv_escalation_not_vulnerable(mock_session):
    mock_sess = MagicMock()
    mock_session.return_value = mock_sess
    # Both endpoints return 404
    mock_sess.get.side_effect = [MagicMock(status_code=404, text=""), MagicMock(status_code=404, text="")]
    result = sa.test_horizontal_priv_escalation("https://test.com")
    assert result["vulnerable"] is False

@patch("core.security_auditor.requests.Session")
def test_test_idor_exception(mock_session):
    mock_session.side_effect = Exception("Session error")
    result = sa.test_idor("https://test.com")
    assert result["vulnerable"] is False
    assert "Impossible" in result["details"]
