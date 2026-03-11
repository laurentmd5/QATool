"""
Unit tests for Notifier: Slack, Discord, error handling.
"""
import pytest
from unittest.mock import patch, MagicMock
from core.notifier import SlackNotifier, DiscordNotifier

SLACK_WEBHOOK = "https://hooks.slack.com/services/test"
DISCORD_WEBHOOK = "https://discord.com/api/webhooks/test"

@pytest.fixture
def slack():
    return SlackNotifier(SLACK_WEBHOOK)

@pytest.fixture
def discord():
    return DiscordNotifier(DISCORD_WEBHOOK)

@patch("core.notifier.requests.post")
def test_slack_notify_security_vulns_success(mock_post, slack):
    mock_post.return_value.status_code = 200
    result = slack.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 80, "grade": "B"},
        vulns=[{"severity": "CRITICAL", "name": "SQLi", "endpoint": "/api"}]
    )
    assert result is True
    assert mock_post.called

@patch("core.notifier.requests.post")
def test_slack_notify_security_vulns_error(mock_post, slack):
    mock_post.side_effect = Exception("Slack error")
    result = slack.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 80, "grade": "B"},
        vulns=[{"severity": "CRITICAL", "name": "SQLi", "endpoint": "/api"}]
    )
    assert result is False

@patch("core.notifier.requests.post")
def test_discord_notify_security_vulns_success(mock_post, discord):
    mock_post.return_value.status_code = 204
    result = discord.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 90, "grade": "A"},
        vulns=[{"severity": "HIGH", "name": "XSS", "endpoint": "/xss"}]
    )
    assert result is True
    assert mock_post.called

@patch("core.notifier.requests.post")
def test_discord_notify_security_vulns_error(mock_post, discord):
    mock_post.side_effect = Exception("Discord error")
    result = discord.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 90, "grade": "A"},
        vulns=[{"severity": "HIGH", "name": "XSS", "endpoint": "/xss"}]
    )
    assert result is False

@patch("core.notifier.requests.post")
def test_slack_notify_security_vulns_no_vulns(mock_post, slack):
    result = slack.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 100, "grade": "A"},
        vulns=[]
    )
    assert result is True
    assert not mock_post.called

@patch("core.notifier.requests.post")
def test_discord_notify_security_vulns_no_vulns(mock_post, discord):
    result = discord.notify_security_vulns(
        base_url="https://test.com",
        score={"score": 100, "grade": "A"},
        vulns=[]
    )
    assert result is True
    assert not mock_post.called
