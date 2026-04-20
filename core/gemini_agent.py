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

🚨 RÈGLE CRITIQUE — Enrichis UNIQUEMENT les champs suivants :
- "data" -> corps de requête POST/PUT/PATCH
- "description" -> texte descriptif
- "headers" optionnels (si fournis)

🔒 NE MODIFIE JAMAIS :
- "endpoint" (garder le chemin exact fourni)
- "action" (GET_REQUEST, POST_REQUEST, etc.)
- "step" (numérotation conservée)
- "expected_status" (code HTTP attendu)
- "expected_type" / "expected_keys"

🚨 RÈGLE SECONDARY — Chaque étape doit être AUTONOME ET COMPLÈTE :
❌ NE JAMAIS générer deux étapes séparées :
  - Step N: REQUEST
  - Step N+1: CHECK_STATUS
✅ TOUJOURS générer des étapes autonomes avec vérifications incluses.

Règles supplémentaires :
- Les endpoints restent ceux de l'original
- Si un endpoint est renommé ou inventé, restaure-le (en extrant du plan original)
- Ne pas ajouter d'actions inconnues

RÉSULTAT ATTENDU : JSON du plan enrichi (steps list), sans markdown.
"""

        original_plan = json.loads(json.dumps(plan))  # deepcopy via json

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
            
            enriched_plan = self._validate_enriched_plan(original_plan, enriched_plan)
            return enriched_plan
        except (json.JSONDecodeError, Exception) as e:
            return plan

    def _validate_enriched_plan(self, original_plan: dict, enriched_plan: dict) -> dict:
        """Restaure les champs clés impossibles à modifier par Gemini."""
        enriched_by_step = {
            s.get('step'): s
            for s in enriched_plan.get('steps', [])
            if s.get('step') is not None
        }
        enriched_by_endpoint = {
            s.get('endpoint', '').lower(): s
            for s in enriched_plan.get('steps', [])
            if s.get('endpoint')
        }

        validated_steps = []

        for original_step in original_plan.get('steps', []):
            step_id = original_step.get('step')
            endpoint = (original_step.get('endpoint') or '').lower()

            enriched = (
                enriched_by_step.get(step_id) or
                enriched_by_endpoint.get(endpoint) or
                {}
            )

            merged = dict(original_step)
            if enriched:
                # Fix Point 1: Préserver 'body' en priorité (format OpenAPI), 'data' comme fallback
                if enriched.get('body') is not None:
                    merged['body'] = enriched.get('body')
                elif enriched.get('data') is not None:
                    merged['body'] = enriched.get('data')  # normaliser vers 'body'
                
                if enriched.get('description'):
                    merged['description'] = enriched.get('description')
                if enriched.get('headers') is not None:
                    merged['headers'] = enriched.get('headers')

            validated_steps.append(merged)

        result = dict(original_plan)
        result['steps'] = validated_steps
        result['source'] = original_plan.get('source', enriched_plan.get('source', 'openapi'))
        result['spec_info'] = original_plan.get('spec_info', enriched_plan.get('spec_info', {}))
        result['scenario_title'] = original_plan.get('scenario_title', enriched_plan.get('scenario_title', 'OpenAPI Tests'))

        return result

    def generate_test_credentials(
        self,
        api_model: dict,
        app_context: str = '',
        attempt: int = 1,
        register_schema: dict = None,
        login_schema: dict = None
    ) -> dict:
        """
        Génère des credentials adaptés à l'API en utilisant Gemini si disponible,
        sinon le générateur intelligent par défaut.
        
        Signature rétro-compatible : supporte aussi l'ancien format
        generate_test_credentials(register_schema, login_schema) pour migration progressive.
        
        Args:
            api_model: Résultat de analyze_api_model() — ou dict schema pour rétro-compat
            app_context: Contexte optionnel (description de l'app)
            attempt: Numéro de tentative (1, 2, 3) pour varier les données
            register_schema: (Deprecated) Schema de registration
            login_schema: (Deprecated) Schema de login
        
        Returns:
            {
                'register_body': {...},
                'login_body': {...}
            }
        """
        # Rétro-compatibilité : si api_model ressemble à un ancien schema
        if isinstance(api_model, dict) and 'identifier_type' not in api_model and 'properties' in api_model:
            # Ancien format : generate_test_credentials(register_schema, login_schema)
            register_schema = api_model
            login_schema = app_context if app_context else login_schema or {}
            return self._generate_default_credentials(register_schema, login_schema)
        
        # Fix Point 2: Vérifier simplement is_configured() - _get_client() gère l'initialisation
        if self.is_configured():
            try:
                return self._generate_with_gemini(api_model, app_context, attempt)
            except Exception as e:
                # Log l'erreur mais continuer vers le fallback
                print(f"[GeminiAgent] Gemini fallback: {e}")
        
        # Fallback garanti : toujours fonctionnel
        return self._generate_smart_credentials(api_model, attempt)

    def _generate_with_gemini(self, api_model: dict, app_context: str, attempt: int) -> dict:
        """Demande à Gemini de générer des credentials valides selon le modèle analysé."""
        import json, time
        
        prompt = f"""Tu es un expert en tests d'API REST. Tu dois générer des données de test
VALIDES et RÉALISTES pour s'enregistrer et se connecter à une API.

MODÈLE DE L'API (analysé depuis la spec OpenAPI) :
  Identifiant utilisé : {api_model.get('identifier_type', 'inconnu')}
  Champ identifiant   : {api_model.get('identifier_field', 'inconnu')}
  Champ password      : {api_model.get('password_field', 'password')}

CHAMPS REGISTER (avec contraintes exactes) :
{json.dumps(api_model.get('register_fields', {}), ensure_ascii=False, indent=2)}

CHAMPS LOGIN :
{json.dumps(api_model.get('login_fields', {}), ensure_ascii=False, indent=2)}

RÔLES DISPONIBLES : {api_model.get('roles', [])}

CONTEXTE DE L'APP : {app_context or 'API REST générique'}

TENTATIVE N° : {attempt}
(Si attempt > 1, varier légèrement les données pour éviter les conflits)

RÈGLES ABSOLUES :
1. Les champs login_body doivent utiliser EXACTEMENT les mêmes
   valeurs que register_body pour l'identifiant et le password
2. Respecter TOUTES les contraintes (minLength, pattern, enum, format)
3. Pour phone/téléphone : format international valide E.164 (+XXXXXXXXXXX)
4. Pour email : format valide nom@domaine.ext
5. Pour password : minimum 8 chars, au moins 1 majuscule, 1 chiffre
6. Pour les enums : utiliser UNE valeur de la liste fournie
7. JAMAIS de valeurs comme "string", "xxx", "test", "123", null
8. Si le schéma contient un champ de CONFIRMATION PASSWORD
   (password_confirm, confirm_password, password2, re_password,
   password_repeat, retype_password ou similaire), sa valeur
   DOIT être IDENTIQUE au champ password principal.
   Exemple : {"password": "Test123!", "password_confirm": "Test123!"}
   JAMAIS laisser ce champ vide ou différent du password.
9. Les champs NON REQUIS peuvent être omis si risque de validation

Réponds UNIQUEMENT avec ce JSON (sans markdown) :
{{
  "register_body": {{ ... }},
  "login_body":    {{ ... }},
  "rationale":     "Explication courte des choix faits"
}}"""
        
        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            text = response.text.strip()
            
            # Nettoyer les éventuels backticks
            if text.startswith("```"):
                lines = text.split("\n")
                text = "\n".join(lines[1:-1])
            
            data = json.loads(text)
            
            # Vérifier la cohérence identifiant
            data = self._ensure_credentials_coherence(data, api_model)
            return data
        except Exception as e:
            # Fallback sur le générateur intelligent
            return self._generate_smart_credentials(api_model, attempt)

    def _generate_smart_credentials(self, api_model: dict, attempt: int = 1) -> dict:
        """
        Générateur intelligent sans Gemini.
        Comprend le modèle de données et génère des valeurs valides
        pour N'IMPORTE QUELLE API.
        """
        import time, random
        
        # Seed basé sur le timestamp + attempt pour varier entre retries
        timestamp = str(int(time.time()))[-6:]
        suffix = f"{timestamp}{attempt}"
        
        identifier_type = api_model.get('identifier_type', 'email')
        identifier_field = api_model.get('identifier_field', 'email')
        password_field = api_model.get('password_field', 'password')
        
        # Générer l'identifiant selon son type
        if identifier_type == 'phone':
            # Format E.164 international valide
            country_codes = ['+225', '+221', '+237', '+33', '+1']
            country_code = country_codes[(attempt - 1) % len(country_codes)]
            identifier_value = f"{country_code}07{suffix}"
        elif identifier_type == 'email':
            identifier_value = f"ekengue_test_{suffix}@testmail.dev"
        elif identifier_type == 'username':
            identifier_value = f"ekengue_{suffix}"
        else:
            identifier_value = f"ekengue_test_{suffix}@testmail.dev"
        
        password_value = f"EkengueTest{suffix}!"
        
        # Construire register_body selon les champs réels
        register_fields = api_model.get('register_fields', {})
        register_body = {}
        
        for fname, finfo in register_fields.items():
            fl = fname.lower()
            
            # Inclure TOUS les champs:
            # 1. Les champs marqués comme requis
            # 2. Les champs de password/confirmation (toujours nécessaires pour auth)
            # 3. Les champs identifiant (email/username/phone)
            is_required = finfo.get('required', False)
            is_password = any(p in fl for p in ['password', 'pass', 'pwd', 'passwd', 'confirm'])
            is_identifier = any(p in fl for p in ['email', 'username', 'login', 'phone', 'tel', 'mobile'])
            
            if is_required or is_password or is_identifier:
                register_body[fname] = self._generate_field_value(
                    fname, finfo, identifier_type, identifier_value,
                    password_value, suffix, is_register=True
                )
        
        # IMPORTANT: Ajouter password même si la spec ne le contient pas
        # (les specs d'authentification utilisent souvent le schema de RESPONSE, pas REQUEST)
        if 'password' not in register_body:
            register_body['password'] = password_value
        
        # Fix Point 3: Ajouter password_confirm seulement si le schéma le mentionne
        register_fields = api_model.get('register_fields', {})
        
        # Vérifier si un champ de confirmation existe dans le schéma
        CONFIRM_PATTERNS = ['confirm', 'confirmation', 'repeat', 'retype', 'password2', 're_password']
        has_confirm_field = False
        confirm_field_name = None
        
        for fname in register_fields.keys():
            fl = fname.lower()
            if any(p in fl for p in CONFIRM_PATTERNS) and ('password' in fl or 'pass' in fl):
                has_confirm_field = True
                confirm_field_name = fname
                break
        
        if has_confirm_field and confirm_field_name and confirm_field_name not in register_body:
            register_body[confirm_field_name] = password_value
        
        # Construire login_body en réutilisant les MÊMES valeurs
        login_fields = api_model.get('login_fields', {})
        login_body = {}
        
        for fname, finfo in login_fields.items():
            fl = fname.lower()
            
            # Inclure TOUS les champs:
            # 1. Les champs marqués comme requis
            # 2. Les champs de password (toujours nécessaires pour auth)
            # 3. Les champs identifiant (email/username/phone)
            is_required = finfo.get('required', False)
            is_password = any(p in fl for p in ['password', 'pass', 'pwd', 'passwd'])
            is_identifier = any(p in fl for p in
                ['phone', 'tel', 'mobile', 'email', 'mail', 'username', 'login', 'user_name'])
            
            if is_required or is_password or is_identifier:
                if is_identifier:
                    # Réutiliser la MÊME valeur que dans register_body
                    login_body[fname] = register_body.get(identifier_field,
                        register_body.get(fname, identifier_value))
                elif is_password:
                    login_body[fname] = password_value
                else:
                    login_body[fname] = register_body.get(fname,
                        self._generate_field_value(fname, finfo, identifier_type,
                            identifier_value, password_value, suffix))
        
        return {
            'register_body': register_body,
            'login_body': login_body
        }

    def _generate_field_value(
        self, fname, finfo, identifier_type,
        identifier_value, password_value, suffix, is_register=False
    ) -> any:
        """
        Génère une valeur réaliste pour un champ donné selon ses contraintes.
        """
        fl = fname.lower()
        ftype = finfo.get('type', 'string')
        enum = finfo.get('enum', [])
        pattern = finfo.get('pattern', '')
        fmt = finfo.get('format', '')
        example = finfo.get('example', '')
        min_len = finfo.get('minLength', 0)
        desc = finfo.get('description', '').lower()
        
        # Utiliser l'exemple fourni dans la spec si disponible
        if example and example not in ('string', 'number', 'integer'):
            return example
        
        # Enum → première valeur
        if enum:
            return enum[0]
        
        # Détection des champs de confirmation password (priorité haute)
        # Exemples : password_confirm, confirm_password, password2, password_repeat, re_password, retype_password
        CONFIRM_PATTERNS = [
            'confirm', 'confirmation', 'repeat', 'retype',
            'password2', 're_password', '_confirm', '_verify'
        ]
        if any(p in fl for p in CONFIRM_PATTERNS) and 'password' in fl:
            # C'est un champ de confirmation → retourner la même valeur que le password principal
            return password_value
        
        # Types spéciaux par format OpenAPI
        if fmt == 'email' or 'email' in fl or 'mail' in fl:
            return identifier_value if identifier_type == 'email' else f"test_{suffix}@testmail.dev"
        
        if fmt == 'phone' or 'phone' in fl or 'tel' in fl or 'mobile' in fl:
            return identifier_value if identifier_type == 'phone' else f"+33700{suffix}"
        
        if 'password' in fl or 'passwd' in fl or 'pwd' in fl:
            return password_value
        
        if 'username' in fl or 'login' in fl or 'user_name' in fl:
            return identifier_value if identifier_type == 'username' else f"user_{suffix}"
        
        if 'name' in fl and 'user' not in fl:
            return "Test Ekengue"
        
        if 'first' in fl and 'name' in fl:
            return "Test"
        
        if 'last' in fl and 'name' in fl:
            return "Ekengue"
        
        if 'role' in fl:
            return 'user'
        
        if 'url' in fl or 'website' in fl:
            return f"https://test-{suffix}.example.com"
        
        if 'description' in fl or 'bio' in fl or 'about' in fl:
            return f"Test description {suffix}"
        
        if 'address' in fl:
            return f"123 Test Street, City {suffix}"
        
        if 'city' in fl:
            return "TestCity"
        
        if 'country' in fl:
            return "FR"
        
        if 'zip' in fl or 'postal' in fl or 'code' in fl:
            return f"7500{suffix[-1]}"
        
        if 'age' in fl or ftype in ('integer', 'number'):
            return 25
        
        if ftype == 'boolean':
            return True
        
        if ftype == 'array':
            return []
        
        # Fallback générique
        base = f"test_{fname}_{suffix}"
        if min_len > len(base):
            base = base + ('x' * (min_len - len(base)))
        return base

    def _ensure_credentials_coherence(self, data: dict, api_model: dict) -> dict:
        """
        Vérifie que login_body utilise les MÊMES valeurs d'identifiant
        que register_body. Corrige si Gemini a généré des valeurs différentes.
        Vérifie aussi que les champs de confirmation password correspondent.
        """
        reg = data.get('register_body', {})
        log = data.get('login_body', {})
        
        identifier_field = api_model.get('identifier_field')
        password_field = api_model.get('password_field', 'password')
        identifier_type = api_model.get('identifier_type', 'email')
        
        IDENTIFIER_PATTERNS = ['phone', 'tel', 'mobile', 'email', 'mail',
                               'username', 'login', 'user_name']
        PASSWORD_PATTERNS = ['password', 'pass', 'pwd', 'passwd']
        CONFIRM_PATTERNS = [
            'confirm', 'confirmation', 'repeat', 'retype',
            'password2', 're_password', '_confirm', '_verify'
        ]
        
        for lfield in list(log.keys()):
            lfl = lfield.lower()
            
            # Champ identifiant dans le login
            if any(p in lfl for p in IDENTIFIER_PATTERNS):
                for rfield, rvalue in reg.items():
                    rfl = rfield.lower()
                    if any(p in rfl for p in IDENTIFIER_PATTERNS):
                        same_type = (
                            ('phone' in lfl and 'phone' in rfl) or
                            ('phone' in lfl and 'tel' in rfl) or
                            ('tel' in lfl and 'phone' in rfl) or
                            ('email' in lfl and 'email' in rfl) or
                            ('email' in lfl and 'mail' in rfl) or
                            ('username' in lfl and 'username' in rfl) or
                            (identifier_field and lfield == identifier_field)
                        )
                        if same_type:
                            if log[lfield] != rvalue:
                                log[lfield] = rvalue
                            break
            
            # Champ password dans le login
            elif any(p in lfl for p in PASSWORD_PATTERNS):
                for rfield, rvalue in reg.items():
                    if any(p in rfield.lower() for p in PASSWORD_PATTERNS):
                        if log[lfield] != rvalue:
                            log[lfield] = rvalue
                        break
        
        # Vérifier et corriger les champs de confirmation dans register_body
        password_value = None
        # Trouver la valeur du password dans register_body
        for field, value in reg.items():
            fl = field.lower()
            if any(p in fl for p in PASSWORD_PATTERNS):
                # S'assurer que ce n'est pas un champ confirm
                if not any(cp in fl for cp in CONFIRM_PATTERNS):
                    password_value = value
                    break
        
        # S'assurer que tous les champs confirm ont la même valeur que le password
        if password_value:
            for field in list(reg.keys()):
                fl = field.lower()
                if (any(p in fl for p in CONFIRM_PATTERNS) and
                        ('password' in fl or 'pass' in fl)):
                    if reg[field] != password_value:
                        reg[field] = password_value
        
        data['register_body'] = reg
        data['login_body'] = log
        return data

    def _generate_default_credentials(self, register_schema: dict, login_schema: dict, 
                                     timestamp: str = "") -> dict:
        """
        Génère des credentials de test génériques sans Gemini (rétro-compatibilité).
        
        Args:
            register_schema: Schema de registration (ancien format)
            login_schema: Schema de login (ancien format)
            timestamp: Timestamp pour l'unicité de l'email
            
        Returns:
            {'register_body': {...}, 'login_body': {...}}
        """
        import time
        if not timestamp:
            timestamp = str(int(time.time()))[-6:]
        
        register_fields = register_schema.get('required', [])
        login_fields = login_schema.get('required', [])
        
        # Générer le body de registration
        register_body = {}
        for field in register_fields:
            field_lower = field.lower()
            if 'email' in field_lower:
                register_body[field] = f"ekengue_test_{timestamp}@test.com"
            elif 'password' in field_lower:
                register_body[field] = "EkengueTest2026!"
            elif 'name' in field_lower or 'username' in field_lower:
                register_body[field] = f"test_user_{timestamp}"
            elif 'phone' in field_lower:
                register_body[field] = "+33612345678"
            else:
                register_body[field] = f"test_value_{field}_{timestamp}"
        
        # Générer le body de login (avec les mêmes email/password)
        login_body = {}
        for field in login_fields:
            field_lower = field.lower()
            if 'email' in field_lower:
                login_body[field] = f"ekengue_test_{timestamp}@test.com"
            elif 'password' in field_lower:
                login_body[field] = "EkengueTest2026!"
            elif 'username' in field_lower:
                login_body[field] = f"test_user_{timestamp}"
            else:
                login_body[field] = f"test_value_{field}"
        
        return {
            'register_body': register_body,
            'login_body': login_body
        }

    def generate_sentinel_recommendations(
        self,
        regressions: list,
        summary: dict,
        baseline_info: dict,
        api_info: dict = None
    ) -> dict:
        """
        Analyse les régressions détectées par Sentinel et génère des recommandations
        intelligentes avec Gemini.
        
        Args:
            regressions: Liste des regressions détectées (dicts ou Regression objects)
            summary: Résumé de l'exécution (total_steps, passed, failed, health_status, etc.)
            baseline_info: Infos de la baseline (created_at, steps_count, plan_title)
            api_info: Informations sur l'API (title, version, description)
            
        Returns:
            dict: Recommandations structurées
            {
                "summary": "Résumé des recommandations",
                "overall_health": "HEALTHY|DEGRADED|CRITICAL",
                "recommendations": [
                    {
                        "endpoint": "...",
                        "regression_type": "STATUS_CHANGE|PERF_DEGRADATION|...",
                        "severity": "CRITICAL|WARNING|INFO",
                        "problem": "Description du problème",
                        "action": "Action recommandée",
                        "example": "Code ou exemple"
                    },
                    ...
                ],
                "monitoring_tip": "Conseil de surveillance"
            }
        """
        # Convertir les objets Regression en dicts avec les bons attributs
        regr_list = []
        for r in regressions:
            if hasattr(r, '__dict__'):
                regr_list.append({
                    "type": getattr(r, 'type', 'UNKNOWN'),
                    "severity": getattr(r, 'severity', 'WARNING'),
                    "endpoint": getattr(r, 'endpoint', 'unknown'),
                    "message": getattr(r, 'details', ''),  # <- 'details' pour compatibilité avec Regression object
                    "baseline_value": getattr(r, 'baseline_val', None),   # ← 'baseline_val'
                    "current_value": getattr(r, 'current_val', None),     # ← 'current_val'
                })
            else:
                # Si c'est déjà un dict, essayer de mapper les clés
                r_dict = r if isinstance(r, dict) else {}
                regr_list.append({
                    "type": r_dict.get("type", r_dict.get("regression_type", "UNKNOWN")),
                    "severity": r_dict.get("severity", "WARNING"),
                    "endpoint": r_dict.get("endpoint", "unknown"),
                    "message": r_dict.get("details", r_dict.get("message", "")),
                    "baseline_value": r_dict.get("baseline_val", r_dict.get("baseline_value")),
                    "current_value": r_dict.get("current_val", r_dict.get("current_value")),
                })
        
        # Fallback si Gemini non disponible
        if not self.is_configured() or not regr_list:
            return self._generate_default_recommendations(regr_list, summary, baseline_info)
        
        # Format pour Gemini
        api_title = api_info.get('title', 'API') if api_info else 'API'
        api_version = api_info.get('version', 'unknown') if api_info else 'unknown'
        
        prompt = f"""Tu es un expert en surveillance d'API et en QA. Analyse ces régressions détectées 
et génère des recommandations intelligentes et actionnables.

🔍 CONTEXTE API :
- Titre : {api_title}
- Version : {api_version}
- Dernière baseline : {baseline_info.get('created_at', 'inconnue')}
- Étapes testées : {baseline_info.get('steps_count', '?')}

📊 RÉSUMÉ D'EXÉCUTION :
- Total étapes : {summary.get('total_steps', 0)}
- Réussies : {summary.get('passed', 0)}
- Échouées : {summary.get('failed', 0)}
- Status API : {summary.get('health_status', 'UNKNOWN')}

⚠️ RÉGRESSIONS DÉTECTÉES ({len(regr_list)} total) :
{json.dumps(regr_list, indent=2, ensure_ascii=False)}

📋 GÉNÈRE UN JSON AVEC :
1. "summary" : Résumé concis de l'état (1-2 phrases)
2. "overall_health" : "HEALTHY", "DEGRADED" ou "CRITICAL"
3. "recommendations" : Array de recommandations par régression
   - "endpoint" : L'endpoint affecté
   - "regression_type" : Type de régression
   - "severity" : CRITICAL, WARNING, INFO
   - "problem" : Description claire du problème
   - "action" : Action à prendre (impérative: "Vérifiez...", "Redéployez...")
   - "example" : Exemple de code/commande (curl, code, etc.)
4. "monitoring_tip" : Conseil pour améliorer la surveillance future

Format STRICT (JSON valide uniquement, pas de markdown) :
{{
  "summary": "...",
  "overall_health": "CRITICAL",
  "recommendations": [
    {{
      "endpoint": "/api/users/123",
      "regression_type": "STATUS_CHANGE",
      "severity": "CRITICAL",
      "problem": "...",
      "action": "...",
      "example": "..."
    }}
  ],
  "monitoring_tip": "..."
}}"""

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
            
            recommendations = json.loads(raw_text)
            return recommendations
            
        except Exception as e:
            # Fallback sur recommandations déterministes
            return self._generate_default_recommendations(regr_list, summary, baseline_info)

    def _generate_default_recommendations(self, regressions: list, summary: dict, baseline_info: dict) -> dict:
        """
        Générations de recommandations sans Gemini (fallback déterministe).
        Analyse les types de régressions et fournit des actions spécifiques.
        """
        recommendations = []
        overall_severity = "HEALTHY"
        
        for reg in regressions:
            reg_type = reg.get("type", reg.get("regression_type", "UNKNOWN"))
            severity = reg.get("severity", "WARNING")
            endpoint = reg.get("endpoint", "unknown")
            message = reg.get("message", "")
            
            if severity == "CRITICAL":
                overall_severity = "CRITICAL"
            elif severity == "WARNING" and overall_severity != "CRITICAL":
                overall_severity = "DEGRADED"
            
            # Générer recommendation par type
            if reg_type == "STATUS_CHANGE":
                baseline_val = reg.get("baseline_value")
                current_val = reg.get("current_value")
                recommendations.append({
                    "endpoint": endpoint,
                    "regression_type": "STATUS_CHANGE",
                    "severity": severity,
                    "problem": f"Code HTTP changé de {baseline_val} à {current_val}",
                    "action": "Vérifiez le déploiement récent et les logs du serveur. Testez l'endpoint manuellement.",
                    "example": f"curl -v {endpoint}"
                })
            
            elif reg_type == "PERF_DEGRADATION":
                baseline_val = reg.get("baseline_value")
                current_val = reg.get("current_value")
                recommendations.append({
                    "endpoint": endpoint,
                    "regression_type": "PERF_DEGRADATION",
                    "severity": severity,
                    "problem": f"Performance dégradée : {baseline_val}ms → {current_val}ms",
                    "action": "Analysez les requêtes lentes. Vérifiez la base de données et les indexes.",
                    "example": "Activez le slow query log pour identifier les requêtes problématiques"
                })
            
            elif reg_type == "JSON_KEY_MISSING":
                recommendations.append({
                    "endpoint": endpoint,
                    "regression_type": "JSON_KEY_MISSING",
                    "severity": "CRITICAL",
                    "problem": "Champ JSON manquant → breaking change possible",
                    "action": "Redéployez immédiatement. Vérifiez la cohérence entre version et spec.",
                    "example": f"Comparez la spec OpenAPI actuelle avec le schéma du code"
                })
            
            elif reg_type == "SIZE_ANOMALY":
                recommendations.append({
                    "endpoint": endpoint,
                    "regression_type": "SIZE_ANOMALY",
                    "severity": severity,
                    "problem": "Taille de réponse anormale",
                    "action": "Vérifiez s'il y a une surcharge de données ou une fuite mémoire.",
                    "example": f"Comparez les réponses : curl {endpoint} | jq '.| length'"
                })
            
            else:
                recommendations.append({
                    "endpoint": endpoint,
                    "regression_type": reg_type,
                    "severity": severity,
                    "problem": message or f"Régression détectée : {reg_type}",
                    "action": "Analysez les changements récents et comparez avec la baseline.",
                    "example": "Consultez les logs et le déploiement récent"
                })
        
        return {
            "summary": f"Surveillance de {summary.get('total_steps', 0)} étapes — {len(regressions)} régression(s) détectée(s).",
            "overall_health": overall_severity,
            "recommendations": recommendations,
            "monitoring_tip": "Mettez à jour la baseline après chaque déploiement valide pour éviter les faux positifs."
        }