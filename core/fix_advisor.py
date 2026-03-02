"""
core/fix_advisor.py
Conseiller de corrections — Utilise Gemini pour générer les fixes de code.
Analyse les vulnérabilités et propose des patches de remédiation.
"""

import os
import json
from typing import Optional, Dict, List


FIX_SYSTEM_PROMPT = """Tu es un expert en sécurité applicative et en remédiation de code.
Tu dois analyser les vulnérabilités détectées et générer des patches de correction concrèts et sûrs.

Quand tu reçois une vulnérabilité (endpoint, type, description, payload), tu dois:
1. Identifier la cause racine (validation absente, injection, auth cassée, etc.)
2. Proposer un code corrigé pour la fonction concernée (Flask, Django)
3. Expliquer le problème ET la solution
4. Inclure les meilleures pratiques de sécurité

Format de réponse STRICT (JSON uniquement, sans markdown):
{
  "fix_id": "FIX-A01-001",
  "vulnerability_type": "Broken Access Control",
  "severity": "CRITICAL",
  "endpoint": "/admin",
  "root_cause": "Pas de vérification de rôle utilisateur",
  "affected_code": '''
    @app.route('/admin')
    def admin_panel():
        return render_template('admin.html')  # ❌ Pas d'authentification
  ''',
  "fixed_code": '''
    from flask import session, abort
    from functools import wraps
    
    def admin_required(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not session.get('user_id') or session.get('role') != 'admin':
                abort(403)  # Forbidden
            return f(*args, **kwargs)
        return wrapper
    
    @app.route('/admin')
    @admin_required
    def admin_panel():
        return render_template('admin.html')  # ✅ Protégé
  ''',
  "explanation": "Ajouter un décorateur pour vérifier [description détaillée]",
  "test_case": "Tenter d'accéder à /admin sans token admin — doit retourner 403",
  "references": ["OWASP A01:2021", "Flask Security Best Practices"]
}

Sois pragmatique: génère des solutions réalistes et directement applicables.
Pour les injections SQL: utiliser des paramètres bindés.
Pour l'auth: utiliser JWT tokens ou sessions securisées.
Pour les accès: implémenter RBAC/ABAC.
Pour les données sensibles: chiffrement + validation stricte.

Respecte les patterns du framework (Flask @app.route, Django django.http, etc).
Inclus les imports manquants.
"""


class FixAdvisor:
    """Génère des recommendations de correction pour les vulnérabilités."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self._client = None
        self.model_name = "gemini-2.0-flash"

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def _get_client(self):
        if not self._client:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._client = genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=FIX_SYSTEM_PROMPT
                )
            except ImportError:
                raise ImportError(
                    "Module 'google-generativeai' manquant.\n"
                    "Installez-le avec : pip install google-generativeai"
                )
        return self._client

    def generate_fix(self, vuln: dict, app_framework: str = "flask",
                     app_description: str = "") -> dict:
        """
        Génère une correction pour une vulnérabilité.
        
        Args:
            vuln: dict avec {
                "check_id": "A01-001",
                "name": "Nom de la vuln",
                "severity": "CRITICAL",
                "endpoint": "/admin",
                "description": "Description de la vuln",
                "message": "Message d'erreur",
                "vuln_details": "Payload testée"
            }
            app_framework: "flask", "django", "fastapi"
            app_description: Description de l'application pour le contexte
            
        Returns:
            dict: {
                "fix_id": "FIX-A01-001",
                "vulnerability_type": "...",
                "severity": "...",
                "endpoint": "...",
                "root_cause": "...",
                "affected_code": "...",
                "fixed_code": "...",
                "explanation": "...",
                "test_case": "...",
                "references": [...]
            }
        """
        if not self.is_configured():
            raise ValueError(
                "Clé API Gemini non configurée.\n"
                "Définissez GEMINI_API_KEY ou entrez la clé dans l'interface."
            )

        client = self._get_client()

        prompt = f"""
Analyser cette vulnérabilité et générer une correction:

Framework: {app_framework}
Application: {app_description}
Endpoint: {vuln.get('endpoint', '?')}
Vulnérabilité: {vuln.get('name', vuln.get('description', ''))}
Sévérité: {vuln.get('severity', '?')}
Message: {vuln.get('message', '')}
Détails: {vuln.get('vuln_details', '')}

Génère le JSON de fix sous le format spécifié.
"""

        try:
            response = client.generate_content(prompt)
            text = response.text.strip()

            # Parser la réponse JSON
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:].lstrip()
                text = text.rstrip("```")

            fix_data = json.loads(text)
            return fix_data

        except json.JSONDecodeError as e:
            return {
                "fix_id": f"FIX-{vuln.get('check_id', 'UNKNOWN')}",
                "vulnerability_type": vuln.get("name", "Unknown"),
                "severity": vuln.get("severity", "UNKNOWN"),
                "endpoint": vuln.get("endpoint", "?"),
                "error": f"JSON parse error: {str(e)}",
                "raw_response": text
            }
        except Exception as e:
            return {
                "fix_id": f"FIX-{vuln.get('check_id', 'UNKNOWN')}",
                "vulnerability_type": vuln.get("name", "Unknown"),
                "severity": vuln.get("severity", "UNKNOWN"),
                "endpoint": vuln.get("endpoint", "?"),
                "error": f"Generation error: {str(e)}"
            }

    def generate_fixes_batch(self, vulns: list, app_framework: str = "flask",
                            app_description: str = "", max_fixes: int = 10) -> List[dict]:
        """
        Génère des corrections pour un batch de vulnérabilités.
        Limité à max_fixes pour éviter les surcharges de tokens.
        """
        # Filtrer les vulnérabilités par sévérité
        # Priorité: CRITICAL > HIGH > MEDIUM
        severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}

        sorted_vulns = sorted(
            vulns,
            key=lambda v: severity_order.get(v.get("severity", "LOW"), 999)
        )[:max_fixes]

        fixes = []
        for vuln in sorted_vulns:
            fix = self.generate_fix(vuln, app_framework, app_description)
            fixes.append(fix)

        return fixes

    def summarize_fixes(self, fixes: list) -> dict:
        """
        Crée un résumé des corrections générées.
        """
        critical = [f for f in fixes if f.get("severity") == "CRITICAL"]
        high = [f for f in fixes if f.get("severity") == "HIGH"]
        medium = [f for f in fixes if f.get("severity") == "MEDIUM"]
        errors = [f for f in fixes if "error" in f]

        return {
            "total": len(fixes),
            "critical": len(critical),
            "high": len(high),
            "medium": len(medium),
            "errors": len(errors),
            "by_endpoint": self._group_by_endpoint(fixes),
            "by_type": self._group_by_type(fixes),
            "quick_wins": self._extract_quick_wins(fixes[:5])
        }

    def _group_by_endpoint(self, fixes: list) -> dict:
        """Groupe les fixes par endpoint."""
        grouped = {}
        for fix in fixes:
            ep = fix.get("endpoint", "unknown")
            if ep not in grouped:
                grouped[ep] = []
            grouped[ep].append({
                "type": fix.get("vulnerability_type", "?"),
                "severity": fix.get("severity", "?")
            })
        return grouped

    def _group_by_type(self, fixes: list) -> dict:
        """Groupe les fixes par type de vulnérabilité."""
        grouped = {}
        for fix in fixes:
            vtype = fix.get("vulnerability_type", "Unknown")
            if vtype not in grouped:
                grouped[vtype] = 0
            grouped[vtype] += 1
        return grouped

    def _extract_quick_wins(self, fixes: list) -> list:
        """Extrait les fixes rapides à implémenter (<=5 lignes de code)."""
        quick = []
        for fix in fixes:
            code = fix.get("fixed_code", "")
            lines = len(code.strip().split("\n"))
            if lines <= 10 and fix.get("severity") in ("CRITICAL", "HIGH"):
                quick.append({
                    "endpoint": fix.get("endpoint", "?"),
                    "type": fix.get("vulnerability_type", "?"),
                    "explanation": fix.get("explanation", "")[:100]
                })
        return quick[:3]
