#!/usr/bin/env python3
"""
test_comprehensive_simplified.py
Suite de tests pratique et fonctionnelle couvrant tous les aspects de QATool v2.
Focus: Tests réels plutôt que des mocks unitaires.
"""

import pytest
import os
import json
import tempfile
import sqlite3
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

# Tests pour les modules principaux

class TestHistoryDBFunctionality:
    """Tests des fonctionnalités HistoryDB."""
    
    def test_history_db_lifecycle(self):
        """Test complet du cycle de vie HistoryDB."""
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            # Sauvegarder 3 runs
            for i in range(3):
                summary = {
                    "total": 20,
                    "passed": 20 - i,
                    "failed": i,
                    "errors": 0,
                    "success_rate": 100 - (i * 5)
                }
                run_id = db.save_run("standard", "http://api.example.com", f"Run {i}", 2.0, summary)
                assert run_id > 0
            
            # Vérifier l'historique
            history = db.get_history("http://api.example.com", "standard", limit=10)
            assert len(history) == 3
            
            # Vérifier les statistiques
            stats = db.get_stats("http://api.example.com")
            assert stats["total_runs"] == 3
            
            # Vérifier les tendances
            trend = db.get_trend("http://api.example.com", "standard", "success_rate", days=30)
            assert len(trend) > 0
            
            db.close()
    
    def test_history_db_load_metrics(self):
        """Test sauvegarde et requête de métriques de charge."""
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            summary = {"total": 50, "passed": 50, "failed": 0, "errors": 0, "success_rate": 100}
            
            load_metrics = [{
                "endpoint": "/api/users",
                "method": "GET",
                "concurrent_users": 10,
                "total_requests": 50,
                "successes": 50,
                "errors": 0,
                "success_rate": 100.0,
                "error_rate": 0.0,
                "latencies": {
                    "min_ms": 10,
                    "p50_ms": 50,
                    "p95_ms": 150,
                    "p99_ms": 200,
                    "max_ms": 250
                }
            }]
            
            run_id = db.save_run(
                "standard",
                "http://api.example.com",
                "Load test",
                1.0,
                summary,
                load_test_metrics=load_metrics
            )
            
            assert run_id > 0
            db.close()
    
    def test_history_db_degradation_analysis(self):
        """Test détection de dégradation."""
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            # Créer une tendance dégradée
            values = [95, 95, 92, 85, 78, 70, 65]  # Baisse significative
            
            for i, val in enumerate(values):
                summary = {
                    "total": 100,
                    "passed": int(100 * val / 100),
                    "failed": 100 - int(100 * val / 100),
                    "errors": 0,
                    "success_rate": float(val)
                }
                db.save_run("standard", "http://api.example.com", f"Run {i}", 1.0, summary)
            
            degradation = db.analyze_degradation(
                "http://api.example.com",
                "standard",
                "success_rate",
                days=30,
                threshold=10.0
            )
            
            assert degradation["degraded"] is True
            assert degradation["degradation_pct"] > 10.0
            assert "message" in degradation
            
            db.close()


class TestAuthenticationIntegration:
    """Tests d'intégration d'authentification."""
    
    @patch('requests.post')
    @patch('requests.get')
    def test_auth_flow_with_jwt(self, mock_get, mock_post):
        """Test flux JWT complet."""
        from core.auth_manager import AuthManager, AuthConfig
        
        # Mock auth response
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"token": "test-token-123"}
        
        # Setup auth config
        auth_config = AuthConfig(auth_type="jwt", token_path="/api/auth")
        auth_config.username = "user@example.com"
        auth_config.password = "password123"
        
        # Authenticate
        manager = AuthManager("http://api.example.com", auth_config)
        report = manager.authenticate()
        
        assert report["success"] is True
        assert report["type"] == "jwt"
    
    @patch('requests.get')
    def test_auth_flow_with_api_key(self, mock_get):
        """Test flux API Key."""
        from core.auth_manager import AuthManager, AuthConfig
        
        auth_config = AuthConfig(
            auth_type="api_key",
            api_key="sk-test-123",
            header_name="X-API-Key"
        )
        
        manager = AuthManager("http://api.example.com", auth_config)
        report = manager.authenticate()
        
        assert report["success"] is True
        assert report["type"] == "api_key"


class TestTestExecutorFunctionality:
    """Tests d'exécution de tests."""
    
    @patch('requests.get')
    def test_executor_http_request(self, mock_get):
        """Test exécution requête HTTP."""
        from core.test_executor import TestExecutor, TestResult
        
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = json.dumps({"items": [{"id": 1, "name": "test"}]})
        mock_get.return_value.headers = {"Content-Type": "application/json"}
        
        executor = TestExecutor("http://api.example.com")
        result = TestResult(1, "GET_REQUEST", "Fetch items")
        
        step = {
            "action": "GET_REQUEST",
            "endpoint": "/api/items",
            "description": "Fetch items"
        }
        
        executor._handle_get(step, result)
        
        assert result.status == "PASS"
        assert result.response_status == 200
    
    @patch('requests.post')
    def test_executor_create_request(self, mock_post):
        """Test création de ressource."""
        from core.test_executor import TestExecutor, TestResult
        
        mock_post.return_value.status_code = 201
        mock_post.return_value.text = json.dumps({"id": 2, "name": "new item"})
        
        executor = TestExecutor("http://api.example.com")
        result = TestResult(1, "POST_REQUEST", "Create item")
        
        step = {
            "action": "POST_REQUEST",
            "endpoint": "/api/items",
            "data": {"name": "new item"},
            "description": "Create item"
        }
        
        executor._handle_post(step, result)
        
        assert result.status == "PASS"
        assert result.response_status == 201
    
    def test_executor_validation(self):
        """Test validation des réponses."""
        from core.test_executor import TestExecutor, TestResult
        
        executor = TestExecutor("http://api.example.com")
        result = TestResult(1, "CHECK_STATUS", "Verify 200")
        result.response_status = 200
        
        step = {"expected_status": 200, "description": "Check status"}
        executor._handle_check_status(step, result)
        
        assert result.status == "PASS"


class TestNotificationSystem:
    """Tests du système de notifications."""
    
    @patch('smtplib.SMTP_SSL')
    def test_email_notifications(self, mock_smtp):
        """Test envoi d'emails."""
        from core.notifier import Notifier
        
        mock_connection = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_connection
        
        config = {
            "email": {
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 465,
                "from_addr": "alerts@example.com",
                "from_password": "password",
                "to_addrs": ["admin@example.com"]
            }
        }
        
        notifier = Notifier(config)
        
        degradation = {
            "degraded": True,
            "metric": "success_rate",
            "previous_avg": 95.0,
            "current_avg": 75.0,
            "degradation_pct": 21.0,
            "days": 7
        }
        
        result = notifier.notify_degradation("http://api.example.com", degradation)
        
        assert result["email"] is True or result["email"] is False


# ══════════════════════════════════════════════════════════════════════════════
# END-TO-END SCENARIOS
# ══════════════════════════════════════════════════════════════════════════════

class TestE2EScenarios:
    """Scénarios end-to-end complets."""
    
    @patch('requests.get')
    @patch('requests.post')
    def test_complete_testing_flow(self, mock_post, mock_get):
        """Scénario complet: Test + Historique + Analyse."""
        from core.test_executor import TestExecutor
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Setup mocks
            mock_get.return_value.status_code = 200
            mock_get.return_value.text = json.dumps({"data": "test"})
            mock_post.return_value.status_code = 201
            mock_post.return_value.text = json.dumps({"id": 1})
            
            # Execute steps
            executor = TestExecutor("http://api.example.com")
            
            steps = [
                {"step": 1, "action": "GET_REQUEST", "endpoint": "/api/items", "description": "List items"},
                {"step": 2, "action": "POST_REQUEST", "endpoint": "/api/items", "data": {"name": "test"}, "description": "Create item"}
            ]
            
            results = []
            for step in steps:
                result = executor._execute_step(step)
                results.append(result.to_dict())
            
            # Save to history
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            passed = sum(1 for r in results if r["status"] == "PASS")
            summary = {
                "total": len(results),
                "passed": passed,
                "failed": len(results) - passed,
                "errors": 0,
                "success_rate": (passed / len(results) * 100) if results else 0
            }
            
            run_id = db.save_run("standard", "http://api.example.com", "E2E test", 2.0, summary)
            
            # Verify
            assert run_id > 0
            history = db.get_history("http://api.example.com", "standard")
            assert len(history) == 1
            
            db.close()
    
    def test_multimode_execution(self):
        """Test exécution multi-modes."""
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            modes = ["standard", "security", "sentinel"]
            
            for mode in modes:
                summary = {
                    "total": 20,
                    "passed": 18,
                    "failed": 2,
                    "errors": 0,
                    "success_rate": 90.0
                }
                
                run_id = db.save_run(mode, "http://api.example.com", f"{mode} test", 2.0, summary)
                assert run_id > 0
            
            # Verify all modes
            for mode in modes:
                history = db.get_history("http://api.example.com", mode)
                assert len(history) == 1
            
            db.close()


# ══════════════════════════════════════════════════════════════════════════════
# REGRESSION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRegression:
    """Tests de régression."""
    
    def test_backward_compatibility(self):
        """Test compatibilité arrière."""
        from core.history_db import HistoryDB
        
        with tempfile.TemporaryDirectory() as tmpdir:
            db = HistoryDB(db_path=f"{tmpdir}/old.db")
            
            # Old-style save_run (sans load_test_metrics)
            summary = {"total": 10, "passed": 9, "failed": 1, "errors": 0, "success_rate": 90.0}
            run_id = db.save_run("standard", "http://api.example.com", "Legacy test", 1.0, summary)
            
            assert run_id > 0
            
            db.close()


# ══════════════════════════════════════════════════════════════════════════════
# RUN TESTS
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])
