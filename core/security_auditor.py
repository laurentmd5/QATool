"""
core/security_auditor.py
Module d'audit de sécurité automatisé — OWASP Top 10 pour Flask/Django.
Utilise Gemini pour générer des payloads ciblés et intelligents.
"""

import os
import json
import time
import requests
from typing import Optional, Callable


SECURITY_SYSTEM_PROMPT = """Tu es un expert en sécurité applicative (pentest web) spécialisé sur les APIs Python (Flask, Django).
Tu dois générer des plans de test de sécurité basés sur l'OWASP Top 10.

Génère uniquement du JSON valide, sans markdown ni backticks.

Format de réponse :
{
  "audit_title": "Audit de sécurité — [nom app]",
  "target": "[url]",
  "owasp_checks": [
    {
      "id": "A01",
      "category": "Broken Access Control",
      "checks": [
        {
          "check_id": "A01-001",
          "name": "Accès sans authentification aux routes protégées",
          "severity": "CRITICAL",
          "action": "GET_REQUEST",
          "endpoint": "/admin",
          "expected_blocked": true,
          "expected_status": [401, 403, 404],
          "description": "Vérifie que /admin est inaccessible sans token"
        }
      ]
    }
  ]
}

Severity valeurs : CRITICAL, HIGH, MEDIUM, LOW, INFO
Génère des checks réalistes et non destructifs (pas de DELETE sur données critiques).
Couvre au minimum : A01 (Access Control), A02 (Crypto), A03 (Injection), A05 (Misconfig), A06 (Vulnerable Components), A07 (Auth Failures).
Pour les injections SQL, utilise des payloads basiques et non destructifs comme: 1 OR 1=1, ' OR '1'='1, admin'--
Pour les tests d'auth, teste des tokens invalides, expirés, ou absents."""


SEVERITY_SCORE = {"CRITICAL": 10, "HIGH": 7, "MEDIUM": 4, "LOW": 2, "INFO": 0}


class SecurityCheck:
    def __init__(self, check_def: dict):
        self.check_id = check_def.get("check_id", "")
        self.name = check_def.get("name", "")
        self.severity = check_def.get("severity", "MEDIUM")
        self.action = check_def.get("action", "GET_REQUEST")
        self.endpoint = check_def.get("endpoint", "/")
        self.expected_blocked = check_def.get("expected_blocked", False)
        self.expected_status = check_def.get("expected_status", [200])
        self.description = check_def.get("description", "")
        self.data = check_def.get("data", None)
        self.headers = check_def.get("headers", {})
        self.params = check_def.get("params", {})

        # Résultat
        self.status = "PENDING"    # PASS | FAIL | VULN | ERROR
        self.actual_status = None
        self.message = ""
        self.duration_ms = 0
        self.vuln_details = ""

    def to_dict(self) -> dict:
        return {
            "check_id": self.check_id,
            "name": self.name,
            "severity": self.severity,
            "action": self.action,
            "endpoint": self.endpoint,
            "expected_blocked": self.expected_blocked,
            "status": self.status,
            "actual_status": self.actual_status,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "vuln_details": self.vuln_details,
            "description": self.description,
        }


class SecurityAuditor:
    """Effectue un audit de sécurité OWASP sur une application web."""

    def __init__(self, base_url: str, api_key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "QA-Gemini-Security-Audit/1.0",
        })
        self._audit_plan = None

    def generate_audit_plan(self, app_description: str = "") -> dict:
        """Génère un plan d'audit de sécurité via Gemini."""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                system_instruction=SECURITY_SYSTEM_PROMPT,
            )
        except ImportError:
            raise ImportError("Installez google-generativeai: pip install google-generativeai")

        prompt = f"""Application cible : {self.base_url}
Description : {app_description or 'Application web Python (Flask/Django)'}

Génère un plan d'audit de sécurité OWASP complet et ciblé pour cette application.
Inclus des checks pour les vulnérabilités les plus fréquentes sur les APIs Python.
Les endpoints de test doivent être réalistes pour une app web standard.
Minimum 15 checks, maximum 30."""

        response = model.generate_content(prompt)
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = "\n".join(raw.split("\n")[1:-1])

        plan = json.loads(raw)
        self._audit_plan = plan
        return plan

    def run_audit(self, audit_plan: dict,
                  progress_callback: Optional[Callable] = None) -> list:
        """
        Exécute tous les checks de sécurité.
        Retourne la liste des résultats.
        """
        results = []
        all_checks = []

        for category in audit_plan.get("owasp_checks", []):
            for check_def in category.get("checks", []):
                check_def["_category"] = category.get("category", "")
                check_def["_owasp_id"] = category.get("id", "")
                all_checks.append(check_def)

        total = len(all_checks)
        for i, check_def in enumerate(all_checks):
            check = SecurityCheck(check_def)
            self._run_check(check)
            result = check.to_dict()
            result["category"] = check_def.get("_category", "")
            result["owasp_id"] = check_def.get("_owasp_id", "")
            results.append(result)

            if progress_callback:
                progress_callback(result, i + 1, total)

            time.sleep(0.15)  # Rate limiting respectueux

        return results

    def _run_check(self, check: SecurityCheck):
        """Exécute un check de sécurité individuel."""
        start = time.time()
        url = self._build_url(check.endpoint, check.params)

        try:
            resp = self._make_request(check, url)
            check.actual_status = resp.status_code
            check.duration_ms = int((time.time() - start) * 1000)
            self._evaluate_result(check, resp)
        except requests.exceptions.ConnectionError:
            check.status = "ERROR"
            check.message = "Connexion impossible"
            check.duration_ms = int((time.time() - start) * 1000)
        except requests.exceptions.Timeout:
            check.status = "ERROR"
            check.message = "Timeout"
            check.duration_ms = int((time.time() - start) * 1000)
        except Exception as e:
            check.status = "ERROR"
            check.message = str(e)[:100]
            check.duration_ms = int((time.time() - start) * 1000)

    def _make_request(self, check: SecurityCheck, url: str) -> requests.Response:
        kwargs = {
            "timeout": 8,
            "verify": False,
            "allow_redirects": False,
        }
        headers = dict(check.headers)

        if check.action in ("POST_REQUEST", "PUT_REQUEST") and check.data:
            kwargs["json"] = check.data

        method = {
            "GET_REQUEST": "GET",
            "POST_REQUEST": "POST",
            "PUT_REQUEST": "PUT",
            "DELETE_REQUEST": "DELETE",
        }.get(check.action, "GET")

        return self.session.request(method, url, headers=headers, **kwargs)

    def _evaluate_result(self, check: SecurityCheck, resp: requests.Response):
        """Évalue si le check révèle une vulnérabilité."""
        status = resp.status_code
        body = resp.text.lower()

        if check.expected_blocked:
            # On s'attend à être bloqué — si on passe, c'est une vulnérabilité
            if status in check.expected_status:
                check.status = "PASS"
                check.message = f"Correctement bloqué (HTTP {status})"
            elif status == 200:
                check.status = "VULN"
                check.message = f"⚠ ACCÈS NON AUTORISÉ ! HTTP {status} — la ressource est exposée"
                check.vuln_details = self._extract_snippet(resp.text)
            elif status in (301, 302):
                check.status = "VULN"
                check.message = f"Redirection vers une page accessible (HTTP {status})"
            else:
                check.status = "PASS"
                check.message = f"Accès bloqué avec HTTP {status}"
        else:
            # Check de présence d'informations sensibles ou d'injections
            if status in check.expected_status:
                check.status = "PASS"
                check.message = f"Comportement normal (HTTP {status})"
            else:
                # Analyser le contenu pour des signaux de vulnérabilité
                vuln_signals = self._detect_vuln_signals(body, status)
                if vuln_signals:
                    check.status = "VULN"
                    check.message = f"Signal de vulnérabilité détecté (HTTP {status})"
                    check.vuln_details = vuln_signals
                else:
                    check.status = "PASS"
                    check.message = f"HTTP {status} (comportement attendu différent: {check.expected_status})"

        # Checks spéciaux sur les headers
        self._check_security_headers(check, resp)

    def _detect_vuln_signals(self, body: str, status: int) -> str:
        """Détecte des signaux de vulnérabilité dans le corps de la réponse."""
        signals = []

        # Exposition d'erreurs de stack trace
        if any(s in body for s in ["traceback", "exception", "syntaxerror", "importerror"]):
            signals.append("Stack trace Python exposée dans la réponse")

        # Exposition d'informations de base de données
        if any(s in body for s in ["sqlite", "mysql", "postgresql", "operationalerror", "sqlalchemy"]):
            signals.append("Informations de base de données exposées")

        # Réponse SQL injection réussie
        if any(s in body for s in ["syntax error", "sql", "mysql_fetch", "ora-"]):
            signals.append("Possible réponse à injection SQL")

        # Credentials exposés
        if any(s in body for s in ["password", "secret_key", "api_key", "token"]) and status == 200:
            signals.append("Informations sensibles potentiellement exposées")

        # Debug mode actif
        if "werkzeug" in body or "debugger" in body:
            signals.append("Mode DEBUG actif en production (Werkzeug debugger exposé)")

        return " | ".join(signals)

    def _check_security_headers(self, check: SecurityCheck, resp: requests.Response):
        """Vérifie les headers de sécurité obligatoires."""
        if check.check_id.startswith("A05") or "header" in check.name.lower():
            missing = []
            important_headers = {
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": None,
                "Strict-Transport-Security": None,
            }
            for header, expected in important_headers.items():
                if header not in resp.headers:
                    missing.append(header)

            if missing and check.status == "PASS":
                check.message += f" | ⚠ Headers manquants: {', '.join(missing)}"

    def _build_url(self, endpoint: str, params: dict = None) -> str:
        if endpoint.startswith("http"):
            return endpoint
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if params:
            from urllib.parse import urlencode
            url += "?" + urlencode(params)
        return url

    def _extract_snippet(self, body: str, max_len: int = 200) -> str:
        return body[:max_len].replace("\n", " ").strip() + ("..." if len(body) > max_len else "")

    def calculate_score(self, results: list) -> dict:
        """Calcule le score de sécurité global (0-100)."""
        if not results:
            return {"score": 100, "grade": "A", "risk_level": "MINIMAL"}

        total_possible = sum(SEVERITY_SCORE.get(r.get("severity", "LOW"), 2) for r in results)
        vuln_penalty = sum(
            SEVERITY_SCORE.get(r.get("severity", "LOW"), 2)
            for r in results if r.get("status") == "VULN"
        )

        if total_possible == 0:
            score = 100
        else:
            score = max(0, int(100 - (vuln_penalty / total_possible) * 100))

        if score >= 90:
            grade, risk = "A", "MINIMAL"
        elif score >= 75:
            grade, risk = "B", "FAIBLE"
        elif score >= 60:
            grade, risk = "C", "MODÉRÉ"
        elif score >= 40:
            grade, risk = "D", "ÉLEVÉ"
        else:
            grade, risk = "F", "CRITIQUE"

        vulns_by_severity = {}
        for r in results:
            if r.get("status") == "VULN":
                sev = r.get("severity", "MEDIUM")
                vulns_by_severity[sev] = vulns_by_severity.get(sev, 0) + 1

        return {
            "score": score,
            "grade": grade,
            "risk_level": risk,
            "total_checks": len(results),
            "vulnerabilities": sum(1 for r in results if r.get("status") == "VULN"),
            "passed": sum(1 for r in results if r.get("status") == "PASS"),
            "errors": sum(1 for r in results if r.get("status") == "ERROR"),
            "by_severity": vulns_by_severity,
        }