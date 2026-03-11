"""
core/test_executor.py
Exécuteur de tests HTTP - interprète et exécute les étapes de test générées par Gemini.
"""

import time
import requests
import statistics
from typing import Optional, Callable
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
        self.message = ""
        self.duration_ms = 0
        self.response_status = None
        self.response_body = None
        self.load_metrics = None  # Optional[dict] for LOAD_TEST results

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
        
        # Auth support
        self._auth_manager: Optional[AuthManager] = None
        self._auth_report: Optional[dict] = None
        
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

    def _make_request(self, method: str, endpoint: str, data: dict = None, 
                      headers: dict = None, follow_redirects: bool = True) -> requests.Response:
        url = self._build_url(endpoint)
        kwargs = {
            "timeout": self.timeout,
            "verify": self.verify_ssl,
            "allow_redirects": follow_redirects,
        }
        if headers:
            kwargs["headers"] = headers
        if data:
            if isinstance(data, dict):
                # Essayer JSON d'abord, puis form data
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
        data = step.get("body") or step.get("data")  # Support both 'body' et 'data'
        
        resp = self._make_request(method, endpoint, data=data)
        self._last_response = resp
        self._try_parse_json(resp)
        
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

    def check_connectivity(self) -> tuple[bool, str]:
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