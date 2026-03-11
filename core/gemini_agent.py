"""
core/gemini_agent.py
Agent IA utilisant Gemini pour interpréter les scénarios de test en langage naturel
et générer des actions de test exécutables.
"""

import json
import os
from typing import Optional


SYSTEM_PROMPT = """Tu es un expert en tests QA pour applications web Python (Flask, Django).
Ton rôle est d'interpréter des scénarios de test décrits en langage naturel (français ou anglais)
et de les convertir en actions de test HTTP concrètes et exécutables.

Quand tu reçois un scénario, tu dois générer une liste d'actions JSON structurées.

Les actions disponibles sont :
- GET_REQUEST : Effectuer une requête HTTP GET
- POST_REQUEST : Effectuer une requête HTTP POST avec des données
- PUT_REQUEST : Effectuer une requête HTTP PUT
- DELETE_REQUEST : Effectuer une requête HTTP DELETE
- CHECK_STATUS : Vérifier le code de statut HTTP
- CHECK_CONTENT : Vérifier que la réponse contient un texte
- CHECK_JSON_KEY : Vérifier qu'une clé JSON existe dans la réponse
- CHECK_HEADER : Vérifier un header HTTP
- CHECK_REDIRECT : Vérifier qu'une redirection se produit
- ASSERT_NOT_CONTAINS : Vérifier que la réponse ne contient PAS un texte
- LOAD_TEST : Test de charge — envoyer N requêtes concurrentes pour tester la performance

Format de réponse STRICT (JSON uniquement, sans markdown) :
{
  "scenario_title": "Titre du scénario",
  "description": "Description brève",
  "steps": [
    {
      "step": 1,
      "action": "GET_REQUEST",
      "endpoint": "/",
      "description": "Accéder à la page d'accueil",
      "expected": "Page d'accueil accessible"
    },
    {
      "step": 2,
      "action": "CHECK_STATUS",
      "expected_status": 200,
      "description": "Vérifier code HTTP 200"
    }
  ]
}

Pour POST/PUT, inclure un champ "data" avec les données à envoyer.
Pour CHECK_CONTENT, inclure un champ "text" avec le texte à rechercher.
Pour CHECK_JSON_KEY, inclure un champ "key" avec la clé à vérifier.
Pour CHECK_HEADER, inclure les champs "header_name" et "header_value".
Pour LOAD_TEST, inclure les champs :
  - "endpoint": L'endpoint à tester
  - "method": GET, POST, etc. (défaut: GET)
  - "concurrent_users": Nombre d'utilisateurs concurrents (défaut: 10, max: 100)
  - "total_requests": Nombre total de requêtes (défaut: 50)
  - "data": Données facultatives pour POST/PUT
  - "thresholds": Seuils optionnels {"max_error_rate": 5.0, "max_p95_ms": 1000}

Sois précis, pratique et génère des tests complets qui couvrent les cas nominaux et d'erreur."""


class GeminiAgent:
    """Agent IA basé sur Gemini 3 pour la génération de tests."""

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

    def generate_test_plan(self, scenario: str, base_url: str) -> dict:
        """
        Interprète un scénario en langage naturel et génère un plan de test.
        
        Args:
            scenario: Description en langage naturel du test souhaité
            base_url: URL de base de l'application cible
            
        Returns:
            dict: Plan de test structuré avec les étapes à exécuter
        """
        if not self.is_configured():
            raise ValueError(
                "Clé API Gemini non configurée.\n"
                "Définissez GEMINI_API_KEY ou entrez la clé dans l'interface."
            )

        user_prompt = f"""Application cible : {base_url}
        
Scénario de test à automatiser :
{scenario}

Génère un plan de test JSON complet pour tester ce scénario sur cette application.
Utilise uniquement les actions disponibles décrites dans tes instructions.
Assure-toi que les endpoints sont relatifs (commençant par/)."""

        full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"
        client = self._get_client()
        response = client.models.generate_content(
            model=self.model_name,
            contents=full_prompt
        )
        raw_text = response.text.strip()

        # Nettoyer la réponse si elle contient du markdown
        if raw_text.startswith("```"):
            lines = raw_text.split("\n")
            raw_text = "\n".join(lines[1:-1])

        try:
            test_plan = json.loads(raw_text)
        except json.JSONDecodeError as e:
            # Tentative de récupération partielle
            raise ValueError(
                f"Gemini n'a pas retourné un JSON valide.\n"
                f"Réponse brute : {raw_text[:200]}...\n"
                f"Erreur : {e}"
            )

        return test_plan

    def analyze_results(self, test_plan: dict, results: list) -> str:
        """
        Analyse les résultats de tests et génère un rapport en langage naturel.
        
        Args:
            test_plan: Plan de test original
            results: Liste des résultats d'exécution
            
        Returns:
            str: Rapport d'analyse en français
        """
        if not self.is_configured():
            return self._generate_basic_report(results)

        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        errors = sum(1 for r in results if r.get("status") == "ERROR")

        prompt = f"""Analyse ces résultats de tests QA et génère un rapport concis en français.

Scénario : {test_plan.get('scenario_title', 'Test')}
Total étapes : {len(results)}
Réussies : {passed}
Échouées : {failed}
Erreurs : {errors}

Détails des échecs :
{json.dumps([r for r in results if r.get('status') != 'PASS'], indent=2, ensure_ascii=False)}

Génère un rapport de 3-4 phrases maximum avec :
1. Résumé du résultat global
2. Points critiques à corriger (si applicable)
3. Recommandations"""

        try:
            full_prompt = f"""Tu es un expert en analyse de tests QA. Analyse ces résultats et génère un rapport concis en français (3-4 phrases max).

{prompt}"""
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=full_prompt
            )
            return response.text.strip()
        except Exception:
            return self._generate_basic_report(results)

    def _generate_basic_report(self, results: list) -> str:
        passed = sum(1 for r in results if r.get("status") == "PASS")
        total = len(results)
        rate = (passed / total * 100) if total > 0 else 0
        return (
            f"Tests terminés : {passed}/{total} réussis ({rate:.0f}%).\n"
            f"{'✅ Tous les tests passent.' if passed == total else '⚠️ Des tests ont échoué, vérifiez les détails.'}"
        )

    def enrich_openapi_plan(self, plan: dict, base_url: str) -> dict:
        """
        Enrichit un plan de test généré par OpenAPIParser avec des cas d'erreur
        intelligents, tests d'authentification et vérifications pertinentes.
        
        IMPORTANT: Chaque étape doit être AUTONOME et COMPLÈTE (pas de REQUEST orpheline
        suivie d'une CHECK_STATUS séparée). Les vérifications doivent être intégrées
        dans chaque step de requête via les champs expected_status et expected_type.
        
        Utilisé optionnellement après OpenAPIParser.generate_test_plan() pour
        générer des tests plus complets au-delà du simple happy path.
        
        Args:
            plan: Plan généré par OpenAPIParser.generate_test_plan()
            base_url: URL de l'application cible
            
        Returns:
            dict: Plan enrichi avec étapes supplémentaires (même format)
        """
        if not self.is_configured():
            return plan
        
        prompt = f"""Tu es un expert en tests QA pour API REST.

Voici un plan de test généré depuis une spec OpenAPI pour {base_url}:
{json.dumps(plan, indent=2, ensure_ascii=False)[:2000]}

🚨 RÈGLE CRITIQUE — Chaque étape doit être AUTONOME ET COMPLÈTE :

❌ NE JAMAIS générer deux étapes séparées :
  - Step N: REQUEST (GET, POST, etc.)
  - Step N+1: CHECK_STATUS (vérifier le code HTTP)

✅ TOUJOURS générer des étapes autonomes avec vérifications INTÉGRÉES :
  {{
    "step": N,
    "action": "GET_REQUEST",
    "endpoint": "/api/v1/users",
    "expected_status": 200,
    "expected_type": "array",
    "description": "List all users — GET /api/v1/users → expect 200 + array"
  }}

📋 Pour chaque endpoint, enrichis avec 1-2 étapes supplémentaires :

1. CAS D'ERREUR avec données invalides (attendu: 400) :
   {{
    "step": X,
    "action": "POST_REQUEST",
    "endpoint": "/api/v1/users",
    "body": {{"email": "invalid-email", "password": "short"}},
    "expected_status": 400,
    "description": "Create user with invalid data — expect 400 (validation error)"
   }}

2. TEST D'AUTHENTIFICATION (si endpoint protégé, attendu: 401) :
   {{
    "step": Y,
    "action": "GET_REQUEST",
    "endpoint": "/api/v1/profile",
    "skip_auth": true,
    "expected_status": 401,
    "description": "Access protected endpoint without auth — expect 401"
   }}

3. MODIFICATIONS avec PATCH (si applicable) :
   {{
    "step": Z,
    "action": "PATCH_REQUEST",
    "endpoint": "/api/v1/users/1",
    "body": {{"status": "inactive"}},
    "expected_status": 200,
    "description": "Update user status via PATCH — expect 200"
   }}

Règles STRICTES :
- Utilise UNIQUEMENT les actions: GET_REQUEST, POST_REQUEST, PUT_REQUEST, DELETE_REQUEST, PATCH_REQUEST
- CHAQUE requête doit avoir expected_status (int: 200, 201, 400, 401, 404, 500, etc.)
- Si réponse tableau: ajoute "expected_type": "array"
- Si réponse JSON object: ajoute "expected_type": "object"
- NE CRÉE JAMAIS de steps CHECK_STATUS, CHECK_JSON, CHECK_JSON_ARRAY orphelines
- Incrémente les numéros 'step' correctement (partir du dernier step du plan)
- CONSERVE EXACTEMENT le même format JSON
- NE MODIFIE PAS source, spec_info, scenario_title
- Retourne du JSON valide uniquement, sans markdown"""

        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            raw_text = response.text.strip()
            
            # Nettoyer si markdown
            if raw_text.startswith("```"):
                lines = raw_text.split("\n")
                raw_text = "\n".join(lines[1:-1])
            
            enriched_plan = json.loads(raw_text)
            
            if "steps" not in enriched_plan:
                enriched_plan["steps"] = plan.get("steps", [])
            
            enriched_plan["source"] = plan.get("source", "openapi")
            enriched_plan["spec_info"] = plan.get("spec_info", {})
            
            return enriched_plan
            
        except (json.JSONDecodeError, Exception) as e:
            return plan