"""
core/test_executor.py
Exécuteur de tests HTTP - interprète et exécute les étapes de test générées par Gemini.
"""

import time
import requests
from typing import Optional, Callable
from urllib.parse import urljoin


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

    def to_dict(self) -> dict:
        return {
            "step": self.step,
            "action": self.action,
            "description": self.description,
            "status": self.status,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "response_status": self.response_status,
        }

    def __repr__(self):
        icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️", "PENDING": "⏳", "SKIP": "⏭️"}.get(self.status, "?")
        return f"{icon} Étape {self.step} [{self.action}]: {self.description} — {self.message}"


class TestExecutor:
    """Exécute les plans de test HTTP sur une application cible."""

    def __init__(self, base_url: str, timeout: int = 10, verify_ssl: bool = False):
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
            "CHECK_STATUS": self._handle_check_status,
            "CHECK_CONTENT": self._handle_check_content,
            "CHECK_JSON_KEY": self._handle_check_json_key,
            "CHECK_HEADER": self._handle_check_header,
            "CHECK_REDIRECT": self._handle_check_redirect,
            "ASSERT_NOT_CONTAINS": self._handle_assert_not_contains,
        }

        handler = handlers.get(action)
        if not handler:
            result.status = "SKIP"
            result.message = f"Action inconnue '{action}'"
            return

        handler(step_def, result)

    # ─── Handlers ────────────────────────────────────────────────────────────

    def _handle_get(self, step: dict, result: TestResult):
        endpoint = step.get("endpoint", "/")
        resp = self._make_request("GET", endpoint)
        self._last_response = resp
        self._try_parse_json(resp)
        result.status = "PASS"
        result.response_status = resp.status_code
        result.message = f"GET {endpoint} → {resp.status_code}"

    def _handle_post(self, step: dict, result: TestResult):
        endpoint = step.get("endpoint", "/")
        data = step.get("data", {})
        resp = self._make_request("POST", endpoint, data=data)
        self._last_response = resp
        self._try_parse_json(resp)
        result.status = "PASS"
        result.response_status = resp.status_code
        result.message = f"POST {endpoint} → {resp.status_code}"

    def _handle_put(self, step: dict, result: TestResult):
        endpoint = step.get("endpoint", "/")
        data = step.get("data", {})
        resp = self._make_request("PUT", endpoint, data=data)
        self._last_response = resp
        self._try_parse_json(resp)
        result.status = "PASS"
        result.response_status = resp.status_code
        result.message = f"PUT {endpoint} → {resp.status_code}"

    def _handle_delete(self, step: dict, result: TestResult):
        endpoint = step.get("endpoint", "/")
        resp = self._make_request("DELETE", endpoint)
        self._last_response = resp
        result.status = "PASS"
        result.response_status = resp.status_code
        result.message = f"DELETE {endpoint} → {resp.status_code}"

    def _handle_check_status(self, step: dict, result: TestResult):
        if not self._last_response:
            result.status = "ERROR"
            result.message = "Aucune requête précédente à vérifier"
            return

        expected = step.get("expected_status", 200)
        actual = self._last_response.status_code
        result.response_status = actual

        if actual == expected:
            result.status = "PASS"
            result.message = f"Code HTTP {actual} = {expected} ✓"
        else:
            result.status = "FAIL"
            result.message = f"Code HTTP {actual} ≠ {expected} attendu"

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