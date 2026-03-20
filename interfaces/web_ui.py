"""
interfaces/web_ui.py
Serveur web Flask — Dashboard Mission Control.
Utilise Server-Sent Events (SSE) pour le streaming des résultats en temps réel.
"""

import os
import sys
import json
import threading
import webbrowser
import time
import tempfile
from typing import Optional
from flask import Flask, request, Response, send_from_directory, send_file, jsonify

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor
from core.sentinel import SentinelRunner
from core.security_auditor import SecurityAuditor, SecurityAuditorV2
from core.framework_detector import FrameworkDetector
from core.notifier import Notifier
from core.fix_advisor import FixAdvisor

try:
    from core.history_db import HistoryDB
except ImportError:
    HistoryDB = None

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")

app = Flask(__name__, static_folder=STATIC_DIR)
app.config["SECRET_KEY"] = os.urandom(16)

# Global HistoryDB instance (initialisation au chargement du module pour flask run)
history_db = None
if HistoryDB:
    try:
        history_db = HistoryDB()
    except Exception as e:
        print(f"[HistoryDB] Impossible d'initialiser : {e}")
        history_db = None


def sse_event(data: dict) -> str:
    """Formate un event SSE."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def get_auth_config() -> Optional[dict]:
    """Extrait et parse le paramètre 'auth' depuis les query params."""
    try:
        auth_param = request.args.get("auth", "").strip()
        if not auth_param:
            return None
        
        auth_config = json.loads(auth_param)
        if isinstance(auth_config, dict) and auth_config.get("type") != "none":
            return auth_config
        
        return None
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Erreur parsing auth_config: {e}")
        return None


AUTH_KEYWORDS = [
    "login", "signin", "sign-in", "auth", "token",
    "authenticate", "session", "oauth", "jwt", "access"
]

def detect_login_step(steps: list) -> dict | None:
    """
    Détecte le step de login parmi les steps OpenAPI générés.
    Priorité : POST > GET, correspondance exacte > partielle.
    """
    candidates = []
    for step in steps:
        endpoint = (step.get("endpoint", "") or "").lower()
        action = step.get("action", "")
        method = action.replace("_REQUEST", "").upper()

        score = 0
        for kw in AUTH_KEYWORDS:
            if kw in endpoint:
                if endpoint.endswith(kw) or endpoint.endswith(f"/{kw}"):
                    score += 2
                else:
                    score += 1

        if score > 0:
            candidates.append((score + (1 if method == "POST" else 0), step, method))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    _, best_step, best_method = candidates[0]
    return {
        "method": best_method,
        "path": best_step.get("endpoint"),
        "step": best_step
    }


def build_credentials_from_auth_config(login_step: dict, auth_config: dict) -> dict:
    """
    Construit le body de login de façon généraliste à partir d'un step et d'auth_config.
    """
    username_val = auth_config.get("username", "") or auth_config.get("email", "")
    password_val = auth_config.get("password", "")

    existing_body = login_step.get("body") or login_step.get("data") or {}

    PASSWORD_FIELD_HINTS = ["password", "passwd", "pass", "secret", "pwd", "mot_de_passe"]
    USERNAME_FIELD_HINTS = ["email", "username", "user", "login", "identifiant", "phone", "mobile", "account", "user_name", "user_email"]

    if isinstance(existing_body, dict) and existing_body:
        login_body = dict(existing_body)

        for field in existing_body:
            fld = field.lower()
            if any(h in fld for h in PASSWORD_FIELD_HINTS):
                login_body[field] = password_val
            elif any(h in fld for h in USERNAME_FIELD_HINTS):
                login_body[field] = username_val

        if not any(u in f.lower() for f in login_body.keys() for u in USERNAME_FIELD_HINTS):
            # fallback: set likely fields
            login_body.setdefault('username', username_val)
            login_body.setdefault('email', username_val)
        if not any(p in f.lower() for f in login_body.keys() for p in PASSWORD_FIELD_HINTS):
            login_body.setdefault('password', password_val)

        return {'login_body': login_body}

    common_formats = [
        {'email': username_val, 'password': password_val},
        {'username': username_val, 'password': password_val},
        {'login': username_val, 'password': password_val},
        {'user': username_val, 'pass': password_val},
        {'identifier': username_val, 'password': password_val}
    ]

    if '@' in str(username_val):
        return {'login_body': common_formats[0]}
    return {'login_body': common_formats[1]}


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


# ─── RUN STANDARD ─────────────────────────────────────────────────────────────
@app.route("/run/standard")
def run_standard():
    base_url = request.args.get("url", "").strip()
    api_key = request.args.get("key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
    scenario = request.args.get("scenario", "").strip()
    auth_config = get_auth_config()

    def generate():
        try:
            # 1. Génération du plan
            agent = GeminiAgent(api_key)
            test_plan = agent.generate_test_plan(scenario, base_url)
            steps = test_plan.get("steps", [])

            yield sse_event({
                "type": "plan",
                "title": test_plan.get("scenario_title", "Test"),
                "total": len(steps),
            })

            # 2. Exécution step par step
            executor = TestExecutor(base_url, auth_config=auth_config)
            
            # Auth si configurée
            if auth_config:
                try:
                    auth_report = executor.authenticate()
                    if auth_report:
                        yield sse_event({"type": "auth", "report": auth_report})
                except Exception as e:
                    yield sse_event({
                        "type": "warning",
                        "message": f"Authentification : {str(e)[:100]}"
                    })
            
            all_results = []

            for i, step_def in enumerate(steps):
                result_obj = executor._execute_step(step_def)
                result = result_obj.to_dict()
                all_results.append(result)

                yield sse_event({"type": "step", "result": result})
                time.sleep(0.05)

            # 3. Analyse IA
            analysis = ""
            try:
                analysis = agent.analyze_results(test_plan, all_results)
            except Exception:
                pass

            passed = sum(1 for r in all_results if r.get("status") == "PASS")
            total = len(all_results)

            # Save to history
            if history_db:
                try:
                    duration_s = test_plan.get("duration_ms", 0) / 1000
                    summary = {
                        "total": total,
                        "passed": passed,
                        "failed": sum(1 for r in all_results if r.get("status") == "FAIL"),
                        "errors": sum(1 for r in all_results if r.get("status") == "ERROR"),
                        "success_rate": (passed / total * 100) if total > 0 else 0,
                    }
                    history_db.save_run("standard", base_url, scenario[:100], duration_s, summary)
                except Exception:
                    pass  # Ignore history failures

            yield sse_event({
                "type": "done",
                "analysis": analysis,
                "summary": {
                    "passed": passed,
                    "failed": sum(1 for r in all_results if r.get("status") == "FAIL"),
                    "errors": sum(1 for r in all_results if r.get("status") == "ERROR"),
                    "total": total,
                },
            })

        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ─── RUN SECURITY ─────────────────────────────────────────────────────────────
@app.route("/run/security")
def run_security():
    base_url = request.args.get("url", "").strip()
    api_key = request.args.get("key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
    app_desc = request.args.get("desc", "").strip()
    auth_config = get_auth_config()

    def generate():
        # Vérifier que la clé API est fournie
        if not api_key:
            yield sse_event({
                "type": "error",
                "message": "Clé API Gemini manquante. Configures-la dans le formulaire ou définis GEMINI_API_KEY."
            })
            return

        try:
            # ═══════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Détecter le framework (Phase 1.3)
            # ═══════════════════════════════════════════════════════════════════
            detector = FrameworkDetector()
            framework, confidence = detector.detect(base_url, app_desc, verbose=False)
            
            yield sse_event({
                "type": "framework_detected",
                "framework": framework,
                "confidence": confidence,
                "message": f"Framework détecté : {framework.upper()} ({confidence:.0%})"
            })
            
            # ═══════════════════════════════════════════════════════════════════
            # ÉTAPE 2: Créer l'auditer avec le framework détecté
            # ═══════════════════════════════════════════════════════════════════
            auditor = SecurityAuditor(base_url, api_key, framework=framework)

            # Génération du plan d'audit
            audit_plan = auditor.generate_audit_plan(app_desc)

            # Compter tous les checks
            all_check_defs = []
            for cat in audit_plan.get("owasp_checks", []):
                for check in cat.get("checks", []):
                    check["_cat"] = cat.get("category", "")
                    check["_owasp"] = cat.get("id", "")
                    all_check_defs.append(check)

            yield sse_event({
                "type": "plan",
                "title": audit_plan.get("audit_title", "Audit"),
                "total": len(all_check_defs),
            })

            # Exécution check par check
            all_results = []
            for i, check_def in enumerate(all_check_defs):
                from core.security_auditor import SecurityCheck
                check = SecurityCheck(check_def)
                auditor._run_check(check)
                result = check.to_dict()
                result["category"] = check_def.get("_cat", "")
                result["owasp_id"] = check_def.get("_owasp", "")
                all_results.append(result)

                yield sse_event({"type": "check", "result": result})
                time.sleep(0.08)

            score = auditor.calculate_score(all_results)
            vulns = [r for r in all_results if r.get("status") == "VULN"]

            # Save to history
            if history_db:
                try:
                    summary = {
                        "total": len(all_results),
                        "passed": len([r for r in all_results if r.get("status") == "PASS"]),
                        "vulnerabilities": len(vulns),
                        "success_rate": 100.0 if not vulns else (1 - len(vulns) / len(all_results)) * 100,
                    }
                    security_score = {
                        "score": score.get("score", 0),
                        "grade": score.get("grade", "F"),
                        "vulnerabilities": len(vulns),
                        "critical_count": len([v for v in vulns if v.get("severity") == "CRITICAL"]),
                        "high_count": len([v for v in vulns if v.get("severity") == "HIGH"]),
                    }
                    history_db.save_run("security", base_url, app_desc[:100], 0, summary, security_score)
                except Exception:
                    pass  # Ignore history failures

            # Générer les fixes (optionnel)
            fixes = []
            if vulns:
                try:
                    fix_advisor = FixAdvisor(api_key)
                    if fix_advisor.is_configured():
                        # ═══════════════════════════════════════════════════════
                        # UTILISER LE FRAMEWORK DÉTECTÉ AU LIEU DE HARDCODER
                        # ═══════════════════════════════════════════════════════
                        fixes = fix_advisor.generate_fixes_batch(
                            vulns,
                            app_framework=framework,
                            app_description=app_desc,
                            max_fixes=5
                        )
                        yield sse_event({"type": "fixes", "fixes": fixes[:3]})
                except Exception:
                    pass  # Fixes optionnels

            # Envoyer notifications (optionnel)
            if vulns:
                try:
                    notifier = Notifier()  # Charger depuis qa_gemini.yml
                    if notifier._slack or notifier._discord or notifier._email:
                        notifier.notify_security_vulns(base_url, score, vulns)
                        yield sse_event({"type": "notification_sent", "channels": ["slack", "discord"]})
                except Exception:
                    pass  # Notifications optionnels

            yield sse_event({"type": "done", "score": score})

        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ─── RUN SECURITY V2 (VRAIS TESTS OWASP) ──────────────────────────────────────
@app.route("/run/security-v2")
def run_security_v2():
    base_url = request.args.get("url", "").strip()
    app_desc = request.args.get("desc", "").strip()
    auth_config = get_auth_config()

    def generate():
        try:
            # ═══════════════════════════════════════════════════════════════════
            # ÉTAPE 1: Détecter le framework (Phase 1.3)
            # ═══════════════════════════════════════════════════════════════════
            detector = FrameworkDetector()
            framework, confidence = detector.detect(base_url, app_desc, verbose=False)
            
            yield sse_event({
                "type": "framework_detected",
                "framework": framework,
                "confidence": confidence,
                "message": f"Framework détecté : {framework.upper()} ({confidence:.0%})"
            })
            
            # ═══════════════════════════════════════════════════════════════════
            # ÉTAPE 2: Créer l'auditer V2 avec le framework détecté
            # ═══════════════════════════════════════════════════════════════════
            auditor = SecurityAuditorV2(base_url, framework=framework)
            
            # Compter les tests disponibles
            from core.security_auditor import REAL_SECURITY_TESTS
            all_tests = []
            for category, tests in REAL_SECURITY_TESTS.items():
                for test_def in tests:
                    test_def["_cat"] = category
                    all_tests.append(test_def)

            yield sse_event({
                "type": "plan",
                "title": "OWASP V2 — Tests Réels",
                "total": len(all_tests),
            })

            # Exécuter les tests réels
            all_results = auditor.run_real_security_tests()
            all_results_dict = []
            
            for i, result in enumerate(all_results):
                # Convertir au format compatible avec l'UI
                result_dict = {
                    "check_id": result.get("category", ""),
                    "owasp_id": result.get("category", "").replace("_", "").upper()[:3],
                    "name": result.get("name", ""),
                    "description": result.get("name", ""),
                    "status": result.get("status", "PASS"),
                    "severity": result.get("severity", "MEDIUM"),
                    "message": result.get("message", ""),
                    "duration_ms": result.get("duration_ms", 0),
                    "vuln_details": result.get("message", ""),
                }
                all_results_dict.append(result_dict)
                
                yield sse_event({"type": "check", "result": result_dict})
                time.sleep(0.08)

            # Calculer le score
            score = auditor.calculate_risk_score(all_results)
            # Adapter au format API existant
            adapted_score = {
                "score": score.get("score", 100),
                "grade": score.get("grade", "A"),
                "risk_level": score.get("risk_level", "MINIMAL"),
                "total_checks": len(all_results),
                "vulnerabilities": score.get("total_vulns", 0),
                "passed": len([r for r in all_results if r.get("status") == "PASS"]),
                "errors": 0,
                "by_severity": {
                    "CRITICAL": score.get("critical", 0),
                    "HIGH": score.get("high", 0),
                    "MEDIUM": score.get("medium", 0),
                }
            }
            
            vulns = [r for r in all_results_dict if r.get("status") == "VULN"]

            # Save to history
            if history_db:
                try:
                    summary = {
                        "total": len(all_results),
                        "passed": len([r for r in all_results if r.get("status") == "PASS"]),
                        "vulnerabilities": len(vulns),
                        "success_rate": 100.0 if not vulns else (1 - len(vulns) / len(all_results)) * 100,
                    }
                    security_score = {
                        "score": adapted_score.get("score", 0),
                        "grade": adapted_score.get("grade", "F"),
                        "vulnerabilities": len(vulns),
                        "critical_count": adapted_score.get("by_severity", {}).get("CRITICAL", 0),
                        "high_count": adapted_score.get("by_severity", {}).get("HIGH", 0),
                    }
                    history_db.save_run("security", base_url, "OWASP V2 Real Tests", 0, summary, security_score)
                except Exception:
                    pass  # Ignore history failures

            # Note: Fixes optionnels (pas implémentés pour V2 pour le moment)

            yield sse_event({"type": "done", "score": adapted_score})

        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ─── RUN SENTINEL ─────────────────────────────────────────────────────────────
def _build_sentinel_plan_from_spec(spec: dict, base_url: str, auth_routes: Optional[dict] = None) -> dict:
    """
    Construit un plan de surveillance STABLE depuis la spec OpenAPI.
    UN step GET par endpoint — pas de Gemini, pas d'hallucination.
    Plan identique à chaque exécution → comparaison baseline fiable.
    Applicque déduplication pour éviter les doublons (specs DRF).
    """
    import re
    
    steps = []
    step_id = 1
    paths = spec.get('paths', {})
    
    # Exclure les routes d'auth d'avance
    auth_paths = set()
    if auth_routes:
        for route_key in ('register', 'login', 'refresh'):
            r = auth_routes.get(route_key)
            if r:
                auth_paths.add(r['path'].lower())
    
    # Déduplication: normaliser les paths pour éviter les doublons /api/... ET /...
    seen_paths = set()
    normalized_to_paths = {}  # normalized → original path
    
    for path in paths.keys():
        # Normaliser le path pour comparaison
        normalized = path
        for prefix in ['/api/v1', '/api/v2', '/api', '/v1', '/v2']:
            if path.startswith(prefix + '/'):
                normalized = path[len(prefix):]
                break
        
        # Garder la version /api/ si plusieurs candidates
        if normalized not in normalized_to_paths:
            normalized_to_paths[normalized] = path
        else:
            # Comparer: préférer la version avec /api/
            existing = normalized_to_paths[normalized]
            if '/api/' in path and '/api/' not in existing:
                normalized_to_paths[normalized] = path
    
    # Reconstruire la liste des paths à traiter (doublons supprimés)
    paths_to_process = set(normalized_to_paths.values())
    
    for path, methods in paths.items():
        # Skipper si ce path a été dédupliqué
        if path not in paths_to_process:
            continue
        
        for method, operation in methods.items():
            if method.upper() not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                continue
            
            # Pour le Sentinelle : surveiller seulement les GET
            # Les POST/PUT/DELETE modifient l'état → non reproductibles
            if method.upper() != 'GET':
                continue
            
            # Exclure les routes d'auth
            if path.lower() in auth_paths:
                continue
            
            # Résoudre les path params avec des valeurs neutres
            # ex: /users/{user_id} → /users/1
            resolved_path = path
            params = re.findall(r'\{(\w+)\}', path)
            for param in params:
                resolved_path = resolved_path.replace(f'{{{param}}}', '1')
            
            summary = operation.get('summary', '') or f"GET {path}"
            
            steps.append({
                'step': step_id,
                'action': 'GET_REQUEST',
                'endpoint': resolved_path,
                'description': summary,
                'data': None,
            })
            step_id += 1
    
    title = spec.get('info', {}).get('title', 'API') + ' — Surveillance'
    
    return {
        'scenario_title': title,
        'steps': steps,
    }


@app.route("/run/sentinel")
def run_sentinel():
    """
    SSE stream: Exécute Sentinel avec authentification intelligente AVANT baseline.
    
    ✅ Version 2.0 : Support authentification + JWT injection
    Même flux que /run/openapi mais capture une baseline au lieu de tester
    """
    base_url = request.args.get("url", "").strip()
    api_key = request.args.get("key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
    scenario = request.args.get("scenario", "").strip()

    def generate():
        try:
            from core.openapi_parser import OpenAPIParser
            
            # ─ 1. Charger la spec OpenAPI ──────────────────────────────────
            parser = OpenAPIParser(base_url)
            try:
                # Essayer auto-découverte
                found = parser.auto_discover()
                if not found:
                    yield sse_event({"type": "warning", "message": "Spec auto-découverte échouée — spécifiez spec_url"})
                    spec = None
                else:
                    spec = parser._spec
            except:
                spec = None
            
            # ─ 2. Génération du plan de test ───────────────────────────────
            # PLAN STABLE depuis la spec OpenAPI (pas Gemini qui hallucine)
            if spec:
                # Détection d'authentification AVANT de construire le plan
                auth_routes = None
                if spec:
                    parser_for_auth = OpenAPIParser(base_url)
                    auth_routes = parser_for_auth.detect_auth_routes(spec)
                
                # Construire le plan depuis les endpoints réels
                test_plan = _build_sentinel_plan_from_spec(spec, base_url, auth_routes)
            else:
                # Fallback si spec non disponible
                test_plan = {
                    'scenario_title': 'Surveillance minimale',
                    'steps': [
                        {'step': 1, 'action': 'GET_REQUEST',
                         'endpoint': '/', 'description': 'Root'}
                    ]
                }
            
            steps = test_plan.get("steps", [])

            yield sse_event({
                "type": "plan",
                "title": test_plan.get("scenario_title", "Sentinelle"),
                "total": len(steps),
            })

            # ─ 3. Préparation pour authentification + Sentinel ─────────────────
            api_model = None
            sentinel_spec = None
            
            if spec:
                auth_routes = parser.detect_auth_routes(spec)
                protected_routes = parser.detect_protected_routes(spec)
                
                has_auth_routes = auth_routes and auth_routes.get('login') is not None
                has_protected = len(protected_routes) > 0
                
                if has_auth_routes and has_protected:
                    yield sse_event({
                        "type": "status",
                        "message": "🔐 Routes d'authentification détectées"
                    })
                    
                    api_model = parser.analyze_api_model(spec)
                    yield sse_event({
                        "type": "status",
                        "message": f"🔍 Modèle détecté : {api_model.get('identifier_type') or 'inconnu'}"
                    })
                    
                    sentinel_spec = spec

            # ─ 4. Instanciation de l'agent Gemini ──────────────────────────
            agent = None
            if api_key:
                agent = GeminiAgent(api_key)

            # ─ 5. Exécution Sentinel avec authentification ──────────────────
            sentinel = SentinelRunner(base_url)
            
            try:
                result = sentinel.run_with_sentinel(
                    test_plan=test_plan,
                    auth_routes=auth_routes,
                    api_model=api_model,
                    agent=agent,
                    spec=sentinel_spec,
                    parser=parser
                )
                
                all_results = result.get("results", [])
                regressions = result.get("regressions", [])
                baseline_info = result.get("baseline_info", {})
                summary = result.get("summary", {})
                
            except Exception as sentinel_err:
                yield sse_event({
                    "type": "error",
                    "message": f"Erreur Sentinel : {str(sentinel_err)[:200]}"
                })
                return

            # ─ 5. Streaming des résultats ──────────────────────────────────
            for result in all_results:
                yield sse_event({"type": "step", "result": result})
            
            # ─ 6. Rapportage des régressions ───────────────────────────────
            reg_critical = sum(1 for r in regressions if isinstance(r, dict) and r.get("severity") == "CRITICAL")
            reg_warn = sum(1 for r in regressions if isinstance(r, dict) and r.get("severity") == "WARNING")
            
            # Notifications si régressions critiques
            if reg_critical > 0:
                try:
                    notifier = Notifier()
                    if notifier._slack or notifier._discord or notifier._email:
                        summary_dict = {
                            "health_status": summary.get("health_status", "UNKNOWN"),
                            "total_steps": summary.get("total_steps", 0),
                            "passed": summary.get("passed", 0),
                            "failed": summary.get("failed", 0),
                            "regressions_total": summary.get("regressions_total", 0),
                            "regressions_critical": reg_critical,
                            "regressions_warning": reg_warn,
                        }
                        notifier.notify_sentinel_critical(base_url, regressions, summary_dict)
                except Exception:
                    pass

            # ─ 7. Générer les recommandations Gemini post-surveillance ──────
            recommendations = {}
            if agent and regressions:
                try:
                    api_info = spec.get("info", {}) if spec else {"title": "API", "version": "unknown"}
                    recommendations = agent.generate_sentinel_recommendations(
                        regressions=regressions,
                        summary=summary,
                        baseline_info=baseline_info,
                        api_info=api_info
                    )
                    # Stream les recommandations
                    yield sse_event({
                        "type": "sentinel_recommendations",
                        "data": recommendations
                    })
                except Exception as gen_err:
                    # Log mais continue (recommandations ne sont pas blocking)
                    pass

            # Sauvegarder en historique
            if history_db:
                try:
                    history_summary = {
                        "total": summary.get("total_steps", 0),
                        "passed": summary.get("passed", 0),
                        "failed": summary.get("failed", 0),
                        "regressions": summary.get("regressions_total", 0),
                        "success_rate": (summary.get("passed", 0) / summary.get("total_steps", 1) * 100) if summary.get("total_steps", 0) > 0 else 0,
                    }
                    history_db.save_run(
                        "sentinel", 
                        base_url, 
                        f"Sentinel: {test_plan.get('scenario_title', 'Test')}", 
                        0,
                        history_summary,
                        regressions=regressions
                    )
                except Exception:
                    pass

            # Envoyer le rapport final
            yield sse_event({
                "type": "done",
                "regressions": regressions,
                "baseline_info": baseline_info,
                "summary": {
                    "total_steps": summary.get("total_steps", 0),
                    "passed": summary.get("passed", 0),
                    "failed": summary.get("failed", 0),
                    "errors": summary.get("errors", 0),
                    "regressions_total": summary.get("regressions_total", 0),
                    "regressions_critical": reg_critical,
                    "regressions_warning": reg_warn,
                    "health_status": summary.get("health_status", "UNKNOWN"),
                },
            })

        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)[:200]})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ─── BASELINE API ─────────────────────────────────────────────────────────────
@app.route("/baseline/info")
@app.route("/sentinel/baseline/info")
def baseline_info():
    base_url = request.args.get("url", "").strip().rstrip('/')
    if not base_url:
        return jsonify({"exists": False}), 400

    sentinel = SentinelRunner(base_url)
    info = sentinel.get_baseline_info()
    if info:
        info["exists"] = True
        return jsonify(info)
    return jsonify({"exists": False})


@app.route("/baseline/delete", methods=["POST"])
@app.route("/sentinel/baseline/delete", methods=["POST"])
def baseline_delete():
    data = request.get_json(silent=True) or {}
    base_url = (data.get("url") or request.args.get("url", "")).strip().rstrip('/')

    if not base_url:
        return jsonify({"success": False, "message": "URL requise"}), 400

    sentinel = SentinelRunner(base_url)
    existed = sentinel.has_baseline()
    sentinel.delete_baseline()

    return jsonify({
        "success": True,
        "ok": True,
        "existed": existed,
        "message": "Baseline supprimée" if existed else "Aucune baseline à supprimer"
    })


# ─── HISTORY API ──────────────────────────────────────────────────────────────
@app.route("/history")
def get_history():
    """Get run history for a specific app and mode."""
    if not history_db:
        return jsonify({"error": "History database not available"}), 503
    
    base_url = request.args.get("url", "").strip()
    mode = request.args.get("mode", "TESTS").strip()
    limit = int(request.args.get("limit", 30))
    
    if not base_url:
        return jsonify({"error": "url parameter required"}), 400
    
    history = history_db.get_history(base_url, mode, limit)
    return jsonify({
        "data": history,
        "count": len(history),
        "mode": mode
    })


@app.route("/history/trend")
def get_history_trend():
    """Get trend data for a specific metric over time."""
    if not history_db:
        return jsonify({"error": "History database not available"}), 503
    
    base_url = request.args.get("url", "").strip()
    mode = request.args.get("mode", "TESTS").strip()
    metric = request.args.get("metric", "success_rate").strip()
    days = int(request.args.get("days", 30))
    
    if not base_url:
        return jsonify({"error": "url parameter required"}), 400
    
    trend = history_db.get_trend(base_url, mode, metric, days)
    return jsonify({
        "data": trend,
        "count": len(trend),
        "metric": metric
    })


@app.route("/history/stats")
def get_history_stats():
    """Get summary statistics for a specific app."""
    if not history_db:
        return jsonify({"error": "History database not available"}), 503
    
    base_url = request.args.get("url", "").strip()
    
    if not base_url:
        return jsonify({"error": "url parameter required"}), 400
    
    stats = history_db.get_stats(base_url)
    return jsonify(stats)


# ─── OPENAPI/SWAGGER SUPPORT ──────────────────────────────────────────────────
@app.route("/openapi/discover")
def openapi_discover():
    """
    GET /openapi/discover?url=http://localhost:5000
    Tente d'auto-découvrir la spec OpenAPI.
    Retourne: {"found": true, "spec_url": "/openapi.json", "info": {...}}
    """
    base_url = request.args.get("url", "").strip()
    
    if not base_url:
        return jsonify({"found": False, "error": "URL manquante"})
    
    try:
        from core.openapi_parser import OpenAPIParser
        parser = OpenAPIParser(base_url)
        found_url = parser.auto_discover()
        
        if found_url:
            info = parser.get_info()
            return jsonify({
                "found": True,
                "spec_url": found_url,
                "info": info
            })
        else:
            return jsonify({"found": False})
    except Exception as e:
        return jsonify({"found": False, "error": str(e)})


@app.route("/run/openapi")
def run_openapi():
    """
    SSE stream: génère et exécute les tests depuis une spec OpenAPI.
    
    Paramètres:
      url       : URL de l'application
      key       : Clé Gemini (optionnel, héritée de GEMINI_API_KEY)
      spec_url  : URL ou chemin de la spec (optionnel, auto-discover si absent)
      test_mode : standard | thorough | security (défaut: standard)
      enrich    : true | false (enrichissement Gemini, défaut: false)
      auth      : JSON config auth (optionnel)
    """
    base_url  = request.args.get("url", "").strip()
    api_key   = request.args.get("key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
    spec_url  = request.args.get("spec_url", "").strip()
    test_mode = request.args.get("test_mode", "standard")
    enrich    = request.args.get("enrich", "false").lower() == "true"
    
    # ✅ FIX: Decode URL-encoded auth parameter, then parse JSON safely
    from urllib.parse import unquote
    auth_str = unquote(request.args.get("auth", "").strip())
    
    auth_config = None
    if auth_str:
        try:
            auth_config = json.loads(auth_str)
        except (json.JSONDecodeError, ValueError):
            # Malformed JSON, ignore auth config
            auth_config = None

    def generate():
        try:
            from core.openapi_parser import OpenAPIParser, OpenAPILoadError
            
            parser = OpenAPIParser(base_url)
            
            # ─ 1. Chargement de la spec ─────────────────────────────────
            yield sse_event({"type": "status", "message": "Chargement de la spec OpenAPI..."})
            
            try:
                if spec_url:
                    # Utiliser la nouvelle méthode load() qui gère intelligemment:
                    #   - URLs absolues (http://...)
                    #   - Chemins relatifs (/openapi.json) → combine avec base_url
                    #   - Fichiers locaux
                    parser.load(spec_url)
                else:
                    # Auto-découverte
                    found = parser.auto_discover()
                    if not found:
                        yield sse_event({
                            "type": "error",
                            "message": "Spec OpenAPI introuvable. Vérifiez que /openapi.json existe sur le serveur ou fournissez spec_url."
                        })
                        return
            except OpenAPILoadError as e:
                yield sse_event({
                    "type": "error",
                    "message": f"Erreur chargement spec: {str(e)}"
                })
                return
            except FileNotFoundError as e:
                yield sse_event({
                    "type": "error",
                    "message": f"Fichier spec non trouvé: {str(e)}"
                })
                return
            except Exception as e:
                yield sse_event({
                    "type": "error",
                    "message": f"Erreur inattendue: {str(e)[:100]}"
                })
                return
            
            info = parser.get_info()
            yield sse_event({"type": "spec_info", "info": info})
            
            # ─ 2. Génération du plan ────────────────────────────────────
            yield sse_event({
                "type": "status",
                "message": f"Génération du plan ({info['endpoints_count']} endpoints)..."
            })
            test_plan = parser.generate_test_plan(mode=test_mode)
            
            # ─ 3. Enrichissement Gemini (optionnel) ────────────────────
            if enrich and api_key:
                yield sse_event({"type": "status", "message": "Enrichissement Gemini (cas d'erreur + auth)..."})
                try:
                    agent = GeminiAgent(api_key)
                    original_plan = json.loads(json.dumps(test_plan))
                    test_plan = agent.enrich_openapi_plan(test_plan, base_url)
                    # Validation : restaurer les champs protégés si Gemini les a modifiés
                    if hasattr(agent, '_validate_enriched_plan'):
                        test_plan = agent._validate_enriched_plan(original_plan, test_plan)
                except Exception as e:
                    yield sse_event({
                        "type": "warning",
                        "message": f"Enrichissement Gemini ignoré : {str(e)[:100]}"
                    })
            
            steps = test_plan.get("steps", [])
            yield sse_event({
                "type": "plan",
                "title": test_plan.get("scenario_title", "OpenAPI Tests"),
                "total": len(steps),
                "source": "openapi"
            })
            
            all_results = []
            analysis = ""
            done_sent = False

            try:
                # ✅ CRITICAL FIX: Créer executor AVANT les vérifications d'auth
                # (sinon si pas d'auth routes, executor n'existe pas et crash!)
                executor = TestExecutor(base_url, auth_config=auth_config)
                
                # ─ 3.5 PHASE D'AUTHENTIFICATION AUTOMATIQUE ADAPTATIVE ──────────
                # Nouvelle implémentation : analyse profonde du modèle + retry intelligent
                spec = parser._spec
                if spec:
                    auth_routes      = parser.detect_auth_routes(spec)
                    protected_routes = parser.detect_protected_routes(spec)

                    has_auth_routes  = auth_routes.get('login') is not None
                    has_protected    = len(protected_routes) > 0
                    
                    # ✅ CRITICAL FIX: Si user fournit déjà un token ou Basic Auth, ne pas refaire un login!
                    user_provided_token = auth_config and auth_config.get('token')
                    user_provided_api_key = auth_config and auth_config.get('api_key')
                    user_provided_basic = auth_config and auth_config.get('type') == 'basic'

                    # ✅ BASIC AUTH: injector directement le header Basic pour tout le plan
                    if user_provided_basic and has_protected:
                        yield sse_event({
                            "type": "status",
                            "message": "🔐 Auth Basic fournie par l'utilisateur → échange en JWT"
                        })
                        executor = TestExecutor(base_url)
                        
                        # ✅ CRITICAL FIX: Convertir les credentials Basic Auth en credentials de login
                        # Pour une API OAuth2, il faut login avec username+password pour obtenir le JWT
                        api_model = parser.analyze_api_model(spec)
                        _username_val = auth_config.get('username') or auth_config.get('email') or ''
                        _id_field = (
                            api_model.get('identifier_field')
                            or ('email' if '@' in _username_val else 'username')
                        )
                        _password_field = api_model.get('password_field', 'password')

                        credentials_for_flow = {
                            'login_body': {
                                _id_field: _username_val,
                                _password_field: auth_config.get('password') or ''
                            }
                        }
                        yield sse_event({
                            "type": "status",
                            "message": f"✓ Credentials construits : champ identifiant = '{_id_field}'"
                        })
                        
                        # Exclure les routes d'auth du plan (login/register will be tested during run_auth_flow)
                        auth_endpoints = set()
                        if auth_routes.get('register'):
                            auth_endpoints.add(auth_routes['register']['path'].lower())
                        if auth_routes.get('login'):
                            auth_endpoints.add(auth_routes['login']['path'].lower())
                        if auth_routes.get('refresh'):
                            auth_endpoints.add(auth_routes['refresh']['path'].lower())

                        filtered_steps = []
                        for step_def in steps:
                            endpoint = step_def.get('endpoint', '').lower()
                            is_auth_route = any(
                                endpoint.startswith(auth_ep) or endpoint == auth_ep
                                for auth_ep in auth_endpoints
                            )
                            if not is_auth_route:
                                filtered_steps.append(step_def)
                        steps = filtered_steps
                        
                        # ✅ Exécuter le login pour obtenir le JWT Bearer token
                        try:
                            agent = GeminiAgent(api_key) if api_key else None
                            api_model = parser.analyze_api_model(spec)
                            
                            auth_result = executor.run_auth_flow(
                                auth_routes=auth_routes,
                                agent=agent,
                                api_model=api_model,
                                app_context=spec.get('info', {}).get('description', ''),
                                max_attempts=3,
                                credentials=credentials_for_flow
                            )
                            
                            if auth_result['success']:
                                # Streamer les résultats du login
                                if auth_result.get('login_result'):
                                    login = auth_result['login_result']
                                    login_status = login.get('response_status', '?')
                                    yield sse_event({
                                        "type": "auth_step",
                                        "result": {
                                            'step': 'login',
                                            'status': 'PASS',
                                            'message': f"POST {auth_routes['login']['path']} → {login_status}",
                                            'status_code': login_status
                                        }
                                    })
                                
                                yield sse_event({
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu → injecté comme Bearer"
                                })
                                try:
                                    auth_scheme = parser.detect_auth_scheme(spec)
                                    injection_result = executor.inject_token(
                                        token=auth_result['token'],
                                        auth_scheme=auth_scheme
                                    )
                                    yield sse_event({
                                        "type": "status",
                                        "message": f"🔑 {injection_result['message']}"
                                    })
                                except Exception as inject_err:
                                    # _inject_bearer_token() déjà appelé par _try_auth_once() — fallback OK
                                    pass
                            else:
                                # Auth failed — log explicit error details
                                error_detail = auth_result.get('error', 'Raison inconnue')
                                login_path = auth_routes.get('login', {}).get('path', '/auth/token/')
                                yield sse_event({
                                    "type": "auth_warning",
                                    "message": f"⚠️ Login échoué ({login_path}): {error_detail}"
                                })
                        except Exception as auth_err:
                            yield sse_event({
                                "type": "auth_warning",
                                "message": f"⚠️ Erreur lors du login : {str(auth_err)[:100]}"
                            })

                    # ✅ FIX #3: Si user a fourni un JWT token ET API protégée → injection directe (JWT stateless)
                    elif user_provided_token and has_protected:
                        # Cas: JWT stateless (pas de route login) ou utilisateur veut utiliser son token
                        yield sse_event({
                            "type": "status",
                            "message": "🔑 JWT token fourni par l'utilisateur → injection directe"
                        })
                        
                        try:
                            auth_scheme = parser.detect_auth_scheme(spec)
                            injection_result = executor.inject_token(
                                token=auth_config['token'],
                                auth_scheme=auth_scheme
                            )
                            
                            if injection_result['success']:
                                yield sse_event({
                                    "type": "status",
                                    "message": f"✅ Token JWT injecté directement : {injection_result['location']}"
                                })
                            else:
                                yield sse_event({
                                    "type": "status",
                                    "message": f"⚠️ Erreur injection token : {injection_result['message']}"
                                })
                        except Exception as e:
                            executor.inject_token(auth_config['token'])
                            yield sse_event({
                                "type": "status",
                                "message": f"ℹ️ Token JWT injecté (Bearer - fallback)"
                            })
                    
                    # ✅ FIX #3: Si user a fourni une API Key ET API protégée → injecter directement
                    elif user_provided_api_key and has_protected:
                        # Cas: API Key fournie par l'utilisateur → injection directe
                        yield sse_event({
                            "type": "status",
                            "message": "🔑 Clé API fournie par l'utilisateur → injection directe"
                        })
                        
                        try:
                            auth_scheme = parser.detect_auth_scheme(spec)
                            injection_result = executor.inject_token(
                                token=auth_config['api_key'],
                                auth_scheme=auth_scheme
                            )
                            
                            if injection_result['success']:
                                yield sse_event({
                                    "type": "status",
                                    "message": f"✅ API Key injectée directement : {injection_result['location']}"
                                })
                            else:
                                yield sse_event({
                                    "type": "status",
                                    "message": f"⚠️ Erreur injection clé : {injection_result['message']}"
                                })
                        except Exception as e:
                            yield sse_event({
                                "type": "status",
                                "message": f"⚠️ Erreur injection API Key : {str(e)[:100]}"
                            })
                    
                    elif has_auth_routes and has_protected and not user_provided_token and not user_provided_api_key:
                        # Cas: API protégée, routes d'auth détectées, MAIS aucun token/clé fourni
                        # → Faire un login automatique ou fallback generic

                        yield sse_event({
                            "type": "status",
                            "message": "🔐 Routes d'authentification détectées"
                        })

                        # ── ANALYSE PROFONDE du modèle de l'API ─────────────
                        api_model = parser.analyze_api_model(spec)

                        yield sse_event({
                            "type": "status",
                            "message": f"🔍 Modèle détecté : {api_model['identifier_type'] or 'inconnu'} ({api_model['identifier_field'] or '?'})"
                        })

                        # Si login route non détectée, essayer via steps heuristiques
                        if not auth_routes.get('login'):
                            login_guess = detect_login_step(steps)
                            if login_guess:
                                auth_routes['login'] = {
                                    'path': login_guess['path'],
                                    'method': login_guess['method'],
                                    'schema': {}
                                }
                                yield sse_event({
                                    'type': 'status',
                                    'message': f"🔑 Login détecté dynamiquement: {login_guess['path']} ({login_guess['method']})"
                                })

                        # ✅ FIX #1: Détecter TOUS les types (basic, jwt, api_key, session)
                        user_credentials = {}
                        if auth_config:
                            # Supporter différents formats de config (flat + nested)
                            if isinstance(auth_config.get('credentials'), dict):
                                user_credentials = auth_config.get('credentials', {})
                            else:
                                user_credentials = {
                                    'username': auth_config.get('username'),
                                    'email': auth_config.get('email'),
                                    'password': auth_config.get('password'),
                                    'token': auth_config.get('token'),
                                    'api_key': auth_config.get('api_key')
                                }

                        user_provided_credentials = (
                            auth_config and
                            auth_config.get('type') in ('basic', 'jwt', 'api_key', 'session') and
                            bool(
                                user_credentials.get('username') or
                                user_credentials.get('email') or
                                user_credentials.get('token') or
                                user_credentials.get('api_key') or
                                auth_config.get('login_url')
                            )
                        )
                        
                        if user_provided_credentials:
                            yield sse_event({
                                "type": "status",
                                "message": f"✓ Utilisation des credentials fournis ({auth_config.get('type').upper()})"
                            })
                        else:
                            yield sse_event({
                                "type": "status",
                                "message": "🤖 Génération des credentials adaptés avec Gemini..."
                            })

                        agent = GeminiAgent(api_key) if api_key else GeminiAgent()
                        
                        # ✅ Créer executor SANS auth_config (pas d'injection pour login/register)
                        executor = TestExecutor(base_url, auth_config=None)
                        
                        auth_result = {
                            'success': False,
                            'token': None,
                            'token_type': 'Bearer',
                            'error': None,
                            'attempts': 0,
                            'register_result': None,
                            'login_result': None,
                        }
                        
                        try:
                            # ✅ FIX #4: Transformer les credentials au format attendu par run_auth_flow()
                            # Si l'utilisateur fournit des credentials Basic Auth, les convertir
                            credentials_for_flow = None
                            
                            if user_provided_credentials and auth_config.get('type') == 'basic':
                                # Transformer Basic Auth: {'type': 'basic', 'username': '...', 'password': '...'}
                                # ou {'type': 'basic', 'credentials': {...}}
                                username = user_credentials.get('username') or user_credentials.get('email') or ''
                                password = user_credentials.get('password') or ''

                                # Utiliser le champ identifiant détecté
                                id_field = api_model.get('identifier_field', 'email')

                                credentials_for_flow = {
                                    'login_body': {
                                        id_field: username,
                                        'password': password
                                    },
                                    'register_body': {
                                        id_field: username,
                                        'password': password
                                    }
                                }
                                yield sse_event({
                                    "type": "status",
                                    "message": f"✓ Credentials Basic Auth transformés pour login ({id_field})"
                                })
                            elif user_provided_credentials:
                                # Pour les autres types (jwt, api_key, session), continuer avec auth_config
                                credentials_for_flow = auth_config
                            
                            # Nouveau run_auth_flow avec retry intelligent
                            # ✅ Si credentials fournis par l'utilisateur, les passer d'abord!
                            auth_result = executor.run_auth_flow(
                                auth_routes=auth_routes,
                                agent=agent,
                                api_model=api_model,
                                app_context=spec.get('info', {}).get('description', ''),
                                max_attempts=3,
                                credentials=credentials_for_flow
                            )
                            
                            attempts = auth_result.get('attempts', 1)
                            if attempts > 1:
                                yield sse_event({
                                    "type": "status",
                                    "message": f"↺ {attempts} tentative(s) nécessaires pour l'authentification"
                                })
                            
                            # Streamer les résultats register si disponible
                            if auth_result.get('register_result'):
                                reg = auth_result['register_result']
                                reg_status = reg.get('response_status', '?')
                                reg_ok = reg_status in (200, 201, 409)
                                yield sse_event({
                                    "type": "auth_step",
                                    "result": {
                                        'step': 'register',
                                        'status': 'PASS' if reg_ok else 'FAIL',
                                        'message': f"POST {auth_routes['register']['path']} → {reg_status}",
                                        'status_code': reg_status
                                    }
                                })
                            
                            # Streamer les résultats login
                            if auth_result.get('login_result'):
                                login = auth_result['login_result']
                                login_status = login.get('response_status', '?')
                                login_ok = login_status in (200, 201)
                                yield sse_event({
                                    "type": "auth_step",
                                    "result": {
                                        'step': 'login',
                                        'status': 'PASS' if login_ok else 'FAIL',
                                        'message': f"POST {auth_routes['login']['path']} → {login_status}",
                                        'status_code': login_status
                                    }
                                })
                            
                            # Résultat final auth
                            if auth_result['success']:
                                token_preview = auth_result['token'][:20] + '...' if auth_result['token'] else ''
                                yield sse_event({
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu ({token_preview}) — {attempts} tentative(s) — injecté dans tous les appels"
                                })
                                
                                # ✅ CRITICAL FIX: Injecter le token de manière intelligente
                                try:
                                    # Détecter le schéma d'auth depuis la spec
                                    auth_scheme = parser.detect_auth_scheme(spec)
                                    
                                    # Injecter le token dans executor (avant les 35 tests!)
                                    injection_result = executor.inject_token(
                                        token=auth_result['token'],
                                        auth_scheme=auth_scheme
                                    )
                                    
                                    # Logger l'injection
                                    if injection_result['success']:
                                        yield sse_event({
                                            "type": "status",
                                            "message": f"🔑 {injection_result['message']}"
                                        })
                                    else:
                                        yield sse_event({
                                            "type": "status",
                                            "message": f"⚠️ Injection failed: {injection_result['message']}"
                                        })
                                except Exception as inject_err:
                                    # Fallback: utiliser Bearer par défaut
                                    executor.inject_token(auth_result['token'])
                                    yield sse_event({
                                        "type": "status",
                                        "message": f"ℹ️ Token injected (Bearer - fallback)"
                                    })
                            else:
                                yield sse_event({
                                    "type": "auth_warning",
                                    "message": f"⚠️ Auth échouée : {auth_result['error']}"
                                })
                        
                        except Exception as e:
                            auth_result = {
                                'success': False,
                                'token': None,
                                'token_type': 'Bearer',
                                'error': str(e)[:100],
                                'attempts': 0,
                                'register_result': None,
                                'login_result': None,
                            }
                            yield sse_event({
                                "type": "auth_warning",
                                "message": f"⚠️ Erreur authentification : {str(e)[:100]}"
                            })
                            executor = TestExecutor(base_url, auth_config=auth_config)
                        
                        # ✅ CRITICAL FIX: Exclure les routes d'authentification du plan de test
                        # Parce qu'elles ont déjà été testées lors de run_auth_flow()
                        if auth_result.get('success'):
                            auth_endpoints = set()
                            if auth_routes.get('register'):
                                auth_endpoints.add(auth_routes['register']['path'].lower())
                            if auth_routes.get('login'):
                                auth_endpoints.add(auth_routes['login']['path'].lower())
                            if auth_routes.get('refresh'):
                                auth_endpoints.add(auth_routes['refresh']['path'].lower())
                            
                            # Filtrer les steps pour exclure les routes d'authentification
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
                            yield sse_event({
                                "type": "status",
                                "message": f"✂️ Filtrage : {len(filtered_steps)} tests restants (auth exclue)"
                            })
                    
                # ─ 4. Exécution step par step ────────────────────────────────
                # (executor est maintenant initialisé avec le token JWT injecté intelligemment)
                # Token injection: Bearer, API Key, Basic, OAuth2, ou custom scheme adapté
                
                # ✅ CRITICAL: Si user fourni token et on a skippé run_auth_flow(), injecter maintenant
                if user_provided_token and (not hasattr(executor, 'auth_config') or not executor.auth_config):
                    try:
                        auth_scheme = parser.detect_auth_scheme(spec)
                        injection_result = executor.inject_token(
                            token=auth_config['token'],
                            auth_scheme=auth_scheme
                        )
                        if injection_result and injection_result.get('success'):
                            yield sse_event({
                                "type": "status",
                                "message": f"🔑 Token utilisateur injecté direntemente"
                            })
                        else:
                            yield sse_event({
                                "type": "status",
                                "message": f"ℹ️ Token injecté (fallback)"
                            })
                    except Exception as e:
                        yield sse_event({
                            "type": "warning",
                            "message": f"⚠️ Injection token failed: {str(e)}"
                        })
                
                for i, step_def in enumerate(steps):
                    try:
                        result_obj = executor._execute_step(step_def)
                        result = result_obj.to_dict()
                        all_results.append(result)
                        yield sse_event({"type": "step", "result": result})

                        # Streamer le contexte capturé (pour OpenAPI context carry)
                        if step_def.get("action", "").endswith("_REQUEST") and result.get("status") == "PASS":
                            context_data = executor.context.all()
                            if context_data:
                                yield sse_event({
                                    "type": "context_captured",
                                    "context": context_data,
                                    "message": f"📎 Contexte capturé : {context_data}"
                                })
                    except Exception as e:
                        error_result = {
                            "step": i + 1,
                            "description": step_def.get("description", "Unnamed step"),
                            "status": "ERROR",
                            "message": str(e)[:200],
                            "duration_ms": 0
                        }
                        all_results.append(error_result)
                        yield sse_event({"type": "step", "result": error_result})
                    time.sleep(0.05)

                # ─ 5. Analyse Gemini et done ────────────────────────────────
                try:
                    agent = GeminiAgent(api_key)
                    analysis = agent.analyze_results(test_plan, all_results)
                except Exception:
                    analysis = ""

                passed = sum(1 for r in all_results if r.get("status") == "PASS")
                failed = sum(1 for r in all_results if r.get("status") == "FAIL")
                errors = sum(1 for r in all_results if r.get("status") == "ERROR")
                total = len(all_results)

                # Sauvegarder en historique
                if history_db:
                    try:
                        summary = {
                            "total": total,
                            "passed": passed,
                            "failed": failed,
                            "errors": errors,
                            "success_rate": (passed / total * 100) if total > 0 else 0,
                        }
                        history_db.save_run(
                            "standard",
                            base_url,
                            test_plan.get("scenario_title", "OpenAPI Test")[:100],
                            0,
                            summary
                        )
                    except Exception:
                        pass

                yield sse_event({
                    "type": "done",
                    "analysis": analysis,
                    "summary": {
                        "passed": passed,
                        "failed": failed,
                        "errors": errors,
                        "total": total,
                        "source": "openapi",
                    }
                })
                done_sent = True

            except Exception as e:
                yield sse_event({"type": "error", "message": str(e)})

            finally:
                if not done_sent:
                    passed = sum(1 for r in all_results if r.get("status") == "PASS")
                    failed = sum(1 for r in all_results if r.get("status") == "FAIL")
                    errors = sum(1 for r in all_results if r.get("status") == "ERROR")
                    total = len(all_results)
                    yield sse_event({
                        "type": "done",
                        "analysis": analysis,
                        "summary": {
                            "passed": passed,
                            "failed": failed,
                            "errors": errors,
                            "total": total,
                            "source": "openapi",
                        }
                    })

        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ─── RUN OPENAPI FILE (UPLOAD SPEC) ────────────────────────────────────────────
@app.route('/run/openapi/file', methods=['POST'])
def run_openapi_file():
    """
    Variante de /run/openapi qui accepte un fichier spec uploadé
    via multipart/form-data au lieu d'une URL.
    Retourne le même flux SSE que /run/openapi.
    """
    url       = request.form.get('url', '').strip()
    key       = request.form.get('key', '').strip() or os.environ.get("GEMINI_API_KEY", "")
    test_mode = request.form.get('test_mode', 'standard')
    enrich    = request.form.get('enrich', 'false').lower() == 'true'
    spec_file = request.files.get('spec_file')

    # Validations
    if not url:
        return jsonify({'error': 'Paramètre url manquant'}), 400
    if not spec_file:
        return jsonify({'error': 'Fichier spec_file manquant'}), 400

    filename = spec_file.filename or 'spec.json'
    ext      = os.path.splitext(filename)[1].lower() or '.json'

    if ext not in ('.json', '.yaml', '.yml'):
        return jsonify({'error': 'Format accepté : .json, .yaml, .yml'}), 400

    # Sauvegarder le fichier dans un répertoire temporaire
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(tmp_fd, 'wb') as tmp:
            spec_file.save(tmp)

        def generate():
            try:
                from core.openapi_parser import OpenAPIParser
                from core.gemini_agent import GeminiAgent
                from core.test_executor import TestExecutor

                parser = OpenAPIParser(url)

                # ─ 1. Chargement de la spec depuis le fichier temporaire ─────────
                yield sse_event({"type": "status", "message": f"Chargement du fichier {filename}..."})

                try:
                    spec_dict = parser.load_from_file(tmp_path)
                except Exception as e:
                    yield sse_event({"type": "error", "message": f"Spec invalide : {str(e)}"})
                    return

                info = parser.get_info()
                yield sse_event({"type": "spec_info", "info": info})

                # ─ 2. Génération du plan ────────────────────────────────────────
                yield sse_event({
                    "type": "status",
                    "message": f"Génération du plan ({info['endpoints_count']} endpoints)..."
                })
                test_plan = parser.generate_test_plan(mode=test_mode)

                # ─ 3. Enrichissement Gemini (optionnel) ──────────────────────────
                if enrich and key:
                    yield sse_event({"type": "status", "message": "Enrichissement Gemini..."})
                    try:
                        agent = GeminiAgent(key)
                        original_plan = json.loads(json.dumps(test_plan))
                        test_plan = agent.enrich_openapi_plan(test_plan, url)
                        if hasattr(agent, '_validate_enriched_plan'):
                            test_plan = agent._validate_enriched_plan(original_plan, test_plan)
                    except Exception as e:
                        yield sse_event({
                            "type": "warning",
                            "message": f"Enrichissement ignoré : {str(e)[:100]}"
                        })

                steps = test_plan.get("steps", [])
                yield sse_event({
                    "type": "plan",
                    "title": test_plan.get("scenario_title", "OpenAPI Tests"),
                    "total": len(steps),
                    "source": "openapi_file"
                })

                all_results = []
                analysis = ""
                done_sent = False

                try:
                    executor = TestExecutor(url)
                    for i, step_def in enumerate(steps):
                        try:
                            result_obj = executor._execute_step(step_def)
                            result = result_obj.to_dict()
                            all_results.append(result)
                            yield sse_event({"type": "step", "result": result})

                            if step_def.get("action", "").endswith("_REQUEST") and result.get("status") == "PASS":
                                context_data = executor.context.all()
                                if context_data:
                                    yield sse_event({
                                        "type": "context_captured",
                                        "context": context_data,
                                        "message": f"📎 Contexte capturé : {context_data}"
                                    })
                        except Exception as e:
                            error_result = {
                                "step": i + 1,
                                "description": step_def.get("description", "Unnamed step"),
                                "status": "ERROR",
                                "message": str(e)[:200],
                                "duration_ms": 0
                            }
                            all_results.append(error_result)
                            yield sse_event({"type": "step", "result": error_result})

                        time.sleep(0.05)

                    try:
                        if key:
                            agent = GeminiAgent(key)
                            analysis = agent.analyze_results(test_plan, all_results)
                    except Exception:
                        analysis = ""

                    passed = sum(1 for r in all_results if r.get("status") == "PASS")
                    failed = sum(1 for r in all_results if r.get("status") == "FAIL")
                    errors = sum(1 for r in all_results if r.get("status") == "ERROR")
                    total = len(all_results)

                    if history_db:
                        try:
                            summary = {
                                "total": total,
                                "passed": passed,
                                "failed": failed,
                                "errors": errors,
                                "success_rate": (passed / total * 100) if total > 0 else 0,
                            }
                            history_db.save_run(
                                "standard",
                                url,
                                f"{filename} ({info['endpoints_count']} endpoints)"[:100],
                                0,
                                summary
                            )
                        except Exception:
                            pass

                    yield sse_event({
                        "type": "done",
                        "analysis": analysis,
                        "summary": {
                            "passed": passed,
                            "failed": failed,
                            "errors": errors,
                            "total": total,
                            "source": "openapi_file",
                        }
                    })
                    done_sent = True

                except Exception as e:
                    yield sse_event({"type": "error", "message": str(e)})

                finally:
                    if not done_sent:
                        passed = sum(1 for r in all_results if r.get("status") == "PASS")
                        failed = sum(1 for r in all_results if r.get("status") == "FAIL")
                        errors = sum(1 for r in all_results if r.get("status") == "ERROR")
                        total = len(all_results)
                        yield sse_event({
                            "type": "done",
                            "analysis": analysis,
                            "summary": {
                                "passed": passed,
                                "failed": failed,
                                "errors": errors,
                                "total": total,
                                "source": "openapi_file",
                            }
                        })

            except Exception as e:
                yield sse_event({"type": "error", "message": str(e)})

        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control':    'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection':        'keep-alive'
            }
        )

        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control':    'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection':        'keep-alive'
            }
        )

    except Exception as e:
        # Nettoyage si erreur avant le streaming
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        return jsonify({'error': str(e)}), 500


# ─── REPORT DOWNLOAD ──────────────────────────────────────────────────────────
@app.route("/download/report")
def download_report():
    """Télécharger un rapport en HTML, JSON, ou PDF."""
    url = request.args.get('url', '').strip()
    mode = request.args.get('mode', 'standard').strip()
    fmt = request.args.get('format', 'html').strip()
    run_id = request.args.get('run_id', '').strip()
    
    if not url:
        return jsonify({'error': "Paramètre 'url' obligatoire"}), 400
    
    # Récupérer les résultats du dernier run depuis HistoryDB
    if not history_db:
        return jsonify({'error': 'Base historique non disponible'}), 503
    
    # Récupérer le dernier run
    run_history = history_db.get_history(url, mode if mode != 'security' else 'SECURITY', limit=1)
    
    if not run_history or len(run_history) == 0:
        return jsonify({'error': 'Aucun rapport disponible'}), 404
    
    run_data = run_history[0]
    
    try:
        from core.reporter import Reporter
        from core.pdf_reporter import PDFReporter
        
        reporter = Reporter()
        
        if fmt == 'pdf':
            # PDF disponible uniquement pour sécurité
            if mode != 'security':
                return jsonify({'error': 'Format PDF disponible uniquement pour audits sécurité'}), 400
            
            pdf_reporter = PDFReporter()
            filepath = pdf_reporter.generate(run_data)
            if filepath and os.path.exists(filepath):
                return send_file(
                    filepath,
                    as_attachment=True,
                    download_name=f'ekengue-audit-{mode}-{run_data.get("run_at", "report")[:10]}.pdf',
                    mimetype='application/pdf'
                )
            else:
                return jsonify({'error': 'Erreur génération PDF'}), 500
        
        elif fmt == 'json':
            # Retourner les données brutes en JSON
            response = jsonify(run_data)
            response.headers['Content-Disposition'] = f'attachment; filename=ekengue-report-{mode}-{run_data.get("run_at", "report")[:10]}.json'
            return response, 200
        
        else:  # html (défaut)
            # Générer HTML
            html_content = reporter.generate_html(
                {
                    'scenario_title': f'Rapport {mode.upper()} - {url}',
                    'url': url,
                    'timestamp': run_data.get('run_at', ''),
                },
                run_data.get('all_results', [])
            )
            
            # Retourner directement le contenu HTML
            return html_content, 200, {
                'Content-Type': 'text/html; charset=utf-8',
                'Content-Disposition': f'attachment; filename=ekengue-report-{mode}-{run_data.get("run_at", "report")[:10]}.html'
            }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Erreur génération rapport: {str(e)}'}), 500


# ─── LAUNCH ───────────────────────────────────────────────────────────────────
def launch_web(port: int = 7777, open_browser: bool = True):
    """Lance le serveur web et ouvre le navigateur."""
    global history_db

    # Ne pas ré-instancier si déjà initialisé (flask run / import module)
    if HistoryDB and history_db is None:
        try:
            history_db = HistoryDB()
        except Exception as e:
            print(f"[HistoryDB] Erreur init : {e}")
            history_db = None

    print(f"\n{'='*55}")
    print(f"  🤖 QA Gemini Tool — Mission Control")
    print(f"  Dashboard : http://localhost:{port}")
    print(f"{'='*55}")
    print(f"  Ctrl+C pour arrêter")
    print()

    if open_browser:
        def _open():
            time.sleep(1.2)
            webbrowser.open(f"http://localhost:{port}")
        threading.Thread(target=_open, daemon=True).start()

    try:
        app.run(
            host="127.0.0.1",
            port=port,
            debug=False,
            threaded=True,
            use_reloader=False,
        )
    finally:
        # Cleanup
        if history_db:
            history_db.close()


if __name__ == "__main__":
    launch_web()