"""
core/sentinel.py
Mode Sentinelle — Détection de régressions silencieuses.
Compare les résultats actuels à une baseline sauvegardée et alerte sur les dérives.
"""

import os
import json
import hashlib
import time
from datetime import datetime
from typing import Optional, Callable


BASELINE_DIR = "qa_baselines"

# Seuils de détection de régression
THRESHOLDS = {
    # Performance — dégradation
    "perf_degradation_pct": 100,     # alerte si temps doublé (+100%)
    "perf_min_ms": 50,               # ignorer si baseline < 50ms
                                      # (bruit réseau sur serveur local)
    # Performance — amélioration
    "perf_improvement_pct": 40,      # info si amélioration > 40%
    "perf_improvement_min_ms": 50,   # ignorer si baseline < 50ms

    # Structure de réponse
    "response_size_change_pct": 50,  # alerte si taille change > 50%
    "new_json_keys_pct": 20,         # info si > 20% nouvelles clés
    "missing_json_keys": 1,          # alerte dès 1 clé disparue
}

# ─── Guide des seuils ──────────────────────────────────────────────────────
#
# perf_min_ms (défaut: 50ms)
#   Les endpoints qui répondent en < 50ms sur un serveur local
#   sont soumis à des variations de ±10ms dues au bruit réseau
#   et au scheduling OS. Ces variations ne reflètent pas une
#   vraie régression de performance.
#   → Augmenter à 100ms pour des APIs cloud/prod avec latence réseau.
#
# perf_degradation_pct (défaut: 100%)
#   Alerte uniquement si le temps de réponse a doublé.
#   Exemples de vraies régressions :
#     50ms → 120ms  (+140%) ✓ alerte
#     200ms → 450ms (+125%) ✓ alerte
#     6ms → 8ms      (+33%) ✗ bruit réseau, pas d'alerte
#
# perf_improvement_pct (défaut: 40%)
#   Une amélioration > 40% sur un endpoint qui prenait > 50ms
#   peut indiquer que l'endpoint retourne des données incomplètes
#   (ex: pagination cassée, cache mal invalidé, erreur silencieuse).
#   → Mérite une investigation même si ce n'est pas une dégradation.
# ───────────────────────────────────────────────────────────────────────────


class BaselineSnapshot:
    """Snapshot d'une exécution de tests sauvegardée comme référence."""

    def __init__(self, base_url: str, plan_title: str):
        self.base_url = base_url
        self.plan_title = plan_title
        self.created_at = datetime.now().isoformat()
        self.steps: list[dict] = []

    def add_step(self, endpoint: str, method: str, status_code: int,
                 duration_ms: int, body_size: int, json_keys: list,
                 response_snippet: str = ""):
        self.steps.append({
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "body_size": body_size,
            "json_keys": sorted(json_keys),
            "response_snippet": response_snippet[:200],
        })

    def to_dict(self) -> dict:
        return {
            "base_url": self.base_url,
            "plan_title": self.plan_title,
            "created_at": self.created_at,
            "steps": self.steps,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BaselineSnapshot":
        snap = cls(data["base_url"], data["plan_title"])
        snap.created_at = data.get("created_at", "")
        snap.steps = data.get("steps", [])
        return snap


class Regression:
    """Représente une régression détectée."""

    TYPES = {
        "STATUS_CHANGE": "Changement de code HTTP",
        "PERF_DEGRADATION": "Dégradation de performance",
        "PERF_IMPROVEMENT": "Amélioration de performance",
        "JSON_KEY_MISSING": "Clé JSON disparue",
        "JSON_KEY_ADDED": "Nouvelle clé JSON (breaking change possible)",
        "SIZE_ANOMALY": "Anomalie de taille de réponse",
        "NEW_ENDPOINT": "Nouveau endpoint non baseline",
        "REMOVED_ENDPOINT": "Endpoint baseline disparu",
    }

    def __init__(self, reg_type: str, endpoint: str, severity: str,
                 baseline_val, current_val, details: str = ""):
        self.type = reg_type
        self.endpoint = endpoint
        self.severity = severity  # CRITICAL | WARNING | INFO
        self.baseline_val = baseline_val
        self.current_val = current_val
        self.details = details
        self.label = self.TYPES.get(reg_type, reg_type)

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "label": self.label,
            "endpoint": self.endpoint,
            "severity": self.severity,
            "baseline": str(self.baseline_val),
            "current": str(self.current_val),
            "details": self.details,
        }


class SentinelRunner:
    """
    Lance des tests HTTP et compare à une baseline pour détecter les régressions.
    
    Workflow :
    1. Première exécution : sauvegarde une baseline
    2. Exécutions suivantes : compare et détecte les dérives
    """

    def __init__(self, base_url: str, baseline_name: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.baseline_name = baseline_name or self._url_to_name(base_url)
        self.baseline_path = os.path.join(BASELINE_DIR, f"{self.baseline_name}.json")
        os.makedirs(BASELINE_DIR, exist_ok=True)

    def _url_to_name(self, url: str) -> str:
        clean = url.replace("http://", "").replace("https://", "").replace("/", "_")
        return hashlib.md5(clean.encode()).hexdigest()[:12]

    def has_baseline(self) -> bool:
        return os.path.exists(self.baseline_path)

    def load_baseline(self) -> Optional[BaselineSnapshot]:
        if not self.has_baseline():
            return None
        with open(self.baseline_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return BaselineSnapshot.from_dict(data)

    def save_baseline(self, snapshot: BaselineSnapshot):
        with open(self.baseline_path, "w", encoding="utf-8") as f:
            json.dump(snapshot.to_dict(), f, indent=2, ensure_ascii=False)

    def delete_baseline(self):
        if self.has_baseline():
            os.remove(self.baseline_path)

    def run_with_sentinel(self, test_plan: dict,
                          progress_callback: Optional[Callable] = None,
                          auth_routes: Optional[dict] = None,
                          api_model: Optional[dict] = None,
                          agent = None,
                          spec: Optional[dict] = None,
                          parser = None) -> dict:
        """
        Exécute les tests et retourne un rapport complet avec détection de régressions.
        
        ✅ Version 2.0 : Support authentification avant baseline
        
        Args:
            test_plan: Plan de test généré
            progress_callback: Callback de progression
            auth_routes: Routes d'authentification détectées
            api_model: Modèle d'API analysé
            agent: GeminiAgent instance
            spec: Spec OpenAPI complète
            parser: OpenAPIParser instance
        
        Returns:
            dict avec keys: results, regressions, snapshot, baseline_info, summary
        """
        # Import local pour éviter les dépendances circulaires
        import requests
        from urllib.parse import urljoin
        from core.test_executor import TestExecutor

        steps = test_plan.get("steps", [])
        total = len(steps)
        current_snapshot = BaselineSnapshot(self.base_url, test_plan.get("scenario_title", ""))
        results = []

        # ─ PHASE 1: AUTHENTIFICATION AVANT LA BASELINE ─────────────────────
        # Même logique que /run/openapi
        session = requests.Session()
        session.headers.update({"User-Agent": "QA-Gemini-Sentinel/1.0"})
        
        if auth_routes and auth_routes.get('login') and api_model and parser:
            # Créer executor temporaire pour l'authentification
            temp_executor = TestExecutor(self.base_url)
            
            try:
                # Exécuter le flux d'authentification intelligent
                auth_result = temp_executor.run_auth_flow(
                    auth_routes=auth_routes,
                    agent=agent,
                    api_model=api_model,
                    app_context=spec.get('info', {}).get('description', '') if spec else '',
                    max_attempts=3
                )
                
                # Si auth réussit, injecter le token
                if auth_result.get('success'):
                    try:
                        auth_scheme = parser.detect_auth_scheme(spec) if spec else {'type': 'bearer', 'location': 'header', 'header_name': 'Authorization', 'prefix': 'Bearer'}
                        injection_result = temp_executor.inject_token(
                            token=auth_result['token'],
                            auth_scheme=auth_scheme
                        )
                        
                        # Copier les headers authentifiés vers la session sentinel
                        session.headers.update(temp_executor.session.headers)
                        
                    except Exception as inject_err:
                        # Fallback: injection simple Bearer
                        session.headers['Authorization'] = f"Bearer {auth_result['token']}"
                
                else:
                    # Auth échouée - continuer quand même mais résultats seront compromis
                    pass
                    
            except Exception as auth_err:
                # Si l'auth échoue, continuer quand même (baseline sera sans auth)
                pass
            
            # ✂️ Exclure les routes d'authentification du plan
            # Parce qu'elles ont déjà été testées dans run_auth_flow()
            auth_endpoints = set()
            if auth_routes.get('register'):
                auth_endpoints.add(auth_routes['register']['path'].lower())
            if auth_routes.get('login'):
                auth_endpoints.add(auth_routes['login']['path'].lower())
            if auth_routes.get('refresh'):
                auth_endpoints.add(auth_routes['refresh']['path'].lower())
            
            # Filtrer les steps
            filtered_steps = []
            for step_def in steps:
                endpoint = step_def.get('endpoint', '').lower()
                # Vérifier si ce step est une route d'auth
                is_auth_route = any(
                    endpoint.startswith(auth_ep) or 
                    endpoint == auth_ep 
                    for auth_ep in auth_endpoints
                )
                if not is_auth_route:
                    filtered_steps.append(step_def)
            
            steps = filtered_steps
        
        # Mettre à jour le total après filtrage
        total = len(steps)
        
        last_response = None
        last_json = None

        for i, step_def in enumerate(steps):
            action = step_def.get("action", "")
            endpoint = step_def.get("endpoint", "/")
            start_ts = time.time()
            step_result = {
                "step": step_def.get("step", i + 1),
                "action": action,
                "description": step_def.get("description", ""),
                "status": "SKIP",
                "message": "",
                "duration_ms": 0,
                "response_status": None,
                "body_size": 0,
                "json_keys": [],
            }

            try:
                if action in ("GET_REQUEST", "POST_REQUEST", "PUT_REQUEST", "DELETE_REQUEST"):
                    method = action.replace("_REQUEST", "")
                    url = urljoin(self.base_url + "/", endpoint.lstrip("/"))
                    kwargs = {"timeout": 10, "verify": False, "allow_redirects": True}
                    if step_def.get("data") and action in ("POST_REQUEST", "PUT_REQUEST"):
                        kwargs["json"] = step_def["data"]

                    resp = session.request(method, url, **kwargs)
                    last_response = resp
                    duration_ms = int((time.time() - start_ts) * 1000)

                    # Extraction des métriques
                    body_size = len(resp.content)
                    json_keys = []
                    try:
                        body_json = resp.json()
                        json_keys = list(body_json.keys()) if isinstance(body_json, dict) else []
                        last_json = body_json
                    except Exception:
                        last_json = None

                    # Ajout au snapshot baseline
                    current_snapshot.add_step(
                        endpoint=endpoint,
                        method=method,
                        status_code=resp.status_code,
                        duration_ms=duration_ms,
                        body_size=body_size,
                        json_keys=json_keys,
                        response_snippet=resp.text[:200],
                    )

                    # FIX 1: Status basé sur le code HTTP (200-299 = PASS, autre = FAIL)
                    is_success = 200 <= resp.status_code < 300
                    step_result.update({
                        "status": "PASS" if is_success else "FAIL",
                        "response_status": resp.status_code,
                        "duration_ms": duration_ms,
                        "body_size": body_size,
                        "json_keys": json_keys,
                        "message": f"{method} {endpoint} → {resp.status_code} ({'✓' if is_success else '✗'}, {duration_ms}ms, {body_size}B)",
                    })

                elif action == "CHECK_STATUS":
                    if last_response:
                        expected = step_def.get("expected_status", 200)
                        actual = last_response.status_code
                        passed = actual == expected
                        step_result.update({
                            "status": "PASS" if passed else "FAIL",
                            "response_status": actual,
                            "message": f"HTTP {actual} {'= ✓' if passed else f'≠ {expected} ✗'}",
                        })
                    else:
                        step_result["status"] = "SKIP"
                        step_result["message"] = "Pas de réponse précédente à vérifier"

                elif action == "CHECK_CONTENT":
                    if last_response:
                        text = step_def.get("text", "")
                        found = text.lower() in last_response.text.lower()
                        step_result.update({
                            "status": "PASS" if found else "FAIL",
                            "message": f"'{text}' {'trouvé ✓' if found else 'introuvable ✗'}",
                        })
                    else:
                        step_result["status"] = "SKIP"
                        step_result["message"] = "Pas de réponse précédente à vérifier"

                elif action == "CHECK_JSON_KEY":
                    if last_json:
                        key = step_def.get("key", "")
                        present = key in last_json
                        step_result.update({
                            "status": "PASS" if present else "FAIL",
                            "message": f"Clé '{key}' {'présente ✓' if present else 'absente ✗'}",
                        })
                    else:
                        step_result["status"] = "SKIP"
                        step_result["message"] = "Pas de JSON précédent à analyser"

                else:
                    step_result["status"] = "SKIP"
                    step_result["message"] = f"Action '{action}' non supportée"

            except requests.exceptions.ConnectionError:
                step_result["status"] = "ERROR"
                step_result["message"] = "Connexion impossible"
            except Exception as e:
                step_result["status"] = "ERROR"
                step_result["message"] = str(e)[:100]

            step_result["duration_ms"] = step_result.get("duration_ms") or int((time.time() - start_ts) * 1000)
            results.append(step_result)

            if progress_callback:
                progress_callback(step_result, i + 1, total)

            time.sleep(0.05)

        # Comparaison avec baseline
        baseline = self.load_baseline()
        regressions = []
        baseline_info = None

        if baseline:
            baseline_info = {
                "exists": True,
                "created_at": baseline.created_at,
                "plan_title": baseline.plan_title,
                "steps_count": len(baseline.steps),
            }
            regressions = self._compare(baseline, current_snapshot)
        else:
            # Première exécution → sauvegarder comme baseline
            self.save_baseline(current_snapshot)
            baseline_info = {
                "exists": False,
                "message": "✅ Baseline créée — les prochaines exécutions seront comparées à cette référence.",
                "steps_count": len(current_snapshot.steps),
                "plan_title": current_snapshot.plan_title,
            }

        # Résumé
        passed = sum(1 for r in results if r.get("status") == "PASS")
        regressions_critical = [r for r in regressions if r.severity == "CRITICAL"]
        regressions_warnings = [r for r in regressions if r.severity == "WARNING"]

        summary = {
            "total_steps": len(results),
            "passed": passed,
            "failed": sum(1 for r in results if r.get("status") == "FAIL"),
            "errors": sum(1 for r in results if r.get("status") == "ERROR"),
            "regressions_total": len(regressions),
            "regressions_critical": len(regressions_critical),
            "regressions_warning": len(regressions_warnings),
            "health_status": self._compute_health(results, regressions),
        }

        return {
            "results": results,
            "regressions": [r.to_dict() for r in regressions],
            "snapshot": current_snapshot.to_dict(),
            "baseline_info": baseline_info,
            "summary": summary,
        }

    def _compare(self, baseline: BaselineSnapshot,
                 current: BaselineSnapshot) -> list[Regression]:
        """Compare le snapshot actuel à la baseline et retourne les régressions."""
        regressions = []
        baseline_steps = {s["endpoint"]: s for s in baseline.steps}
        current_steps = {s["endpoint"]: s for s in current.steps}

        # Endpoints disparus
        for ep in baseline_steps:
            if ep not in current_steps:
                regressions.append(Regression(
                    "REMOVED_ENDPOINT", ep, "CRITICAL",
                    "présent", "absent",
                    "Cet endpoint était dans la baseline mais n'est plus testé"
                ))

        for ep, curr in current_steps.items():
            if ep not in baseline_steps:
                regressions.append(Regression(
                    "NEW_ENDPOINT", ep, "INFO",
                    "absent", "présent",
                    "Endpoint non présent dans la baseline"
                ))
                continue

            base = baseline_steps[ep]

            # 1. Changement de code HTTP
            if curr["status_code"] != base["status_code"]:
                sev = "CRITICAL" if (base["status_code"] == 200 or curr["status_code"] >= 500) else "WARNING"
                regressions.append(Regression(
                    "STATUS_CHANGE", ep, sev,
                    base["status_code"], curr["status_code"],
                    f"Le code HTTP a changé pour {ep}"
                ))

            # 2. Performance
            base_ms = base.get("duration_ms", 0)
            curr_ms = curr.get("duration_ms", 0)

            if base_ms > 0:
                # Guard : ignorer les endpoints très rapides (bruit réseau)
                # Une variation de 6ms→8ms n'est pas une régression réelle
                if base_ms < THRESHOLDS["perf_min_ms"]:
                    pass  # skip — trop court pour être significatif
                else:
                    change_pct = ((curr_ms - base_ms) / base_ms) * 100

                    # Dégradation significative (ex: 200ms → 400ms)
                    if change_pct > THRESHOLDS["perf_degradation_pct"]:
                        regressions.append(Regression(
                            "PERF_DEGRADATION", ep, "WARNING",
                            f"{base_ms}ms",
                            f"{curr_ms}ms",
                            f"Dégradation de {change_pct:.0f}% (seuil: {THRESHOLDS['perf_degradation_pct']}%)"
                        ))

                    # Amélioration notable (peut indiquer des données manquantes)
                    elif (change_pct < -THRESHOLDS["perf_improvement_pct"] and
                          base_ms >= THRESHOLDS["perf_improvement_min_ms"]):
                        regressions.append(Regression(
                            "PERF_IMPROVEMENT", ep, "INFO",
                            f"{base_ms}ms",
                            f"{curr_ms}ms",
                            f"Amélioration de {abs(change_pct):.0f}% — vérifier l'intégrité des données retournées"
                        ))

            # 3. Taille de réponse
            if base["body_size"] > 0:
                size_change = abs(curr["body_size"] - base["body_size"]) / base["body_size"] * 100
                if size_change > THRESHOLDS["response_size_change_pct"]:
                    regressions.append(Regression(
                        "SIZE_ANOMALY", ep, "WARNING",
                        f"{base['body_size']} bytes",
                        f"{curr['body_size']} bytes",
                        f"Taille changée de {size_change:.0f}%"
                    ))

            # 4. Clés JSON disparues (breaking change!)
            base_keys = set(base.get("json_keys", []))
            curr_keys = set(curr.get("json_keys", []))
            missing_keys = base_keys - curr_keys
            new_keys = curr_keys - base_keys

            for key in missing_keys:
                regressions.append(Regression(
                    "JSON_KEY_MISSING", ep, "CRITICAL",
                    f"'{key}' présente", f"'{key}' disparue",
                    f"Clé JSON '{key}' supprimée — possible breaking change pour les clients"
                ))

            if new_keys and len(new_keys) / max(len(base_keys), 1) > THRESHOLDS["new_json_keys_pct"] / 100:
                regressions.append(Regression(
                    "JSON_KEY_ADDED", ep, "INFO",
                    f"{len(base_keys)} clés",
                    f"{len(curr_keys)} clés",
                    f"Nouvelles clés : {', '.join(new_keys)}"
                ))

        return regressions

    def _compute_health(self, results: list, regressions: list) -> str:
        """Calcule le statut de santé global."""
        critical = any(r.get("severity") == "CRITICAL" for r in [r.to_dict() if hasattr(r, 'to_dict') else r for r in regressions])
        errors = sum(1 for r in results if r.get("status") in ("FAIL", "ERROR"))

        if critical or errors > len(results) * 0.3:
            return "CRITICAL"
        if errors > 0 or any(r.get("severity") == "WARNING" for r in [r.to_dict() if hasattr(r, 'to_dict') else r for r in regressions]):
            return "DEGRADED"
        return "HEALTHY"

    def update_baseline(self, snapshot: BaselineSnapshot):
        """Met à jour manuellement la baseline."""
        self.save_baseline(snapshot)

    def get_baseline_info(self) -> Optional[dict]:
        """Retourne les infos de la baseline existante."""
        baseline = self.load_baseline()
        if not baseline:
            return None
        return {
            "created_at": baseline.created_at,
            "plan_title": baseline.plan_title,
            "base_url": baseline.base_url,
            "steps_count": len(baseline.steps),
            "path": self.baseline_path,
        }