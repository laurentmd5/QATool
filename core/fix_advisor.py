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
2. Proposer un code corrigé pour la fonction concernée — UNIQUEMENT dans le framework spécifié
3. Expliquer le problème ET la solution
4. Inclure les meilleures pratiques de sécurité

Format de réponse STRICT (JSON uniquement, sans markdown):
{
  "fix_id": "FIX-A01-001",
  "vulnerability_type": "Broken Access Control",
  "severity": "CRITICAL",
  "endpoint": "/admin",
  "root_cause": "Pas de vérification de rôle utilisateur",
  "affected_code": "Code vulnérable ici",
  "fixed_code": "Code sécurisé ici",
  "explanation": "Explication détaillée de la correction",
  "test_case": "Comment tester la correction",
  "references": ["OWASP A01:2021", "Best Practices"]
}

RÈGLE ABSOLUE : Génère du code UNIQUEMENT dans le framework spécifié.
- Si framework = fastapi  → Utilise SlowAPI, python-jose, Pydantic validators
- Si framework = flask    → Utilise Flask-Limiter, flask_jwt_extended, @login_required
- Si framework = django   → Utilise django-ratelimit, djangorestframework, @permission_classes
- Si framework = generic  → Patterns REST agnostiques, pseudocode

Ne JAMAIS mélanger les patterns de frameworks différents.
Inclus les imports manquants.
Sois pragmatique: génère des solutions réalistes et directement applicables."""


class FixAdvisor:
    """Génère des recommendations de correction pour les vulnérabilités."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self._client = None
        self.model_name = "gemini-3-flash-preview"

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def _get_client(self):
        if not self._client:
            try:
                from google import genai
                self._client = genai.Client(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "Module 'google-genai' manquant.\n"
                    "Installez-le avec : pip install google-genai"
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

        # Templates d'exemples par framework
        FRAMEWORK_EXAMPLES = {
            "fastapi": """
Exemple pattern FastAPI correct pour rate limiting :
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    limiter = Limiter(key_func=get_remote_address)
    @app.get("/login")
    @limiter.limit("5/minute")
    async def login(request: Request): ...

Exemple JWT FastAPI (python-jose) :
    from jose import jwt, JWTError
    algorithms=["HS256"]  # Toujours spécifier l'algorithme !""",

            "flask": """
Exemple pattern Flask correct pour rate limiting :
    from flask_limiter import Limiter
    limiter = Limiter(app, key_func=get_remote_address)
    @app.route('/login', methods=['POST'])
    @limiter.limit("5 per minute")
    def login(): ...

Exemple JWT Flask (flask_jwt_extended) :
    from flask_jwt_extended import jwt_required, get_jwt_identity""",

            "django": """
Exemple pattern Django correct pour rate limiting :
    from django_ratelimit.decorators import ratelimit
    @ratelimit(key='ip', rate='5/m', block=True)
    def login(request): ...

Exemple auth Django REST Framework :
    from rest_framework.permissions import IsAuthenticated
    permission_classes = [IsAuthenticated]""",

            "generic": "Utilise des patterns REST agnostiques avec pseudocode clair.",
        }
        fw_example = FRAMEWORK_EXAMPLES.get(app_framework, FRAMEWORK_EXAMPLES["generic"])

        user_prompt = f"""
Analyser cette vulnérabilité et générer une correction:

Framework CIBLE : {app_framework.upper()}
Application : {app_description or f'API {app_framework}'}
Endpoint : {vuln.get('endpoint', '?')}
Vulnérabilité : {vuln.get('name', vuln.get('description', ''))}
Sévérité : {vuln.get('severity', '?')}
Message : {vuln.get('message', '')}
Détails : {vuln.get('vuln_details', '')}

IMPORTANT : Génère du code UNIQUEMENT en {app_framework.upper()}.
Ne pas utiliser Flask si le framework est FastAPI.
Ne pas utiliser Django si le framework est Flask.

Patterns de référence pour {app_framework} :
{fw_example}

Génère le JSON de fix sous le format spécifié.
"""
        full_prompt = f"{FIX_SYSTEM_PROMPT}\n\n{user_prompt}"

        try:
            response = client.models.generate_content(
                model=self.model_name,
                contents=full_prompt
            )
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
