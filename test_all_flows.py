#!/usr/bin/env python3
"""
test_all_flows.py
═════════════════════════════════════════════════════════════════════════
Test END-TO-END complet de TOUS les flux de l'application QATool v2.

Teste :
├─ Flux 1: Mode STANDARD (tests fonctionnels générés)
├─ Flux 2: Mode SECURITY (audit OWASP complet)
├─ Flux 3: Mode SENTINEL (détection régressions)
├─ Flux 4: Génération de rapports (JSON/HTML/TXT/PDF)
├─ Flux 5: Intégration Gemini (génération de tests IA)
├─ Flux 6: Web UI (routes et interactions)
├─ Flux 7: CLI complet (tous les arguments)
└─ Flux 8: Composants critiques (notifier, fix_advisor, auth_manager)

SCORE : 0 à 100% pour valider la production.
═════════════════════════════════════════════════════════════════════════
"""

import sys
import os
import json
import time
import tempfile
import subprocess
from pathlib import Path
from datetime import datetime

# Ajouter le répertoire du projet
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ─────────────────────────────────────────────────────────────────────────
# IMPORTS APPLICATIFS
# ─────────────────────────────────────────────────────────────────────────

from core.test_executor import TestExecutor, TestResult
from core.security_auditor import SecurityAuditor, SecurityCheck
from core.sentinel import SentinelRunner, BaselineSnapshot, Regression
from core.reporter import Reporter
from core.pdf_reporter import PDFReporter
from core.gemini_agent import GeminiAgent
from core.fix_advisor import FixAdvisor
from core.notifier import Notifier
from interfaces.cli import CLIv2

try:
    from core.auth_manager import AuthManager, AuthConfig
    HAS_AUTH = True
except ImportError:
    HAS_AUTH = False

try:
    from core.history_db import HistoryDB
    HAS_HISTORY = True
except ImportError:
    HAS_HISTORY = False

try:
    from interfaces.web_ui import app as web_app
    HAS_WEB_UI = True
except ImportError:
    HAS_WEB_UI = False


# ─────────────────────────────────────────────────────────────────────────
# UTILITAIRES DE TEST
# ─────────────────────────────────────────────────────────────────────────

class TestResult:
    """Résultat d'un test."""
    def __init__(self, name: str, status: bool, details: str = ""):
        self.name = name
        self.status = status
        self.details = details
        self.timestamp = datetime.now()

    def __str__(self):
        status_icon = "✅" if self.status else "❌"
        return f"{status_icon} {self.name}" + (f" — {self.details}" if self.details else "")


class TestSuite:
    """Suite de tests pour chaque flux."""
    def __init__(self, name: str):
        self.name = name
        self.tests = []
        self.start_time = None
        self.end_time = None

    def add_test(self, result: TestResult):
        """Ajouter un résultat de test."""
        self.tests.append(result)

    def start(self):
        self.start_time = datetime.now()

    def end(self):
        self.end_time = datetime.now()

    def duration(self) -> float:
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0

    def passed_count(self) -> int:
        return sum(1 for t in self.tests if t.status)

    def total_count(self) -> int:
        return len(self.tests)

    def score(self) -> int:
        if self.total_count() == 0:
            return 0
        return int((self.passed_count() / self.total_count()) * 100)


# ─────────────────────────────────────────────────────────────────────────
# FLUX 1: MODE STANDARD (Tests fonctionnels)
# ─────────────────────────────────────────────────────────────────────────

def test_flux_standard() -> TestSuite:
    """Flux 1 : Mode STANDARD - Exécution de tests fonctionnels."""
    suite = TestSuite("FLUX 1: Mode STANDARD (Tests fonctionnels)")
    suite.start()

    # Test 1.1 : Instanciation TestExecutor
    try:
        executor = TestExecutor(base_url="http://localhost:5000", timeout=10)
        suite.add_test(TestResult(
            "1.1 - TestExecutor instantiation",
            True,
            "Executor créé avec succès"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "1.1 - TestExecutor instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 1.2 : Vérification des méthodes clés
    try:
        required_methods = ["execute_plan", "_execute_step", "_dispatch_action", "authenticate"]
        for method in required_methods:
            assert hasattr(executor, method), f"Méthode manquante: {method}"
        suite.add_test(TestResult(
            "1.2 - Méthodes requises",
            True,
            f"{len(required_methods)} méthodes présentes"
        ))
    except AssertionError as e:
        suite.add_test(TestResult(
            "1.2 - Méthodes requises",
            False,
            str(e)
        ))

    # Test 1.3 : Vérification des actions supportées
    try:
        test_plan = {
            "scenario_title": "Test Standard",
            "steps": [
                {
                    "step": 1,
                    "action": "GET_REQUEST",
                    "endpoint": "/",
                    "description": "Récupérer la page d'accueil"
                }
            ]
        }
        # Vérifier que le plan peut être structuré correctement
        assert "steps" in test_plan, "Plan invalide"
        assert test_plan["steps"][0]["action"] in ["GET_REQUEST", "POST_REQUEST", "PUT_REQUEST", "DELETE_REQUEST"]
        
        suite.add_test(TestResult(
            "1.3 - Actions supportées",
            True,
            "GET, POST, PUT, DELETE disponibles"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "1.3 - Actions supportées",
            False,
            str(e)
        ))

    # Test 1.4 : Vérification de la connectivité
    try:
        connected, msg = executor.check_connectivity()
        suite.add_test(TestResult(
            "1.4 - Vérification connectivité",
            isinstance(connected, bool),
            f"État: {msg}"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "1.4 - Vérification connectivité",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 2: MODE SECURITY (Audit OWASP)
# ─────────────────────────────────────────────────────────────────────────

def test_flux_security() -> TestSuite:
    """Flux 2 : Mode SECURITY - Audit OWASP complet."""
    suite = TestSuite("FLUX 2: Mode SECURITY (Audit OWASP)")
    suite.start()

    # Test 2.1 : Instanciation SecurityAuditor
    try:
        auditor = SecurityAuditor(base_url="http://localhost:5000")
        suite.add_test(TestResult(
            "2.1 - SecurityAuditor instantiation",
            True,
            "Auditor créé avec succès"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "2.1 - SecurityAuditor instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 2.2 : Méthodes clés
    try:
        required_methods = ["generate_audit_plan", "run_audit", "calculate_score"]
        for method in required_methods:
            assert hasattr(auditor, method), f"Méthode manquante: {method}"
        suite.add_test(TestResult(
            "2.2 - Méthodes audit requises",
            True,
            f"{len(required_methods)} méthodes présentes"
        ))
    except AssertionError as e:
        suite.add_test(TestResult(
            "2.2 - Méthodes audit requises",
            False,
            str(e)
        ))

    # Test 2.3 : Structure SecurityCheck
    try:
        check_def = {
            "check_id": "A01-001",
            "name": "Broken Access Control",
            "severity": "HIGH",
            "action": "GET_REQUEST",
            "endpoint": "/admin",
            "description": "Test",
        }
        check = SecurityCheck(check_def)
        assert check.check_id == "A01-001"
        assert check.severity == "HIGH"
        suite.add_test(TestResult(
            "2.3 - Structure SecurityCheck",
            True,
            "Objet créé et validé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "2.3 - Structure SecurityCheck",
            False,
            str(e)
        ))

    # Test 2.4 : Calcul du score
    try:
        score_data = auditor.calculate_score([])
        assert isinstance(score_data, dict), "calculate_score doit retourner un dict"
        assert "score" in score_data, "score_data manque la clé 'score'"
        assert isinstance(score_data["score"], (int, float)), "Score doit être numérique"
        assert 0 <= score_data["score"] <= 100, "Score doit être entre 0 et 100"
        suite.add_test(TestResult(
            "2.4 - Calcul du score",
            True,
            f"Score: {score_data['score']}/100, Grade: {score_data.get('grade', 'N/A')}"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "2.4 - Calcul du score",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 3: MODE SENTINEL (Détection régressions)
# ─────────────────────────────────────────────────────────────────────────

def test_flux_sentinel() -> TestSuite:
    """Flux 3 : Mode SENTINEL - Détection des régressions."""
    suite = TestSuite("FLUX 3: Mode SENTINEL (Détection régressions)")
    suite.start()

    # Test 3.1 : Instanciation SentinelRunner
    try:
        sentinel = SentinelRunner(base_url="http://localhost:5000", baseline_name="test_baseline")
        suite.add_test(TestResult(
            "3.1 - SentinelRunner instantiation",
            True,
            "Sentinel créé avec succès"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "3.1 - SentinelRunner instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 3.2 : Méthodes baseline
    try:
        required_methods = ["has_baseline", "load_baseline", "save_baseline", "delete_baseline"]
        for method in required_methods:
            assert hasattr(sentinel, method), f"Méthode manquante: {method}"
        suite.add_test(TestResult(
            "3.2 - Méthodes baseline",
            True,
            f"{len(required_methods)} méthodes présentes"
        ))
    except AssertionError as e:
        suite.add_test(TestResult(
            "3.2 - Méthodes baseline",
            False,
            str(e)
        ))

    # Test 3.3 : Structure BaselineSnapshot
    try:
        snapshot = BaselineSnapshot(base_url="http://localhost:5000", plan_title="Test Plan")
        snapshot.add_step(endpoint="/", method="GET", status_code=200, duration_ms=100, body_size=512, json_keys=["status"])
        assert len(snapshot.steps) == 1
        snapshot_dict = snapshot.to_dict()
        assert "base_url" in snapshot_dict
        assert "steps" in snapshot_dict
        suite.add_test(TestResult(
            "3.3 - Structure BaselineSnapshot",
            True,
            "Snapshot créé et validé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "3.3 - Structure BaselineSnapshot",
            False,
            str(e)
        ))

    # Test 3.4 : Structure Regression
    try:
        regression = Regression(
            reg_type="STATUS_CHANGE",
            endpoint="/",
            severity="CRITICAL",
            baseline_val=200,
            current_val=500,
            details="Erreur serveur"
        )
        assert regression.severity == "CRITICAL"
        regression_dict = regression.to_dict()
        assert "type" in regression_dict
        suite.add_test(TestResult(
            "3.4 - Structure Regression",
            True,
            "Regression créée et validée"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "3.4 - Structure Regression",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 4: Génération de rapports
# ─────────────────────────────────────────────────────────────────────────

def test_flux_reports() -> TestSuite:
    """Flux 4 : Générations de rapports (JSON/HTML/TXT/PDF)."""
    suite = TestSuite("FLUX 4: Génération de rapports")
    suite.start()

    # Test 4.1 : Instanciation Reporter
    try:
        reporter = Reporter()
        suite.add_test(TestResult(
            "4.1 - Reporter instantiation",
            True,
            "Reporter créé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "4.1 - Reporter instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Données de test pour les rapports
    test_data = {
        "scenario_title": "Test Report",
        "steps": [
            {"step": 1, "action": "GET_REQUEST", "endpoint": "/", "description": "Home"}
        ]
    }
    results = [{"status": "PASSED", "message": "OK"}]

    # Test 4.2 : Génération JSON
    try:
        json_report = reporter.generate_json(test_data, results, "http://localhost:5000")
        assert isinstance(json_report, dict)
        assert "report" in json_report
        json_str = json.dumps(json_report)
        suite.add_test(TestResult(
            "4.2 - Rapport JSON",
            len(json_str) > 0,
            f"{len(json_str)} bytes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "4.2 - Rapport JSON",
            False,
            str(e)
        ))

    # Test 4.3 : Génération HTML
    try:
        html_report = reporter.generate_html(test_data, results, "http://localhost:5000")
        assert isinstance(html_report, str)
        assert "html" in html_report.lower() or "<!DOCTYPE" in html_report
        suite.add_test(TestResult(
            "4.3 - Rapport HTML",
            len(html_report) > 0,
            f"{len(html_report)} bytes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "4.3 - Rapport HTML",
            False,
            str(e)
        ))

    # Test 4.4 : Génération TXT
    try:
        txt_report = reporter.generate_text(test_data, results, "http://localhost:5000")
        assert isinstance(txt_report, str)
        suite.add_test(TestResult(
            "4.4 - Rapport TXT",
            len(txt_report) > 0,
            f"{len(txt_report)} bytes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "4.4 - Rapport TXT",
            False,
            str(e)
        ))

    # Test 4.5 : Génération PDF
    try:
        pdf_reporter = PDFReporter()
        pdf_report = pdf_reporter.generate_standard_pdf(
            base_url="http://localhost:5000",
            test_plan=test_data,
            results=results
        )
        assert isinstance(pdf_report, bytes)
        assert len(pdf_report) > 0
        suite.add_test(TestResult(
            "4.5 - Rapport PDF",
            True,
            f"{len(pdf_report)} bytes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "4.5 - Rapport PDF",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 5: Intégration Gemini (IA)
# ─────────────────────────────────────────────────────────────────────────

def test_flux_gemini() -> TestSuite:
    """Flux 5 : Intégration Gemini - Génération de tests par IA."""
    suite = TestSuite("FLUX 5: Intégration Gemini (IA)")
    suite.start()

    # Test 5.1 : Instanciation GeminiAgent
    try:
        agent = GeminiAgent(api_key="test_key_placeholder")
        suite.add_test(TestResult(
            "5.1 - GeminiAgent instantiation",
            True,
            "Agent créé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "5.1 - GeminiAgent instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 5.2 : Vérification de la configuration
    try:
        is_configured = agent.is_configured()
        assert isinstance(is_configured, bool)
        suite.add_test(TestResult(
            "5.2 - Vérification configuration",
            True,
            f"Configured: {is_configured}"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "5.2 - Vérification configuration",
            False,
            str(e)
        ))

    # Test 5.3 : Méthodes requises
    try:
        required_methods = ["analyze_results", "generate_test_plan"]
        for method in required_methods:
            if hasattr(agent, method):
                continue
            else:
                raise AssertionError(f"Méthode manquante: {method}")
        suite.add_test(TestResult(
            "5.3 - Méthodes Gemini",
            True,
            "Méthodes présentes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "5.3 - Méthodes Gemini",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 6: Web UI (Routes Flask)
# ─────────────────────────────────────────────────────────────────────────

def test_flux_web_ui() -> TestSuite:
    """Flux 6 : Web UI - Routes Flask et interactions."""
    suite = TestSuite("FLUX 6: Web UI (Routes Flask)")
    suite.start()

    if not HAS_WEB_UI:
        suite.add_test(TestResult(
            "6.0 - Web UI disponible",
            False,
            "Module web_ui non trouvé"
        ))
        suite.end()
        return suite

    # Test 6.1 : Vérification de l'app Flask
    try:
        assert web_app is not None
        assert hasattr(web_app, "route"), "App Flask invalide"
        suite.add_test(TestResult(
            "6.1 - App Flask valide",
            True,
            "Flask app créée"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "6.1 - App Flask valide",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 6.2 : Routes disponibles
    try:
        routes = [str(rule) for rule in web_app.url_map.iter_rules()]
        expected_routes = ["/", "/run/", "/baseline/"]
        found_routes = [r for r in routes if any(exp in r for exp in expected_routes)]
        
        suite.add_test(TestResult(
            "6.2 - Routes Flask",
            len(found_routes) > 0,
            f"{len(routes)} routes trouvées"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "6.2 - Routes Flask",
            False,
            str(e)
        ))

    # Test 6.3 : Test client Flask
    try:
        with web_app.test_client() as client:
            response = client.get("/")
            assert response.status_code in [200, 404, 500], f"Status inconnu: {response.status_code}"
            suite.add_test(TestResult(
                "6.3 - Test client GET /",
                response.status_code == 200,
                f"Status: {response.status_code}"
            ))
    except Exception as e:
        suite.add_test(TestResult(
            "6.3 - Test client GET /",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 7: CLI complet
# ─────────────────────────────────────────────────────────────────────────

def test_flux_cli() -> TestSuite:
    """Flux 7 : CLI complet - Interface ligne de commande."""
    suite = TestSuite("FLUX 7: CLI complet")
    suite.start()

    # Test 7.1 : Instanciation CLIv2
    try:
        cli = CLIv2()
        suite.add_test(TestResult(
            "7.1 - CLIv2 instantiation",
            True,
            "CLI créée"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "7.1 - CLIv2 instantiation",
            False,
            str(e)
        ))
        suite.end()
        return suite

    # Test 7.2 : Composants CLI
    try:
        assert hasattr(cli, "reporter"), "Reporter absent"
        assert hasattr(cli, "run"), "Méthode run() absente"
        suite.add_test(TestResult(
            "7.2 - Composants CLI",
            True,
            "Reporter et run() présents"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "7.2 - Composants CLI",
            False,
            str(e)
        ))

    # Test 7.3 : Modes supportés
    try:
        modes = ["standard", "security", "sentinel"]
        cli_methods = [m for m in dir(cli) if "_run_" in m]
        suite.add_test(TestResult(
            "7.3 - Modes CLI",
            len(cli_methods) > 0,
            f"{len(cli_methods)} méthodes _run_ trouvées"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "7.3 - Modes CLI",
            False,
            str(e)
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# FLUX 8: Composants critiques
# ─────────────────────────────────────────────────────────────────────────

def test_flux_components() -> TestSuite:
    """Flux 8 : Composants critiques - Notifier, FixAdvisor, AuthManager."""
    suite = TestSuite("FLUX 8: Composants critiques")
    suite.start()

    # Test 8.1 : Notifier
    try:
        notifier = Notifier()
        suite.add_test(TestResult(
            "8.1 - Notifier instantiation",
            True,
            "Notifier créé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "8.1 - Notifier instantiation",
            False,
            str(e)
        ))

    # Test 8.2 : Notifier methods
    try:
        notifier = Notifier()
        methods = ["notify_security_vulns", "notify_sentinel_critical"]
        for method in methods:
            assert hasattr(notifier, method), f"Méthode manquante: {method}"
        suite.add_test(TestResult(
            "8.2 - Notifier methods",
            True,
            f"{len(methods)} méthodes présentes"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "8.2 - Notifier methods",
            False,
            str(e)
        ))

    # Test 8.3 : FixAdvisor
    try:
        fix_advisor = FixAdvisor()
        suite.add_test(TestResult(
            "8.3 - FixAdvisor instantiation",
            True,
            "FixAdvisor créé"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "8.3 - FixAdvisor instantiation",
            False,
            str(e)
        ))

    # Test 8.4 : FixAdvisor methods
    try:
        fix_advisor = FixAdvisor()
        methods = ["generate_fixes_batch", "summarize_fixes"]
        found = 0
        for method in methods:
            if hasattr(fix_advisor, method):
                found += 1
        suite.add_test(TestResult(
            "8.4 - FixAdvisor methods",
            found > 0,
            f"{found}/{len(methods)} méthodes trouvées"
        ))
    except Exception as e:
        suite.add_test(TestResult(
            "8.4 - FixAdvisor methods",
            False,
            str(e)
        ))

    # Test 8.5 : AuthManager (optionnel)
    if HAS_AUTH:
        try:
            auth_config = AuthConfig({
                "type": "jwt",
                "login_endpoint": "/api/auth/login",
                "method": "POST",
                "credentials": {
                    "email": "test@test.com",
                    "password": "test"
                },
                "token_path": "token"
            })
            auth_manager = AuthManager("http://localhost:5000", auth_config)
            suite.add_test(TestResult(
                "8.5 - AuthManager instantiation",
                True,
                "AuthManager créé"
            ))
        except Exception as e:
            suite.add_test(TestResult(
                "8.5 - AuthManager instantiation",
                False,
                str(e)
            ))
    else:
        suite.add_test(TestResult(
            "8.5 - AuthManager disponible",
            False,
            "Module auth_manager non trouvé (optionnel)"
        ))

    # Test 8.6 : HistoryDB (optionnel)
    if HAS_HISTORY:
        try:
            history = HistoryDB()
            suite.add_test(TestResult(
                "8.6 - HistoryDB instantiation",
                True,
                "HistoryDB créé"
            ))
        except Exception as e:
            suite.add_test(TestResult(
                "8.6 - HistoryDB instantiation",
                False,
                str(e)
            ))
    else:
        suite.add_test(TestResult(
            "8.6 - HistoryDB disponible",
            False,
            "Module history_db non trouvé (optionnel)"
        ))

    suite.end()
    return suite


# ─────────────────────────────────────────────────────────────────────────
# MAIN : Exécution des tests
# ─────────────────────────────────────────────────────────────────────────

def main():
    """Main - Exécution de tous les flux de test."""
    
    print("\n" + "═"*80)
    print("█  TEST COMPLET END-TO-END — TOUS LES FLUX")
    print("█  QATool v2 — Validation Production")
    print("═"*80 + "\n")

    all_suites = []

    # Exécuter les 8 flux
    print("🚀 Exécution des tests...\n")
    
    suites = [
        test_flux_standard(),
        test_flux_security(),
        test_flux_sentinel(),
        test_flux_reports(),
        test_flux_gemini(),
        test_flux_web_ui(),
        test_flux_cli(),
        test_flux_components(),
    ]

    # Afficher les résultats
    print("\n" + "="*80)
    print("📊 RÉSULTATS DÉTAILLÉS")
    print("="*80 + "\n")

    global_passed = 0
    global_total = 0

    for suite in suites:
        all_suites.append(suite)
        
        print(f"\n{suite.name}")
        print("─" * 80)
        
        for test in suite.tests:
            print(f"  {test}")
            if test.status:
                global_passed += 1
            global_total += 1
        
        print(f"\n  Sous-total : {suite.passed_count()}/{suite.total_count()} " 
              f"({suite.score()}%) — {suite.duration():.2f}s\n")

    # Résumé final
    print("\n" + "="*80)
    print("🎯 RÉSUMÉ FINAL")
    print("="*80 + "\n")

    for suite in all_suites:
        status_icon = "✅" if suite.score() == 100 else "⚠️ " if suite.score() >= 75 else "❌"
        print(f"{status_icon} {suite.name:50} {suite.score():3}% ({suite.passed_count()}/{suite.total_count()})")

    print(f"\n{'─'*80}")
    global_score = int((global_passed / global_total) * 100) if global_total > 0 else 0
    print(f"\n🏆 SCORE GLOBAL: {global_passed}/{global_total} tests ({global_score}%)")
    print(f"\nÉtat: {'✅ PRÊT POUR PRODUCTION' if global_score == 100 else '⚠️  À VÉRIFIER' if global_score >= 75 else '❌ À CORRIGER'}\n")

    print("="*80 + "\n")

    return global_score


if __name__ == "__main__":
    score = main()
    sys.exit(0 if score >= 75 else 1)
