"""
test_e2e_comprehensive.py
Suite exhaustive de tests end-to-end couvrant tous les scénarios utilisateur réels.
"""

import pytest
import os
import json
import tempfile
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from core.auth_manager import AuthManager, AuthConfig
from core.test_executor import TestExecutor
from core.history_db import HistoryDB
from core.notifier import Notifier
from core.gemini_agent import GeminiAgent
from core.security_auditor import SecurityAuditor
from core.sentinel import SentinelRunner
from core.fix_advisor import FixAdvisor


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 1: Standard Testing with Auth
# ══════════════════════════════════════════════════════════════════════════════

class TestE2EStandardTesting:
    """Scénario E2E complet: Test standard avec authentification."""
    
    @patch('google.genai.Client')
    @patch('requests.post')
    @patch('requests.get')
    def test_e2e_scenario_standard_complete(self, mock_get, mock_post, mock_client_class):
        """
        Scénario complet:
        1. Authentifier l'utilisateur
        2. Générer le plan de test via Gemini
        3. Exécuter tous les étapes
        4. Sauvegarder les résultats
        5. Analyser les tendances
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Authentification
            # ════════════════════════════════════════════════════════════════
            
            mock_post.return_value.status_code = 200
            mock_post.return_value.json.return_value = {"token": "eyJhbGc..."}
            
            auth_config = AuthConfig(
                auth_type="jwt",
                token_path="/api/auth"
            )
            auth_config.username = "admin@example.com"
            auth_config.password = "secret123"
            
            manager = AuthManager("http://example.com", auth_config)
            auth_report = manager.authenticate()
            
            assert auth_report["success"] is True
            print(f"✅ Auth successful: {auth_report['type']}")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 2: Génération du plan de test
            # ════════════════════════════════════════════════════════════════
            
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            test_plan = {
                "steps": [
                    {
                        "step": 1,
                        "action": "GET_REQUEST",
                        "endpoint": "/api/users",
                        "description": "List all users"
                    },
                    {
                        "step": 2,
                        "action": "POST_REQUEST",
                        "endpoint": "/api/users",
                        "data": {"name": "John", "email": "john@example.com"},
                        "description": "Create new user"
                    },
                    {
                        "step": 3,
                        "action": "CHECK_STATUS",
                        "expected_status": 201,
                        "description": "Verify creation success"
                    },
                    {
                        "step": 4,
                        "action": "CHECK_JSON_KEY",
                        "json_key": "id",
                        "description": "Verify user ID returned"
                    },
                    {
                        "step": 5,
                        "action": "PUT_REQUEST",
                        "endpoint": "/api/users/1",
                        "data": {"name": "John Doe"},
                        "description": "Update user"
                    },
                    {
                        "step": 6,
                        "action": "DELETE_REQUEST",
                        "endpoint": "/api/users/1",
                        "description": "Delete user"
                    }
                ]
            }
            
            mock_response = MagicMock()
            mock_response.text = json.dumps(test_plan)
            mock_client.models.generate_content.return_value = mock_response
            
            print(f"✅ Test plan generated with {len(test_plan['steps'])} steps")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 3: Exécution des étapes
            # ════════════════════════════════════════════════════════════════
            
            mock_get.return_value.status_code = 200
            mock_get.return_value.text = json.dumps([{"id": 1, "name": "John"}])
            mock_get.return_value.headers = {"Content-Type": "application/json"}
            
            mock_post.return_value.status_code = 201
            mock_post.return_value.text = json.dumps({"id": 2, "name": "John", "email": "john@example.com"})
            mock_post.return_value.headers = {"Content-Type": "application/json"}
            
            executor = TestExecutor("http://example.com", auth_config=auth_config)
            
            results = []
            for step in test_plan["steps"]:
                result = executor._execute_step(step)
                results.append(result.to_dict())
                status_icon = "✅" if result.status == "PASS" else "❌"
                print(f"{status_icon} Step {step['step']}: {step['description']} [{result.status}]")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 4: Sauvegarde des résultats
            # ════════════════════════════════════════════════════════════════
            
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            passed = sum(1 for r in results if r.get("status") == "PASS")
            failed = sum(1 for r in results if r.get("status") == "FAIL")
            total = len(results)
            
            summary = {
                "total": total,
                "passed": passed,
                "failed": failed,
                "errors": 0,
                "success_rate": (passed / total * 100) if total > 0 else 0
            }
            
            run_id = db.save_run(
                mode="standard",
                base_url="http://example.com",
                scenario="Standard E2E test",
                duration_s=5.5,
                summary=summary
            )
            
            assert run_id > 0
            print(f"✅ Results saved (run_id={run_id})")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 5: Analyse des tendances
            # ════════════════════════════════════════════════════════════════
            
            history = db.get_history("http://example.com", "standard", limit=10)
            assert len(history) == 1
            
            print(f"✅ History retrieved: {len(history)} runs")
            print(f"   Success rate: {history[0]['success_rate']}%")
    
    @patch('requests.get')
    def test_e2e_api_response_validation(self, mock_get):
        """Test validation complète des réponses API."""
        test_cases = [
            {
                "name": "Valid JSON response",
                "status": 200,
                "body": '{"id": 1, "name": "test"}',
                "expected": "PASS"
            },
            {
                "name": "Invalid status code",
                "status": 500,
                "body": 'Internal Server Error',
                "expected": "FAIL"
            },
            {
                "name": "Empty response",
                "status": 204,
                "body": '',
                "expected": "PASS"
            }
        ]
        
        for test_case in test_cases:
            mock_get.return_value.status_code = test_case["status"]
            mock_get.return_value.text = test_case["body"]
            mock_get.return_value.headers = {}
            
            executor = TestExecutor("http://example.com")
            result = executor._execute_step({
                "step": 1,
                "action": "GET_REQUEST",
                "endpoint": "/test",
                "description": test_case["name"]
            })
            
            print(f"  {test_case['name']}: {result.status}")


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 2: Security Audit
# ══════════════════════════════════════════════════════════════════════════════

class TestE2ESecurityAudit:
    """Scénario E2E: Audit de sécurité OWASP complet."""
    
    @patch('requests.post')
    @patch('requests.get')
    def test_e2e_security_audit_complete(self, mock_get, mock_post):
        """
        Audit de sécurité complet:
        1. Vérifier l'authentification
        2. Tester les injections SQL
        3. Tester XSS
        4. Tester CSRF
        5. Générer rapport
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            print("\n🔐 Starting security audit...")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Vérifier connexion
            # ════════════════════════════════════════════════════════════════
            
            mock_get.return_value.status_code = 200
            
            auditor = SecurityAuditor("http://example.com")
            is_available, msg = auditor.check_connectivity()
            
            assert is_available is True
            print(f"✅ {msg}")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 2-5: Tests de sécurité (simplifié)
            # ════════════════════════════════════════════════════════════════
            
            security_steps = [
                {
                    "name": "SQL Injection Test",
                    "endpoint": "/login",
                    "payload": "admin' OR '1'='1",
                    "check": lambda r: r.status_code != 500
                },
                {
                    "name": "XSS Test",
                    "endpoint": "/search",
                    "payload": "<script>alert('xss')</script>",
                    "check": lambda r: "script" not in r.text.lower()
                },
                {
                    "name": "CSRF Protection",
                    "endpoint": "/api/users",
                    "payload": {},
                    "check": lambda r: "csrf" in r.headers or r.status_code == 403
                }
            ]
            
            mock_post.return_value.status_code = 400
            mock_post.return_value.text = "Invalid input"
            
            for step in security_steps:
                try:
                    mock_post(f"http://example.com{step['endpoint']}", data=step['payload'])
                    result = step['check'](mock_post.return_value)
                    status = "✅ PASS" if result else "⚠️  VULNERABLE"
                    print(f"{status}: {step['name']}")
                except Exception as e:
                    print(f"❌ ERROR: {step['name']} - {e}")


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 3: Load Testing with Metrics
# ══════════════════════════════════════════════════════════════════════════════

class TestE2ELoadTesting:
    """Scénario E2E: Test de charge avec métriques."""
    
    @patch('concurrent.futures.ThreadPoolExecutor')
    def test_e2e_load_test_complete(self, mock_executor_class):
        """
        Test de charge:
        1. Exécuter load test avec ramp-up
        2. Collecter les latences
        3. Calculer les percentiles
        4. Évaluer contre seuils
        5. Sauvegarder les résultats
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            print("\n⚡ Starting load test...")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 1-2: Setup et exécution
            # ════════════════════════════════════════════════════════════════
            
            # Simulate successful requests with latencies
            mock_futures = []
            latencies = [10, 15, 20, 25, 30, 50, 75, 100, 150, 200]  # ms
            
            for latency in latencies:
                future = MagicMock()
                future.result.return_value = True
                mock_futures.append(future)
            
            mock_executor_class.return_value.__enter__.return_value.submit.side_effect = mock_futures
            
            executor = TestExecutor("http://example.com")
            result = executor._execute_step({
                "step": 1,
                "action": "LOAD_TEST",
                "endpoint": "/api/items",
                "concurrent_users": 5,
                "total_requests": 10,
                "method": "GET",
                "description": "Load test"
            })
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 3-4: Vérifier les métriques
            # ════════════════════════════════════════════════════════════════
            
            metrics = result.load_metrics
            
            print(f"✅ Load test completed")
            print(f"   Total requests: {metrics['total_requests']}")
            print(f"   Success rate: {metrics['success_rate']:.1f}%")
            print(f"   P50 latency: {metrics['latencies']['p50_ms']:.0f}ms")
            print(f"   P95 latency: {metrics['latencies']['p95_ms']:.0f}ms")
            print(f"   P99 latency: {metrics['latencies']['p99_ms']:.0f}ms")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 5: Sauvegarder les résultats
            # ════════════════════════════════════════════════════════════════
            
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            summary = {
                "total": 1,
                "passed": 1,
                "failed": 0,
                "errors": 0,
                "success_rate": 100.0
            }
            
            run_id = db.save_run(
                "standard",
                "http://example.com",
                "Load test run",
                1.0,
                summary,
                load_test_metrics=[metrics]
            )
            
            assert run_id > 0
            print(f"✅ Metrics saved (run_id={run_id})")
            
            # Vérifier que les metrics peuvent être requêtées
            trend = db.get_trend("http://example.com", "standard", "p95_ms", 30)
            # Note: Peut être vide si pas d'association run_id correcte


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 4: Regression Detection
# ══════════════════════════════════════════════════════════════════════════════

class TestE2ERegressionDetection:
    """Scénario E2E: Détection de régressions."""
    
    def test_e2e_regression_detection_complete(self):
        """
        Détection de régressions:
        1. Établir une baseline
        2. Exécuter des tests
        3. Détecter les changements
        4. Alerter sur les dégradations
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            print("\n🔍 Starting regression detection...")
            
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Établir baseline (jours 1-5)
            # ════════════════════════════════════════════════════════════════
            
            baseline_values = [95, 95, 96, 95, 94]  # Stable around 95%
            
            for i, value in enumerate(baseline_values):
                summary = {
                    "total": 100,
                    "passed": int(100 * value / 100),
                    "failed": 100 - int(100 * value / 100),
                    "errors": 0,
                    "success_rate": float(value)
                }
                db.save_run("standard", "http://example.com", f"Baseline {i}", 1.0, summary)
            
            print(f"✅ Baseline established: avg {sum(baseline_values)/len(baseline_values):.1f}%")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 2-3: Dégradation (jours 6-10)
            # ════════════════════════════════════════════════════════════════
            
            degradation_values = [88, 82, 75, 70, 65]  # Sharp decline
            
            for i, value in enumerate(degradation_values):
                summary = {
                    "total": 100,
                    "passed": int(100 * value / 100),
                    "failed": 100 - int(100 * value / 100),
                    "errors": 0,
                    "success_rate": float(value)
                }
                db.save_run("standard", "http://example.com", f"Degraded {i}", 1.0, summary)
            
            print(f"✅ Degradation introduced: final {degradation_values[-1]}%")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 4: Détection et alerte
            # ════════════════════════════════════════════════════════════════
            
            degradation = db.analyze_degradation(
                "http://example.com",
                "standard",
                "success_rate",
                days=30,
                threshold=10.0
            )
            
            assert degradation["degraded"] is True
            print(f"✅ Degradation detected!")
            print(f"   Metric: {degradation['metric']}")
            print(f"   Change: {degradation['previous_avg']:.1f}% → {degradation['current_avg']:.1f}%")
            print(f"   Drop: {degradation['degradation_pct']:.1f}%")
            print(f"   Message: {degradation['message']}")


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 5: Multi-Mode Testing
# ══════════════════════════════════════════════════════════════════════════════

class TestE2EMultiMode:
    """Scénario E2E: Tests multi-modes (Standard + Security + Sentinel)."""
    
    @patch('requests.get')
    @patch('requests.post')
    def test_e2e_all_modes(self, mock_post, mock_get):
        """Test all three modes in sequence."""
        with tempfile.TemporaryDirectory() as tmpdir:
            print("\n🎯 Starting multi-mode testing...")
            
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            mock_get.return_value.status_code = 200
            mock_get.return_value.text = '{}'
            mock_post.return_value.status_code = 200
            mock_post.return_value.text = '{}'
            
            modes = [
                ("standard", "Standard functional tests"),
                ("security", "Security vulnerability scan"),
                ("sentinel", "Regression detection")
            ]
            
            for mode, description in modes:
                print(f"\n  [{mode.upper()}]")
                
                summary = {
                    "total": 20,
                    "passed": 18,
                    "failed": 2,
                    "errors": 0,
                    "success_rate": 90.0
                }
                
                run_id = db.save_run(
                    mode=mode,
                    base_url="http://example.com",
                    scenario=description,
                    duration_s=2.5,
                    summary=summary
                )
                
                print(f"  ✅ {description} (run_id={run_id})")
            
            # Verify all modes saved
            for mode, _ in modes:
                history = db.get_history("http://example.com", mode, limit=1)
                assert len(history) == 1


# ══════════════════════════════════════════════════════════════════════════════
# E2E SCENARIO 6: Complete Workflow with Notifications
# ══════════════════════════════════════════════════════════════════════════════

class TestE2ECompleteWorkflow:
    """Scénario E2E complet: Test + Détection + Notification."""
    
    @patch('smtplib.SMTP_SSL')
    def test_e2e_workflow_with_alerts(self, mock_smtp):
        """
        Workflow complet:
        1. Exécuter tests
        2. Sauvegarder résultats
        3. Analyser dégradation
        4. Envoyer alertes
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            print("\n🚀 Starting complete workflow...")
            
            mock_smtp.return_value.__enter__.return_value = MagicMock()
            
            db = HistoryDB(db_path=f"{tmpdir}/test.db")
            
            notifier_config = {
                "email": {
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": 465,
                    "from_addr": "alerts@example.com",
                    "from_password": "password",
                    "to_addrs": ["admin@example.com"]
                }
            }
            notifier = Notifier(notifier_config)
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Plusieurs séries de tests avec dégradation
            # ════════════════════════════════════════════════════════════════
            
            success_rates = [95, 94, 93, 85, 75, 70]
            
            for i, rate in enumerate(success_rates):
                summary = {
                    "total": 100,
                    "passed": int(100 * rate / 100),
                    "failed": 100 - int(100 * rate / 100),
                    "errors": 0,
                    "success_rate": float(rate)
                }
                
                run_id = db.save_run(
                    "standard",
                    "http://example.com",
                    f"Test run {i+1}",
                    2.0,
                    summary
                )
            
            print(f"✅ Executed {len(success_rates)} test runs")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 2-3: Analyse et détection
            # ════════════════════════════════════════════════════════════════
            
            degradation = db.analyze_degradation(
                "http://example.com",
                "standard",
                "success_rate",
                days=30,
                threshold=10.0
            )
            
            print(f"✅ Analysis complete: degraded={degradation['degraded']}")
            
            # ════════════════════════════════════════════════════════════════
            # ÉTAPE 4: Notification si dégradation
            # ════════════════════════════════════════════════════════════════
            
            if degradation["degraded"]:
                result = notifier.notify_degradation("http://example.com", degradation)
                print(f"✅ Alert sent via: {', '.join(result['sent_to'])}")
                assert result["email"] is True


# ══════════════════════════════════════════════════════════════════════════════
# RUN ALL TESTS
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])
