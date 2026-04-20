"""
core/test_executor.py
Exécuteur de tests HTTP - interprète et exécute les étapes de test générées par Gemini.
"""

import time
import requests
import statistics
from typing import Optional, Callable, Tuple
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from .auth_manager import AuthManager
except ImportError:
    AuthManager = None


class TestResult:
    """Résultat d'une étape de test."""
    
    def __init__(self, step: int, action: str, description: str):
        self.step = step
        self.action = action
        self.description = description
        self.status = "PENDING"  # PASS | FAIL | ERROR | SKIP
        self.severity = "LOW"  # CRITICAL | HIGH | MEDIUM | LOW | INFO
        self.message = ""
        self.duration_ms = 0
        self.response_status = None
        self.response_body = None
        self.load_metrics = None  # Optional[dict] for LOAD_TEST results

    def to_dict(self) -> dict:
        return {
            "step": self.step,
            "action": self.action,
            "description": self.description,
            "status": self.status,
            "severity": self.severity,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "response_status": self.response_status,
            "response_body": self.response_body,
            "load_metrics": self.load_metrics,
        }


class ContextStore:
    """Registre des IDs capturés pendant un run OpenAPI."""

    def __init__(self):
        self._store: dict = {}

    def capture_from_response(self, response_json, endpoint: str, method: str) -> None:
        if not isinstance(response_json, (dict, list)):
            return

        param_name = self._endpoint_to_param_name(endpoint)
        id_keys = ['id', 'uuid', 'slug', f'{param_name}', 'pk']

        # Capture depuis un objet dict (comportement existant)
        if isinstance(response_json, dict):
            for key in id_keys:
                if key in response_json and response_json.get(key) is not None:
                    value = response_json.get(key)
                    if param_name:
                        self._store[param_name] = value
                    self._store[key] = value
                    break

            data = response_json.get('data') or response_json.get('result')
            if isinstance(data, dict):
                for key in id_keys:
                    if key in data and data.get(key) is not None:
                        value = data.get(key)
                        if param_name:
                            self._store[param_name] = value
                        self._store[key] = value
                        break
        
        # ✅ NOUVEAU : Capture depuis un tableau (liste d'objets)
        # Ex: GET /api/v1/users/commercials → [{id: 2, ...}, ...]
       
        elif isinstance(response_json, list) and len(response_json) > 0:
            first_item = response_json[0]
            if isinstance(first_item, dict):
                for key in id_keys:
                    if key in first_item and first_item.get(key) is not None:
                        value = first_item.get(key)
                        if param_name:
                            self._store[param_name] = value
                        self._store[key] = value
                        break

    def _endpoint_to_param_name(self, endpoint: str) -> str:
        """
        Déduit le nom du paramètre d'ID depuis le path de l'endpoint.
        
        Généraliste : analyse le path sans carte hardcodée.
        Fonctionne avec n'importe quelle API REST.
        
        Exemples :
          /api/v1/users          → user_id
          /api/v1/orders         → order_id
          /api/v1/products       → product_id
          /api/v1/invoice-items  → invoice_item_id
          /api/v1/auth/sessions  → session_id
          /                      → id
        
        Règle : prendre le dernier segment non-paramètre, singulariser,
        ajouter _id. Gérer les tirets et underscores.
        """
        path = endpoint.rstrip('/').lower()
        
        # Ignorer les query params si présents
        path = path.split('?')[0]
        
        # Prendre les segments non-vides et non-paramètres
        segments = [
            s for s in path.split('/')
            if s and not s.startswith('{') and not s.endswith('}')
        ]
        
        if not segments:
            return 'id'
        
        # Prendre le dernier segment significatif
        last = segments[-1]
        
        # Normaliser : remplacer tirets par underscores
        last = last.replace('-', '_')
        
        # Singulariser de façon généraliste
        # Règles simples couvrant 95% des cas REST
        if last.endswith('ies'):
            # categories → category, communities → community
            singular = last[:-3] + 'y'
        elif last.endswith('ses') or last.endswith('xes') or last.endswith('zes'):
            # addresses → address, boxes → box
            singular = last[:-2]
        elif last.endswith('s') and len(last) > 3:
            # users → user, orders → order, products → product
            # Éviter de couper des mots qui finissent naturellement par 's' (status, address...)
            singular = last[:-1]
        else:
            singular = last
        
        return f"{singular}_id"

    def resolve(self, endpoint: str, hint_endpoint: str = None) -> str:
        """
        Résout les path params depuis le contexte capturé.
        Stratégie de fallback intelligente avec dérivation du param_name.
        
        Exemple : /api/calendar/recurrence-rules/{id}/ 
                  → détecte que {id} = recurrence_rule_id
                  → cherche d'abord 'recurrence_rule_id' dans le store
        
        Args:
            endpoint: Endpoint avec path params (ex: /api/calendars/{id}/)
            hint_endpoint: Endpoint optionnel pour déduction du param_name
        """
        import re
        source = hint_endpoint or endpoint

        def replace_param(match):
            param = match.group(1)  # ex: "id", "commercial_id", "user_id"
            param_lower = param.lower()
            
            # ═══ STRATÉGIE 0 (NOUVEAU) : Dériver le param_name depuis le path ═══
            # Si param = 'id', dériver depuis le path avant le {id}
            # /api/calendar/recurrence-rules/{id}/ → recurrence_rule_id
            if param_lower == 'id' and source:
                prefix = source.split('{')[0]  # ex: /api/calendar/recurrence-rules/
                derived_param = self._endpoint_to_param_name(prefix)
                if derived_param and derived_param in self._store:
                    return str(self._store[derived_param])
            
            # Stratégie 1 : correspondance exacte
            if param in self._store:
                return str(self._store[param])
            
            # Stratégie 2 : correspondance case-insensitive
            for key in self._store:
                if key.lower() == param_lower:
                    return str(self._store[key])
            
            # Stratégie 3 : correspondance sans _id
            param_without_id = param_lower.replace('_id', '').replace('id', '')
            if param_without_id:
                for key, value in self._store.items():
                    key_base = key.lower().replace('_id', '').replace('id', '')
                    if key_base == param_without_id:
                        return str(value)
            
            # Stratégie 4 : correspondance partielle (mot contenu dans les deux)
            if param_without_id:
                for key, value in self._store.items():
                    key_base = key.lower().replace('_id', '').replace('id', '')
                    if (key_base and param_without_id and 
                        (key_base in param_without_id or param_without_id in key_base)):
                        return str(value)
            
            # Stratégie 5 : si le store a une clé générique 'id', l'utiliser
            if 'id' in self._store:
                return str(self._store['id'])
            
            # Stratégie 6 : prendre la première valeur numérique positive du store
            for key, value in self._store.items():
                try:
                    int_val = int(str(value))
                    if int_val > 0:
                        return str(int_val)
                except (ValueError, TypeError):
                    continue
            
            # Stratégie 6b : prendre n'importe quelle valeur non-vide du store (y compris les UUIDs)
            # Important : les API modernes utilisent des UUIDs (550e8400-e29b-41d4-a716-...) pas entiers
            # Fallback 6 ne peut pas les capturer (int("550e8400...") → ValueError)
            # Cette stratégie retourne les UUIDs capturés au lieu de fallback à '1'
            for key, value in self._store.items():
                if value is not None and str(value).strip() not in ('', 'None'):
                    return str(value)
            
            # Fallback ultime : '1'
            return '1'

        return re.sub(r'\{(\w+)\}', replace_param, endpoint)

    def get(self, key: str, default=None):
        return self._store.get(key, default)

    def set(self, key: str, value):
        self._store[key] = value

    def all(self) -> dict:
        return dict(self._store)

    def __repr__(self):
        return f"ContextStore({self._store})"

    def to_dict(self) -> dict:
        result = {
            "step": self.step,
            "action": self.action,
            "description": self.description,
            "status": self.status,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "response_status": self.response_status,
        }
        if self.load_metrics:
            result["load_metrics"] = self.load_metrics
        return result

    def __repr__(self):
        icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️", "PENDING": "⏳", "SKIP": "⏭️"}.get(self.status, "?")
        return f"{icon} Étape {self.step} [{self.action}]: {self.description} — {self.message}"


class TestExecutor:
    """Exécute les plans de test HTTP sur une application cible."""

    def __init__(self, base_url: str, timeout: int = 10, verify_ssl: bool = False, 
                 auth_config: Optional[dict] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "QA-Gemini-Tool/1.0",
            "Accept": "text/html,application/json,*/*",
        })
        self._last_response: Optional[requests.Response] = None
        self._last_json: Optional[dict] = None
        self.context = ContextStore()
        
        # Auth support
        self._auth_manager: Optional["AuthManager"] = None
        self._auth_report: Optional[dict] = None
        
        # Dynamic headers for JWT injection
        self._default_headers: dict = {}
        self._query_auth_params: dict = {}  # Pour les tokens passés en query param
        
        if auth_config and AuthManager:
            try:
                from .auth_manager import AuthConfig
                auth_cfg = AuthConfig.from_dict(auth_config)
                if auth_cfg.is_configured():
                    self._auth_manager = AuthManager(auth_cfg, self.session)
            except Exception:
                pass  # Graceful degradation

    def _build_url(self, endpoint: str) -> str:
        if endpoint.startswith("http"):
            return endpoint
        return urljoin(self.base_url + "/", endpoint.lstrip("/"))

    def _resolve_body_fk(self, body: dict) -> dict:
        """
        Résout les champs FK dans un body JSON depuis le contexte capturé.
        Généraliste : tout champ dont le nom finit par '_id' ou est 'id',
        PLUS les strings UUID utilisées comme FKs.
        
        Ex: 
          - {"calendar_id": 1} → {"calendar_id": 2} (contexte capturé)
          - {"calendar": "550e8400-...", ...} → {"calendar": "real-uuid-...", ...}
        """
        if not isinstance(body, dict):
            return body
        
        import re
        UUID_PATTERN = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        STATIC_UUID = "550e8400-e29b-41d4-a716-446655440000"  # Placeholder connu
        
        resolved = dict(body)
        for field_name, field_value in body.items():
            field_lower = field_name.lower()
            
            # Candidat 1 : champ entier dont le nom finit par _id
            is_fk_int = isinstance(field_value, int) and (
                field_lower.endswith('_id') or 
                field_lower == 'id' or
                field_lower.endswith('id')
            )
            
            # Candidat 2 : UUID placeholder (statique) = FK à résoudre
            is_fk_uuid_placeholder = (
                isinstance(field_value, str) and
                field_value == STATIC_UUID
            )
            
            # Candidat 3 : UUID dans un champ qui ressemble à une FK
            # Exclure les champs qui ne sont clairement pas des FKs
            is_fk_name = (
                isinstance(field_value, str) and
                UUID_PATTERN.match(str(field_value)) and
                not any(skip in field_lower for skip in ['url', 'email', 'color', 'timezone', 'description', 'title', 'name'])
            )
            
            if is_fk_int or is_fk_uuid_placeholder or is_fk_name:
                # Chercher dans le contexte
                context_value = self.context.get(field_name)
                if context_value is None:
                    # Essayer sans _id / singulariser
                    base = field_lower.replace('_id', '').replace('_', '')
                    context_value = (
                        self.context.get(f"{field_lower}_id") or
                        self.context.get(base) or
                        self.context.get(f"{base}_id") or
                        self.context.get(f"{base}s") or  # Essayer pluriel
                        self.context.get('id')  # Fallback générique ultime
                    )
                
                if context_value is not None and context_value != field_value:
                    # Remplacer la valeur
                    if is_fk_int:
                        # Garder type int si c'était int
                        try:
                            resolved[field_name] = int(context_value)
                        except (ValueError, TypeError):
                            resolved[field_name] = context_value
                    else:
                        # Garder type string si c'était string (UUID)
                        resolved[field_name] = str(context_value)
        
        return resolved

    def _make_request(self, method: str, endpoint: str, data: dict = None, 
                      headers: dict = None, follow_redirects: bool = True,
                      form_data: bool = False) -> requests.Response:
        url = self._build_url(endpoint)
        kwargs = {
            "timeout": self.timeout,
            "verify": self.verify_ssl,
            "allow_redirects": follow_redirects,
        }
        # If no headers provided, use _build_headers() which includes any injected JWT
        if headers:
            kwargs["headers"] = headers
        else:
            kwargs["headers"] = self._build_headers()
        
        # ✅ Injecter les query auth params sans écraser les params existants
        if self._query_auth_params:
            if "params" not in kwargs:
                kwargs["params"] = {}
            # Copier d'abord les params existants (skip, limit, etc.)
            # puis ajouter les auth params (qui ont priorité)
            existing = dict(kwargs.get("params", {}))
            existing.update(self._query_auth_params)
            kwargs["params"] = existing
        
        if data:
            if form_data:
                # ✅ OAuth2PasswordBearer expects form-urlencoded (not JSON)
                kwargs["data"] = data
            elif isinstance(data, dict):
                # Default: JSON
                kwargs["json"] = data
            else:
                kwargs["data"] = data

        return self.session.request(method, url, **kwargs)

    def execute_plan(self, test_plan: dict, 
                     progress_callback: Optional[Callable] = None) -> list:
        """
        Exécute toutes les étapes d'un plan de test.
        
        Args:
            test_plan: Plan de test structuré (généré par Gemini)
            progress_callback: Fonction appelée après chaque étape (result, index, total)
            
        Returns:
            list: Liste des résultats pour chaque étape
        """
        steps = test_plan.get("steps", [])
        results = []
        total = len(steps)
        
        # Auto-authenticate at start if configured
        if self._auth_manager:
            self._auth_report = self.authenticate()

        for i, step_def in enumerate(steps):
            result = self._execute_step(step_def)
            results.append(result.to_dict())

            if progress_callback:
                progress_callback(result, i + 1, total)

            # Petit délai entre les requêtes pour ne pas surcharger
            time.sleep(0.1)

        return results

    def _execute_step(self, step_def: dict) -> TestResult:
        """Exécute une seule étape de test."""
        step_num = step_def.get("step", 0)
        action = step_def.get("action", "UNKNOWN")
        description = step_def.get("description", "")
        
        result = TestResult(step_num, action, description)
        start_time = time.time()

        try:
            self._dispatch_action(action, step_def, result)
        except requests.exceptions.ConnectionError:
            result.status = "ERROR"
            result.message = f"Connexion impossible à {self.base_url}"
        except requests.exceptions.Timeout:
            result.status = "ERROR"
            result.message = f"Timeout après {self.timeout}s"
        except requests.exceptions.RequestException as e:
            result.status = "ERROR"
            result.message = f"Erreur réseau : {str(e)}"
        except Exception as e:
            result.status = "ERROR"
            result.message = f"Erreur inattendue : {str(e)}"

        result.duration_ms = int((time.time() - start_time) * 1000)
        return result

    def _dispatch_action(self, action: str, step_def: dict, result: TestResult):
        """Dispatch vers le bon handler selon l'action."""
        handlers = {
            "GET_REQUEST": self._handle_get,
            "POST_REQUEST": self._handle_post,
            "PUT_REQUEST": self._handle_put,
            "DELETE_REQUEST": self._handle_delete,
            "PATCH_REQUEST": self._handle_patch,
            "CHECK_STATUS": self._handle_check_status_deprecated,
            "CHECK_CONTENT": self._handle_check_content,
            "CHECK_JSON_KEY": self._handle_check_json_key,
            "CHECK_JSON_KEYS": self._handle_check_json_keys,
            "CHECK_JSON_ARRAY": self._handle_check_json_array_deprecated,
            "CHECK_CONTENT_TYPE": self._handle_check_content_type,
            "CHECK_HEADER": self._handle_check_header,
            "CHECK_REDIRECT": self._handle_check_redirect,
            "ASSERT_NOT_CONTAINS": self._handle_assert_not_contains,
            "LOAD_TEST": self._handle_load_test,
        }

        handler = handlers.get(action)
        if not handler:
            result.status = "SKIP"
            result.message = f"Action inconnue '{action}'"
            return

        handler(step_def, result)

    def _to_dict_safe(self, result) -> dict:
        if hasattr(result, 'to_dict') and callable(result.to_dict):
            return result.to_dict()
        if isinstance(result, dict):
            return result
        return {}

    def authenticate(self) -> dict:
        """
        Authenticate using configured auth manager.
        
        Returns:
            dict: Auth report with keys: success, type, token_preview, message
        """
        if not self._auth_manager:
            return {"success": False, "type": "none", "message": "No auth configured"}
        
        try:
            return self._auth_manager.authenticate(self.session)
        except Exception as e:
            return {"success": False, "type": "unknown", "message": f"Auth error: {str(e)}"}

    # ─── Handlers ────────────────────────────────────────────────────────────

    def _handle_request(self, step: dict, result: TestResult, method: str):
        """Exécute une requête HTTP et valide expected_status + expected_type intégrés."""
        endpoint = step.get("endpoint", "/")
        resolved_endpoint = self.context.resolve(endpoint)
        data = step.get("body") or step.get("data")  # Support both 'body' et 'data'
        form_data = step.get("form_data", False)  # ✅ Support form-urlencoded for OAuth2
        
        # Résoudre les champs FK dans le body depuis le contexte capturé
        if isinstance(data, dict):
            data = self._resolve_body_fk(data)

        # Filtrer les champs read-only (id, uuid, pk) des bodies POST
        if method == 'POST' and isinstance(data, dict):
            READ_ONLY_FIELDS = {'id', 'uuid', 'pk', 'created_at', 'updated_at', 
                                'created_by_id', 'created_by', 'modified_at', 'modified_by'}
            data = {k: v for k, v in data.items() if k.lower() not in READ_ONLY_FIELDS}

        # Skip propre pour les endpoints d'upload de fichier
        if step.get("skip_reason") == "multipart_file_upload":
            result.status = "SKIP"
            result.message = f"Skip: endpoint d'upload fichier (multipart) — non testable automatiquement"
            result.response_status = None
            return

        resp = self._make_request(method, resolved_endpoint, data=data, form_data=form_data)
        self._last_response = resp
        self._try_parse_json(resp)

        # Capture du contexte — étendre aux GET lists également
        if resp.status_code in (200, 201):
            try:
                self.context.capture_from_response(self._last_json, endpoint, method)
            except Exception:
                pass

        actual_status = resp.status_code
        expected_status = step.get("expected_status", 200)
        expected_type = step.get("expected_type")  # "array", "object", ou None
        expected_keys = step.get("expected_keys", [])  # Clés requises si type=object
        
        # ─ Vérifier le status HTTP ─────────────────────────────────────────
        if actual_status != expected_status:
            result.status = "FAIL"
            result.response_status = actual_status
            result.message = f"{method} {endpoint} → {actual_status} (attendu {expected_status})"
            return
        
        # ─ Vérifier le type de réponse si specified ──────────────────────
        if expected_type == "array":
            if not isinstance(self._last_json, list):
                result.status = "FAIL"
                result.response_status = actual_status
                result.message = f"{method} {endpoint} → {actual_status} ✓ mais réponse n'est pas un tableau"
                return
        elif expected_type == "object":
            if not isinstance(self._last_json, dict):
                result.status = "FAIL"
                result.response_status = actual_status
                result.message = f"{method} {endpoint} → {actual_status} ✓ mais réponse n'est pas un objet"
                return
            
            # Vérifier les clés requises
            if expected_keys:
                missing_keys = [k for k in expected_keys if k not in self._last_json]
                if missing_keys:
                    result.status = "FAIL"
                    result.response_status = actual_status
                    result.message = f"{method} {endpoint} → {actual_status} ✓ mais clés manquantes: {', '.join(missing_keys)}"
                    return
        
        # ─ Si tout est OK ──────────────────────────────────────────────────
        result.status = "PASS"
        result.response_status = actual_status
        type_info = f" ({expected_type}" if expected_type else ""
        type_info += ")" if expected_type else ""
        result.message = f"{method} {endpoint} → {actual_status} ✓{type_info}"

    def _handle_get(self, step: dict, result: TestResult):
        self._handle_request(step, result, "GET")

    def _handle_post(self, step: dict, result: TestResult):
        self._handle_request(step, result, "POST")

    def _handle_put(self, step: dict, result: TestResult):
        self._handle_request(step, result, "PUT")

    def _handle_patch(self, step: dict, result: TestResult):
        self._handle_request(step, result, "PATCH")

    def _handle_delete(self, step: dict, result: TestResult):
        self._handle_request(step, result, "DELETE")

    def _handle_check_status_deprecated(self, step: dict, result: TestResult):
        """❌ DEPRECATED — Cette action ne devrait plus être générée.
        Les vérifications de status sont maintenant intégrées dans les requests via expected_status.
        """
        result.status = "SKIP"
        result.message = "CHECK_STATUS est dépréciée — utiliser expected_status dans la requête au lieu."

    def _handle_check_content(self, step: dict, result: TestResult):
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        text_to_find = step.get("text", "")
        body = self._last_response.text

        if text_to_find.lower() in body.lower():
            result.status = "PASS"
            result.message = f"Texte '{text_to_find}' trouvé dans la réponse ✓"
        else:
            result.status = "FAIL"
            result.message = f"Texte '{text_to_find}' introuvable dans la réponse"
            result.response_body = body[:500]

    def _handle_check_json_key(self, step: dict, result: TestResult):
        if not self._last_json:
            result.status = "FAIL"
            result.message = "La réponse précédente n'est pas du JSON"
            return

        key = step.get("key", "")
        if key in self._last_json:
            result.status = "PASS"
            result.message = f"Clé JSON '{key}' présente ✓ (valeur: {self._last_json[key]})"
        else:
            result.status = "FAIL"
            result.message = f"Clé JSON '{key}' absente. Clés disponibles: {list(self._last_json.keys())}"

    def _handle_check_header(self, step: dict, result: TestResult):
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        header_name = step.get("header_name", "")
        expected_value = step.get("header_value", "")
        actual_value = self._last_response.headers.get(header_name, "")

        if expected_value.lower() in actual_value.lower():
            result.status = "PASS"
            result.message = f"Header '{header_name}: {actual_value}' ✓"
        else:
            result.status = "FAIL"
            absent = "(absent)"
            result.message = (
                f"Header '{header_name}': attendu '{expected_value}', "
                f"obtenu '{actual_value or absent}'"
            )

    def _handle_check_redirect(self, step: dict, result: TestResult):
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        # Re-faire la requête sans suivre les redirections
        endpoint = step.get("endpoint") or (
            self._last_response.url.replace(self.base_url, "") or "/"
        )
        resp = self._make_request("GET", endpoint, follow_redirects=False)
        
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location", "")
            result.status = "PASS"
            result.message = f"Redirection {resp.status_code} vers '{location}' ✓"
        else:
            result.status = "FAIL"
            result.message = f"Aucune redirection (code: {resp.status_code})"

    def _handle_assert_not_contains(self, step: dict, result: TestResult):
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        text_to_check = step.get("text", "")
        body = self._last_response.text

        if text_to_check.lower() not in body.lower():
            result.status = "PASS"
            result.message = f"Texte '{text_to_check}' absent de la réponse ✓"
        else:
            result.status = "FAIL"
            result.message = f"Texte interdit '{text_to_check}' trouvé dans la réponse"

    def _handle_check_json_array_deprecated(self, step: dict, result: TestResult):
        """❌ DEPRECATED — Cette action ne devrait plus être générée.
        Les vérifications de tableau sont maintenant intégrées via expected_type='array'.
        """
        result.status = "SKIP"
        result.message = "CHECK_JSON_ARRAY est dépréciée — utiliser expected_type='array' dans la requête au lieu."

    def _handle_check_json_keys(self, step: dict, result: TestResult):
        """Vérifier que la réponse JSON contient les clés requises."""
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        if not self._last_json or not isinstance(self._last_json, dict):
            result.status = "FAIL"
            result.message = f"La réponse n'est pas un objet JSON"
            return

        required_keys = step.get("keys", [])
        missing_keys = [k for k in required_keys if k not in self._last_json]

        if missing_keys:
            result.status = "FAIL"
            result.message = f"Clés manquantes: {', '.join(missing_keys)}"
        else:
            result.status = "PASS"
            result.message = f"Toutes les clés requises présentes: {', '.join(required_keys)} ✓"

    def _handle_check_content_type(self, step: dict, result: TestResult):
        """Vérifier que le Content-Type de la réponse correspond à celui attendu."""
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente"
            return

        expected_content_type = step.get("content_type", "application/json")
        actual_content_type = self._last_response.headers.get("Content-Type", "")

        if expected_content_type.lower() in actual_content_type.lower():
            result.status = "PASS"
            result.message = f"Content-Type correct: {actual_content_type} ✓"
        else:
            result.status = "FAIL"
            result.message = f"Content-Type attendu '{expected_content_type}', obtenu '{actual_content_type}'"

    def _handle_load_test(self, step: dict, result: TestResult):
        """Send concurrent requests to test endpoint throughput and latency."""
        endpoint = step.get("endpoint", "/")
        concurrent_users = step.get("concurrent_users", 10)
        total_requests = step.get("total_requests", 50)
        method = step.get("method", "GET").upper()
        data = step.get("data")
        ramp_up = step.get("ramp_up", True)  # Progressive load by default
        
        # Validate parameters
        if concurrent_users > 100:
            result.status = "FAIL"
            result.message = f"concurrent_users {concurrent_users} exceeds max 100"
            return
        
        if concurrent_users > 50:
            result.message = f"⚠️ Warning: Testing with {concurrent_users} concurrent users"
        
        latencies = []
        errors = 0
        successes = 0
        
        def make_single_request():
            try:
                start = time.time()
                resp = self._make_request(method, endpoint, data=data, 
                                        follow_redirects=False)
                latency = (time.time() - start) * 1000  # ms
                latencies.append(latency)
                
                if resp.status_code < 400:
                    return True
                else:
                    return False
            except Exception:
                return False
        
        # Execute load test with optional ramp-up
        start_total = time.time()
        
        if ramp_up and total_requests > 5:
            # Ramp-up mode: progressive load increase
            # Divide requests into phases
            num_phases = min(5, max(2, total_requests // 10))  # 2-5 phases
            requests_per_phase = total_requests // num_phases
            
            for phase in range(num_phases):
                # Progressive user count: start low, increase gradually
                phase_users = max(1, int(concurrent_users * (phase + 1) / num_phases))
                phase_requests = requests_per_phase if phase < num_phases - 1 else (total_requests - phase * requests_per_phase)
                
                with ThreadPoolExecutor(max_workers=phase_users) as executor:
                    futures = [executor.submit(make_single_request) for _ in range(phase_requests)]
                    
                    for future in as_completed(futures):
                        if future.result():
                            successes += 1
                        else:
                            errors += 1
                
                # Small pause between phases (except last) to prevent overwhelming
                if phase < num_phases - 1:
                    time.sleep(0.5)
        else:
            # Direct mode: all requests at once (original behavior)
            with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
                futures = [executor.submit(make_single_request) for _ in range(total_requests)]
                
                for future in as_completed(futures):
                    if future.result():
                        successes += 1
                    else:
                        errors += 1
        
        total_duration = (time.time() - start_total) * 1000  # ms
        
        # Calculate percentiles
        if latencies:
            latencies.sort()
            p50 = statistics.median(latencies)
            p95 = latencies[int(len(latencies) * 0.95)] if len(latencies) > 1 else latencies[0]
            p99 = latencies[int(len(latencies) * 0.99)] if len(latencies) > 1 else latencies[0]
            min_lat = min(latencies)
            max_lat = max(latencies)
        else:
            p50 = p95 = p99 = min_lat = max_lat = 0
        
        error_rate = (errors / total_requests * 100) if total_requests > 0 else 0
        success_rate = (successes / total_requests * 100) if total_requests > 0 else 0
        
        # Generate metrics
        result.load_metrics = {
            "endpoint": endpoint,
            "method": method,
            "total_requests": total_requests,
            "concurrent_users": concurrent_users,
            "successes": successes,
            "errors": errors,
            "success_rate": success_rate,
            "error_rate": error_rate,
            "total_duration_ms": total_duration,
            "latencies": {
                "min_ms": min_lat,
                "p50_ms": p50,
                "p95_ms": p95,
                "p99_ms": p99,
                "max_ms": max_lat,
            }
        }
        
        # Determine pass/fail based on thresholds
        max_error_rate = step.get("thresholds", {}).get("max_error_rate", 5.0)
        max_p95 = step.get("thresholds", {}).get("max_p95_ms", 1000)
        
        if error_rate > max_error_rate:
            result.status = "FAIL"
            result.message = f"Error rate {error_rate:.1f}% exceeds threshold {max_error_rate}%"
        elif p95 > max_p95:
            result.status = "FAIL"
            result.message = f"P95 latency {p95:.0f}ms exceeds threshold {max_p95}ms"
        else:
            result.status = "PASS"
            result.message = (
                f"Load test passed: {successes}/{total_requests} requests successful, "
                f"P95={p95:.0f}ms, P99={p99:.0f}ms, "
                f"error_rate={error_rate:.1f}% ✓"
            )

    def _try_parse_json(self, response: requests.Response):
        """Tente de parser la réponse en JSON."""
        try:
            content_type = response.headers.get("Content-Type", "")
            if "json" in content_type or response.text.strip().startswith("{"):
                self._last_json = response.json()
            else:
                self._last_json = None
        except Exception:
            self._last_json = None

    def check_connectivity(self) -> Tuple[bool, str]:
        """Vérifie que l'application cible est accessible."""
        try:
            resp = self._make_request("GET", "/", follow_redirects=True)
            return True, f"Application accessible (HTTP {resp.status_code})"
        except requests.exceptions.ConnectionError:
            return False, f"Impossible de se connecter à {self.base_url}"
        except requests.exceptions.Timeout:
            return False, f"Timeout lors de la connexion à {self.base_url}"
        except Exception as e:
            return False, f"Erreur : {str(e)}"

    # ── Flux d'authentification automatique (OpenAPI) ───────────────────────

    def run_auth_flow(
        self,
        auth_routes: dict,
        agent=None,
        api_model: dict = None,
        app_context: str = '',
        max_attempts: int = 3,
        credentials: dict = None
    ) -> dict:
        """
        Exécute le flux d'authentification avec jusqu'à max_attempts tentatives.
        Analyse les erreurs pour adapter la stratégie entre tentatives.
        
        Signature rétro-compatible :
        - Ancien : run_auth_flow(auth_routes, credentials)
        - Nouveau : run_auth_flow(auth_routes, agent, api_model, app_context, max_attempts)
        
        Args:
            auth_routes: Dict from detect_auth_routes()
            agent: GeminiAgent instance (opcional)
            api_model: Résultat de analyze_api_model() (optional)
            app_context: Contexte de l'API
            max_attempts: Nombre de tentatives max
            credentials: (Rétro-compat) Credentials pré-générés
            
        Returns:
            {
              'success': bool,
              'token': str | None,
              'token_type': 'Bearer' | str,
              'error': str | None,
              'attempts': int
            }
        """
        import json
        
        # Rétro-compatibilité : ancien format run_auth_flow(auth_routes, credentials)
        if isinstance(agent, dict) and api_model is None and credentials is None:
            credentials = agent
            agent = None
        
        last_error = None
        
        user_provided_credentials = credentials is not None

        for attempt in range(1, max_attempts + 1):
            # Générer de nouveaux credentials seulement quand l'utilisateur n'en a pas fourni
            if credentials is None:
                if agent and api_model:
                    credentials = agent.generate_test_credentials(
                        api_model=api_model,
                        app_context=app_context,
                        attempt=attempt
                    )
                else:
                    # Fallback rétro-compatible si pas d'agent
                    return self._try_auth_once_simple(auth_routes, credentials, attempt)

            # Pour credentials fournis par l'utilisateur, on ne génère pas de nouvelles données auto
            if user_provided_credentials:
                result = self._try_auth_once(auth_routes, credentials, attempt)
            else:
                result = self._try_auth_once(auth_routes, credentials, attempt)

            if result['success']:
                result['attempts'] = attempt
                return result

            last_error = result.get('error', '')

            # Analyser l'erreur pour adapter la stratégie
            strategy = self._analyze_auth_error(result)

            if user_provided_credentials:
                # Si on a des credentials explicitement fournis, ne pas repartir sur Gemini
                if strategy == 'retry_existing':
                    result = self._try_login_only(auth_routes, credentials)
                    result['attempts'] = attempt
                    return result
                result['attempts'] = attempt
                return result

            if strategy == 'stop':
                # Erreur non récupérable
                break
            elif strategy == 'retry_existing':
                # L'utilisateur existe déjà (409) → tenter login direct
                result = self._try_login_only(auth_routes, credentials)
                if result['success']:
                    result['attempts'] = attempt
                    return result
            # else : retry_new_data → régénérer au prochain tour

            credentials = None  # Régénérer à la prochaine itération
        
        # Toutes les tentatives échouées
        return {
            'success': False,
            'token': None,
            'token_type': 'Bearer',
            'error': f"Auth échouée après {max_attempts} tentatives. Dernière erreur : {last_error}",
            'attempts': max_attempts
        }

    def _try_auth_once(self, auth_routes: dict, credentials: dict, attempt: int = 1) -> dict:
        """Tente une fois le flux register → login et retourne les résultats détaillés."""
        import json
        
        result = {
            'success': False,
            'token': None,
            'token_type': 'Bearer',
            'register_result': None,
            'login_result': None,
            'register_status': None,
            'error': None
        }
        
        register_route = auth_routes.get('register')
        login_route = auth_routes.get('login')
        
        if not login_route:
            result['error'] = 'Route login non détectée'
            return result
        
        # Register
        if register_route:
            register_step = {
                'action': f"{register_route['method']}_REQUEST",
                'endpoint': register_route['path'],
                'body': credentials.get('register_body', {}),
                'description': f"Register new user at {register_route['path']}"
            }
            reg_result = self._execute_step(register_step)
            reg_result_dict = self._to_dict_safe(reg_result)
            result['register_result'] = reg_result_dict
            result['register_status'] = reg_result_dict.get('response_status') or reg_result_dict.get('status_code')
        
        # Login
        login_step = {
            'action': f"{login_route['method']}_REQUEST",
            'endpoint': login_route['path'],
            'body': credentials.get('login_body', {}),
            'form_data': False, 
            'description': f"Login at {login_route['path']}"
        }
        login_result = self._execute_step(login_step)
        login_result_dict = self._to_dict_safe(login_result)
        result['login_result'] = login_result_dict

        status_code = login_result_dict.get('response_status') or login_result_dict.get('status_code', 0)
        
        # Préférer le JSON déjà parsé (ou la méthode json())
        if self._last_json is not None:
            response_body = self._last_json
        elif self._last_response is not None:
            try:
                response_body = self._last_response.json()
            except Exception:
                response_body = {}
        else:
            response_body = {}
        
        if status_code not in (200, 201):
            result['error'] = f"Login HTTP {status_code}"
            return result
        
        # Extraction du token
        try:
            if isinstance(response_body, str):
                try:
                    body = json.loads(response_body)
                except Exception:
                    body = {}
            elif isinstance(response_body, dict):
                body = response_body
            else:
                body = {}
            
            # Chercher le token
            token_keys = ['access_token', 'token', 'jwt', 'accessToken',
                          'id_token', 'auth_token', 'bearer_token', 'Authorization',
                          'access']  # simplejwt returns {"access": "eyJ..."}
            token = None
            for key in token_keys:
                if key in body:
                    token = body[key]
                    break
            
            # Chercher dans structures imbriquées
            if not token:
                for value in body.values():
                    if isinstance(value, dict):
                        for key in token_keys:
                            if key in value:
                                token = value[key]
                                break
            
            # Chercher JWT par pattern
            if not token:
                for key, value in body.items():
                    if isinstance(value, str) and value.startswith('eyJ'):
                        token = value
                        break
            
            if token:
                result['success'] = True
                result['token'] = token
                result['token_type'] = body.get('token_type', 'Bearer')
                self._inject_bearer_token(token)
            else:
                result['error'] = f"Token non trouvé. Clés : {list(body.keys())}"
        
        except (json.JSONDecodeError, AttributeError, TypeError) as e:
            result['error'] = f"Parse réponse login : {e}"
        
        return result

    def _try_auth_once_simple(self, auth_routes: dict, credentials: dict, attempt: int = 1) -> dict:
        """Rétro-compatibilité : ancienne implémentation simple pour credentials pré-générés."""
        result = {
            'success': False,
            'token': None,
            'token_type': 'Bearer',
            'register_result': None,
            'login_result': None,
            'error': None,
            'attempts': attempt
        }
        
        register_route = auth_routes.get('register')
        login_route = auth_routes.get('login')
        
        if not login_route:
            result['error'] = 'Route de login non détectée dans la spec'
            return result
        
        # Register
        if register_route:
            register_step = {
                'action': f"{register_route['method']}_REQUEST",
                'endpoint': register_route['path'],
                'body': credentials.get('register_body', {}),
                'description': f"Register at {register_route['path']}"
            }
            reg_result = self._execute_step(register_step)
            result['register_result'] = reg_result.to_dict()
        
        # Login
        login_step = {
            'action': f"{login_route['method']}_REQUEST",
            'endpoint': login_route['path'],
            'body': credentials.get('login_body', {}),
            'form_data': False, 
            'description': f"Login at {login_route['path']}"
        }
        login_result = self._execute_step(login_step)
        login_result_dict = self._to_dict_safe(login_result)
        result['login_result'] = login_result_dict
        
        status_code = login_result_dict.get('response_status') or login_result_dict.get('status_code', 0)
        
        if self._last_json is not None:
            response_body = self._last_json
        elif self._last_response is not None:
            try:
                response_body = self._last_response.json()
            except Exception:
                response_body = {}
        else:
            response_body = {}
        
        if status_code not in (200, 201):
            result['error'] = f"Login échoué : HTTP {status_code}"
            return result
        
        # Extraction du token (ancien code)
        import json
        try:
            if isinstance(response_body, str):
                try:
                    body = json.loads(response_body)
                except Exception:
                    body = {}
            elif isinstance(response_body, dict):
                body = response_body
            else:
                body = {}
            
            token_keys = ['access_token', 'token', 'jwt', 'accessToken',
                          'id_token', 'auth_token', 'bearer_token',
                          'access']  # simplejwt returns {"access": "eyJ..."}
            token = None
            for key in token_keys:
                if key in body:
                    token = body[key]
                    break
            
            if not token:
                for value in body.values():
                    if isinstance(value, dict):
                        for key in token_keys:
                            if key in value:
                                token = value[key]
                                break
            
            if token:
                result['success'] = True
                result['token'] = token
                result['token_type'] = body.get('token_type', 'Bearer')
                self._inject_bearer_token(token)
            else:
                result['error'] = f"Token non trouvé. Clés : {list(body.keys())}"
        
        except (json.JSONDecodeError, AttributeError, TypeError) as e:
            result['error'] = f"Impossible de parser la réponse login : {e}"
        
        return result

    def _try_login_only(self, auth_routes: dict, credentials: dict) -> dict:
        """Tente uniquement le login sans register."""
        import json
        login_route = auth_routes.get('login')
        if not login_route:
            return {'success': False, 'error': 'No login route'}
        
        login_step = {
            'action': f"{login_route['method']}_REQUEST",
            'endpoint': login_route['path'],
            'body': credentials.get('login_body', {}),
            'form_data': False, 
            'description': f"Login-only at {login_route['path']}"
        }
        result = self._execute_step(login_step)
        
        if result.response_status in (200, 201):
            response_body = self._last_response.text if self._last_response else ''
            try:
                if isinstance(response_body, str):
                    body = json.loads(response_body)
                else:
                    body = response_body or {}
                
                token_keys = ['access_token', 'token', 'jwt', 'accessToken',
                              'id_token', 'auth_token', 'bearer_token',
                              'access']  # simplejwt returns {"access": "eyJ..."}
                token = None
                for key in token_keys:
                    if key in body:
                        token = body[key]
                        break
                
                if not token:
                    for value in body.values():
                        if isinstance(value, dict):
                            for key in token_keys:
                                if key in value:
                                    token = value[key]
                                    break
                
                if token:
                    self._inject_bearer_token(token)
                    return {
                        'success': True,
                        'token': token,
                        'token_type': body.get('token_type', 'Bearer'),
                        'error': None
                    }
                
                return {'success': False, 'error': f"Token not found. Keys: {list(body.keys())}"}
            
            except (json.JSONDecodeError, AttributeError, TypeError) as e:
                return {'success': False, 'error': f"Parse error: {e}"}
        
        return {'success': False, 'error': f"Login-only HTTP {result.response_status}"}

    def _analyze_auth_error(self, result: dict) -> str:
        """
        Analyse le résultat d'une tentative d'auth et retourne la stratégie.
        
        Returns:
            'retry_new_data' → régénérer de nouvelles données
            'retry_existing' → l'utilisateur existe, tenter login direct
            'stop' → erreur non récupérable
        """
        reg_status = result.get('register_status')  # None si pas de route register
        login_result = result.get('login_result', {})
        login_status = login_result.get('response_status', 0) if login_result else 0

        # ── Pas de route register (None) → login direct ─────────────────────
        if reg_status is None:
            return 'retry_existing'

        # ── User existe déjà → login direct ────────────────────────────────
        if reg_status == 409:
            return 'retry_existing'

        # ── Route register absente → login direct ───────────────────────────
        if reg_status == 404:
            return 'retry_existing'

        # ── Register → données invalides → essayer login quand même ────────
        # (user peut déjà exister, ou register non requis)
        if reg_status in (400, 422):
            return 'retry_existing'

        # ── Register → erreur serveur → stop ────────────────────────────────
        if reg_status == 500:
            return 'stop'

        # ── Login → erreurs spécifiques ─────────────────────────────────────
        if login_status in (404, 500, 429):
            return 'stop'

        if login_status in (400, 422):
            return 'retry_new_data'

        # ── Register OK mais login raté → régénérer ─────────────────────────
        if reg_status in (200, 201) and login_status == 401:
            return 'retry_new_data'

        return 'retry_new_data'

    def inject_token(self, token: str, auth_scheme: dict = None) -> dict:
        """
        Injecte le token d'authentification de manière intelligente.
        Adapte l'injection selon le schéma d'authentification détecté.
        
        Supporte: Bearer, API Key (header/query), Basic Auth, OAuth2, Custom headers
        
        Args:
            token: Le token/clé d'authentification à injecter
            auth_scheme: Dict retourné par detect_auth_scheme():
                {
                    'type': 'bearer' | 'api_key' | 'basic' | 'oauth2' | 'custom' | 'none',
                    'location': 'header' | 'query' | 'cookie',
                    'header_name': 'Authorization',
                    'prefix': 'Bearer',
                    ...
                }
            
        Returns:
            {
                'success': bool,
                'method': str (type of auth injected),
                'location': str,
                'message': str
            }
        """
        if not token:
            return {
                'success': False,
                'method': 'none',
                'location': None,
                'message': 'Token is empty'
            }
        
        # Default to Bearer if no scheme provided
        if auth_scheme is None:
            auth_scheme = {
                'type': 'bearer',
                'location': 'header',
                'header_name': 'Authorization',
                'prefix': 'Bearer',
            }
        
        try:
            auth_type = (auth_scheme.get('type') or 'bearer').lower()
            location = (auth_scheme.get('location') or 'header').lower()
            header_name = auth_scheme.get('header_name', 'Authorization')
            prefix = auth_scheme.get('prefix', '')
            
            # ─ BEARER TOKEN (JWT, OAuth2, etc.) ─────────────────────────────
            if auth_type in ('bearer', 'oauth2', 'openid', 'custom'):
                if prefix:
                    value = f"{prefix} {token}".strip()
                else:
                    value = token
                
                self._default_headers[header_name] = value
                self.session.headers.update(self._default_headers)
                
                token_preview = (token[:20] + '...') if len(token) > 20 else token
                return {
                    'success': True,
                    'method': auth_type,
                    'location': f'header:{header_name}',
                    'message': f'Injected {auth_type} token into {header_name}: {token_preview}'
                }
            
            # ─ API KEY ───────────────────────────────────────────────────────
            elif auth_type == 'api_key':
                if location == 'query':
                    # Stocker pour injection en query param à chaque requête
                    param_name = auth_scheme.get('param_name') or auth_scheme.get('header_name', 'api_key')
                    self._query_auth_params[param_name] = token
                    return {
                        'success': True,
                        'method': 'api_key_query',
                        'location': f'query:{param_name}',
                        'message': f'API Key stored for query param injection: {param_name}'
                    }
                else:
                    self._default_headers[header_name] = token
                    self.session.headers.update(self._default_headers)
                    return {
                        'success': True,
                        'method': 'api_key',
                        'location': f'header:{header_name}',
                        'message': f'Injected API Key into header: {header_name}'
                    }
            
            # ─ BASIC AUTH ────────────────────────────────────────────────────
            elif auth_type == 'basic':
                # token format: "username:password" or base64 encoded
                import base64
                if ':' in token and not token.startswith('Basic '):
                    # Encode it
                    encoded = base64.b64encode(token.encode()).decode()
                else:
                    encoded = token
                
                self._default_headers['Authorization'] = f"Basic {encoded}"
                self.session.headers.update(self._default_headers)
                
                return {
                    'success': True,
                    'method': 'basic',
                    'location': 'header:Authorization',
                    'message': 'Injected Basic authentication'
                }
            
            # ─ QUERY TOKEN (token passé en query param, pattern custom) ──────────
            elif auth_type in ('query_token', 'query'):
                param_name = auth_scheme.get('param_name') or auth_scheme.get('header_name', 'token')
                self._query_auth_params[param_name] = token
                token_preview = (token[:20] + '...') if len(token) > 20 else token
                return {
                    'success': True,
                    'method': 'query_token',
                    'location': f'query:{param_name}',
                    'message': f'Token stored for query param injection: ?{param_name}={token_preview}'
                }
            
            # ─ NONE / DEFAULT ────────────────────────────────────────────────
            else:
                # Default: treat as Bearer
                self._default_headers['Authorization'] = f"Bearer {token}"
                self.session.headers.update(self._default_headers)
                return {
                    'success': True,
                    'method': 'auto',
                    'location': 'header:Authorization',
                    'message': f'Injected token (auto-detected): Bearer'
                }
        
        except Exception as e:
            return {
                'success': False,
                'method': auth_scheme.get('type', 'unknown'),
                'location': None,
                'message': f'Error injecting token: {str(e)[:200]}'
            }

    def _inject_bearer_token(self, token: str) -> None:
        """
        DEPRECATED: Use inject_token() instead.
        Injecte le token JWT dans les headers par défaut du TestExecutor.
        Tous les appels suivants incluront automatiquement Authorization.
        
        Args:
            token: Le JWT à injecter
        """
        self._default_headers['Authorization'] = f"Bearer {token}"

    def _build_headers(self) -> dict:
        """
        Construit les headers HTTP en fusionnant les headers de base
        avec les headers dynamiques (notamment Authorization si JWT injecté).
        
        Returns:
            dict: Headers complets
        """
        headers = {
            'Content-Type': 'application/json',
            'Accept':       'application/json',
        }

        # Fusionner avec les headers dynamiques (dont Authorization)
        if self._default_headers:
            headers.update(self._default_headers)

        return headers


# ═══════════════════════════════════════════════════════════════════════
#          WEIGHTED TEST SCORING (NIST-BASED) - TASK 4
# ═══════════════════════════════════════════════════════════════════════

def calculate_weighted_test_score(results: list) -> dict:
    """
    Calcule le score pondéré selon NIST.
    
    Poids:
    - CRITICAL: 50% du score
    - HIGH: 30%
    - MEDIUM: 15%
    - LOW: 5%
    
    Args:
        results: List of TestResult objects (or dicts with to_dict() method)
        
    Returns:
        dict: {
            "score": int (0-100),
            "pass_rate": float,
            "by_severity": dict,
            "total_tests": int
        }
    """
    severity_weights = {
        "CRITICAL": 0.50,
        "HIGH": 0.30,
        "MEDIUM": 0.15,
        "LOW": 0.05,
        "INFO": 0.0
    }
    
    # Convert TestResult objects to dicts if needed
    results_dict = []
    for result in results:
        if hasattr(result, 'to_dict'):
            results_dict.append(result.to_dict())
        else:
            results_dict.append(result)
    
    by_severity = {}
    for result in results_dict:
        severity = result.get("severity", "LOW")
        if severity not in by_severity:
            by_severity[severity] = {"pass": 0, "fail": 0, "total": 0}
        
        by_severity[severity]["total"] += 1
        if result.get("status") == "PASS":
            by_severity[severity]["pass"] += 1
        else:
            by_severity[severity]["fail"] += 1
    
    # Calculer score pondéré
    weighted_score = 0.0
    for severity in severity_weights:
        if severity not in by_severity:
            continue
        
        stats = by_severity[severity]
        if stats["total"] == 0:
            continue
        
        pass_rate = stats["pass"] / stats["total"]
        weight = severity_weights[severity]
        weighted_score += weight * pass_rate
    
    # Score 0-100
    final_score = int(weighted_score * 100)
    
    # Calculate overall pass rate
    total_pass = sum(1 for r in results_dict if r.get("status") == "PASS")
    total_tests = len(results_dict)
    overall_pass_rate = total_pass / total_tests if total_tests > 0 else 0.0
    
    return {
        "score": final_score,
        "pass_rate": overall_pass_rate,
        "by_severity": by_severity,
        "total_tests": total_tests,
    }