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
        
        Utilisé optionnellement après OpenAPIParser.generate_test_plan() pour
        générer des tests plus complets au-delà du simple happy path.
        
        Args:
            plan: Plan généré par OpenAPIParser.generate_test_plan()
            base_url: URL de l'application cible
            
        Returns:
            dict: Plan enrichi avec étapes supplémentaires (même format)
        """
        if not self.is_configured():
            # Si pas d'API key, retourner le plan tel quel
            return plan
        
        prompt = f"""Tu es un expert en tests QA. 
        
Voici un plan de test généré automatiquement depuis une spec OpenAPI pour l'API {base_url}.
Le plan est très basique (happy path seulement).

Plan actuel :
{json.dumps(plan, indent=2, ensure_ascii=False)[:2000]}

ENRICHIS ce plan en ajoutant, pour 3-4 groupes d'endpoints:
1. UN test avec une valeur invalide (400 attendu) — ex: email mal formé, nombre négatif
2. UN test d'authentification manquante (401 attendu) — si l'endpoint est protégé
3. UNE vérification de contenu pertinente sur la réponse — structure JSON validée

Règles STRICTES :
- CONSERVE EXACTEMENT le même format JSON
- Ajoute les steps NOUVEAUX à la liste 'steps' existante
- NE DUPLIQUE PAS les steps déjà présents
- Incrémente les numéros 'step' correctement (dernier step + 1, +2, etc.)
- Chaque nouveau step doit avoir les champs: step, action, description, expected
- Utilise UNIQUEMENT les actions autorisées : GET_REQUEST, POST_REQUEST, CHECK_STATUS, CHECK_JSON_KEY, etc.
- NE MODIFIE PAS le champ "source": "openapi"

Retourne UNIQUEMENT du JSON valide, sans markdown ni commentaires."""

        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            raw_text = response.text.strip()
            
            # Nettoyer la réponse si elle contient du markdown
            if raw_text.startswith("```"):
                lines = raw_text.split("\n")
                raw_text = "\n".join(lines[1:-1])
            
            enriched_plan = json.loads(raw_text)
            
            # Validation: vérifier que 'steps' existe et que la structure est correcte
            if "steps" not in enriched_plan:
                enriched_plan["steps"] = plan.get("steps", [])
            
            # Préserver les métadonnées originales
            enriched_plan["source"] = plan.get("source", "openapi")
            enriched_plan["spec_info"] = plan.get("spec_info", {})
            
            return enriched_plan
            
        except (json.JSONDecodeError, Exception) as e:
            # Si l'enrichissement échoue, retourner le plan original
            # (pas de rupture du flux)
            return plan