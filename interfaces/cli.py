"""
interfaces/cli.py
Interface CLI v2 — supporte les trois modes : standard, security, sentinel.
Gère : --output (HTML/JSON/TXT), --reset-baseline, --preset.
Utilise Rich si disponible, fallback texte sinon.
"""

import os
import sys
import time
import getpass
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor
from core.security_auditor import SecurityAuditor, SecurityCheck
from core.framework_detector import FrameworkDetector
from core.sentinel import SentinelRunner, BaselineSnapshot
from core.reporter import Reporter
from core.notifier import Notifier
from core.fix_advisor import FixAdvisor

try:
    from core.history_db import HistoryDB
except ImportError:
    HistoryDB = None

try:
    from core.auth_manager import AuthManager, AuthConfig
except ImportError:
    AuthManager = None
    AuthConfig = None

# Rich optionnel
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
    from rich.prompt import Prompt, Confirm
    from rich.rule import Rule
    from rich.text import Text
    HAS_RICH = True
except ImportError:
    HAS_RICH = False


def launch_cli(args):
    cli = CLIv2()
    cli.run(args)


class CLIv2:
    """Interface terminal complète pour QA Gemini Tool v2."""

    def __init__(self):
        self.console = Console() if HAS_RICH else None
        self.reporter = Reporter()
        self.notifier = None
        self.fix_advisor = None
        self._load_config()

    def _load_config(self):
        """Charge la config depuis qa_gemini.yml pour notifier et fix_advisor."""
        try:
            import yaml
            with open("qa_gemini.yml", "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
        except Exception:
            # Fallback simple YAML parsing
            cfg = self._parse_yaml_simple()

        # Charger config notifier
        notif_cfg = cfg.get("notifications", {})
        if notif_cfg:
            self.notifier = Notifier(notif_cfg)

        # Charger config fix advisor
        fix_cfg = cfg.get("fix_advisor", {})
        if fix_cfg.get("enabled"):
            self.fix_advisor = FixAdvisor()

    def _parse_yaml_simple(self) -> dict:
        """Parser YAML simple (fallback)."""
        try:
            with open("qa_gemini.yml", "r", encoding="utf-8") as f:
                content = f.read()
                # Simple parsing pour les cas basiques
                if "notifications:" in content:
                    return {"notifications": {}}
                return {}
        except Exception:
            return {}

    # ── Affichage ──────────────────────────────────────────────────────────────

    def print(self, msg, style=None):
        if HAS_RICH:
            self.console.print(msg, style=style)
        else:
            print(msg)

    def print_banner(self):
        if HAS_RICH:
            self.console.print(Panel(
                Text.from_markup(
                    "[bold cyan]⚡ QA Gemini Tool v2 — Mission Control[/bold cyan]\n"
                    "[dim]Tests QA · Audit Sécurité OWASP · Surveillance Sentinelle[/dim]"
                ),
                border_style="cyan", padding=(1, 4)
            ))
        else:
            print("=" * 60)
            print("  ⚡ QA GEMINI TOOL v2 — Mission Control")
            print("  Tests · Sécurité OWASP · Sentinelle")
            print("=" * 60)
        self.print("")

    def log(self, msg, style=None):
        ts = datetime.now().strftime("%H:%M:%S")
        if HAS_RICH:
            self.console.print(f"[dim]{ts}[/dim]  {msg}", style=style)
        else:
            print(f"[{ts}] {msg}")

    def section(self, title):
        if HAS_RICH:
            self.console.rule(f"[bold]{title}[/bold]")
        else:
            print(f"\n{'─'*60}\n  {title}\n{'─'*60}")

    def ask(self, prompt, default=None, password=False):
        if HAS_RICH:
            if password:
                return Prompt.ask(prompt, password=True, default=default or "")
            return Prompt.ask(prompt, default=default or "")
        if password:
            return getpass.getpass(f"{prompt}: ") or default or ""
        val = input(f"{prompt} [{default}]: " if default else f"{prompt}: ")
        return val.strip() or default or ""

    def confirm(self, msg, default=True):
        if HAS_RICH:
            return Confirm.ask(msg, default=default)
        ans = input(f"{msg} ({'o' if default else 'n'}/{'n' if default else 'o'}): ").lower()
        return ans in ("o", "oui", "y", "yes") if ans else default

    # ── Entrée principale ──────────────────────────────────────────────────────

    def run(self, args):
        self.print_banner()

        # Handle special commands first
        mode = getattr(args, "mode", "standard")
        
        # History command
        if mode == "history":
            self.show_history(args)
            return

        # Résoudre les valeurs manquantes
        base_url = getattr(args, "url", None) or self.ask("🌐 URL de l'application", "http://localhost:5000")
        api_key  = (
            getattr(args, "api_key", None)
            or os.environ.get("GEMINI_API_KEY", "")
            or self.ask("🔑 Clé API Gemini", password=True)
        )
        output_path = getattr(args, "output", None)
        reset_baseline = getattr(args, "reset_baseline", False)

        # Vérification de connectivité
        self._check_connectivity(base_url)

        # Auth configuration
        auth_config = self._prompt_auth_config()

        # Boucle interactive (si pas de scénario passé en argument)
        scenario_arg = getattr(args, "scenario", None)

        while True:
            if mode == "security":
                self._run_security(base_url, api_key, output_path, auth_config)
            elif mode == "sentinel":
                scenario = scenario_arg or self._ask_scenario(mode)
                if scenario.lower() in ("quit", "exit", "q"):
                    break
                self._run_sentinel(base_url, api_key, scenario, output_path, reset_baseline, auth_config)
            elif mode == "openapi":
                self._run_openapi(base_url, api_key, output_path, auth_config)
            else:
                scenario = scenario_arg or self._ask_scenario(mode)
                if scenario.lower() in ("quit", "exit", "q"):
                    break
                self._run_standard(base_url, api_key, scenario, output_path, auth_config)

            # Si tout vient des args, on ne boucle pas
            if scenario_arg or mode == "security":
                break

            if not self.confirm("\n🔄 Lancer un autre test ?", default=True):
                break
            reset_baseline = False  # Ne pas re-supprimer la baseline en boucle
            scenario_arg = None     # Redemander le scénario

        self.print("\n[cyan]👋 Au revoir ![/cyan]" if HAS_RICH else "\n👋 Au revoir !")

    # ── Configuration Authentification ─────────────────────────────────────────

    def _prompt_auth_config(self) -> dict | None:
        """Invite l'utilisateur à configurer l'authentification."""
        if not self.confirm("\n🔐 Avez-vous besoin d'authentification ?"):
            return None
        
        self.log("Configuring authentication...", style="cyan" if HAS_RICH else None)
        
        if HAS_RICH:
            auth_type = self.ask("Quel type d'authentification ?",
                               choices={"jwt": "JWT (Bearer token)", 
                                       "session": "Session cookies",
                                       "api_key": "API Key", 
                                       "basic": "HTTP Basic Auth"},
                               show_choices=True)
        else:
            auth_type = "jwt"
            print("Auth type: jwt (default)")
        
        config = {"type": auth_type}
        
        if auth_type in ("jwt", "session"):
            config["login_endpoint"] = self.ask("Login endpoint", default="/api/auth/login")
            config["method"] = self.ask("HTTP method", default="POST")
            
            # Credentials
            if HAS_RICH:
                email_or_username = self.ask("Email ou username")
            else:
                email_or_username = input("Email ou username: ").strip()
            
            config["credentials"] = {
                "email" if "@" in email_or_username else "username": email_or_username,
                "password": getpass.getpass("Password: ")
            }
            
            config["token_path"] = self.ask("Token path (notation pointée, ex: token, data.access_token)", 
                                           default="token")
            config["header_name"] = "Authorization"
            config["header_prefix"] = "Bearer"
            
        elif auth_type == "api_key":
            config["api_key"] = getpass.getpass("API Key: ")
            config["header_name"] = self.ask("Header name", default="X-API-Key")
            
        elif auth_type == "basic":
            if HAS_RICH:
                username = self.ask("Username")
            else:
                username = input("Username: ").strip()
            password = getpass.getpass("Password: ")
            config["credentials"] = {"username": username, "password": password}
        
        self.log("✅ Authentication configured", style="green" if HAS_RICH else None)
        return config

    # ── Mode Standard ──────────────────────────────────────────────────────────

    def _run_standard(self, base_url: str, api_key: str, scenario: str, output_path: str = None, 
                      auth_config: dict = None):
        self.section("Tests QA — Mode Standard")

        # 1. Générer le plan
        test_plan = self._generate_plan(api_key, base_url, scenario)
        if not test_plan:
            return

        self._display_plan_table(test_plan)

        if not self.confirm("\n▶️  Exécuter ce plan ?"):
            self.log("Exécution annulée.", style="yellow")
            return

        # 2. Exécuter
        executor = TestExecutor(base_url, auth_config=auth_config)
        
        # Afficher statut authentification
        if auth_config and executor._auth_report:
            auth_msg = executor._auth_report.get("message", "")
            self.log(f"✅ {auth_msg}", style="green" if HAS_RICH else None)
        
        all_results = []

        if HAS_RICH:
            steps = test_plan.get("steps", [])
            with Progress(
                SpinnerColumn(), TextColumn("{task.description}"),
                BarColumn(bar_width=30), TextColumn("{task.completed}/{task.total}"),
                console=self.console
            ) as progress:
                task = progress.add_task("⚡ Exécution...", total=len(steps))
                for step_def in steps:
                    r = executor._execute_step(step_def)
                    all_results.append(r.to_dict())
                    icon = "✅" if r.status == "PASS" else "❌" if r.status == "FAIL" else "⚠️"
                    progress.update(task, advance=1,
                                    description=f"{icon} {r.description[:45]}")
                    time.sleep(0.05)
        else:
            for i, step_def in enumerate(test_plan.get("steps", []), 1):
                r = executor._execute_step(step_def)
                all_results.append(r.to_dict())
                icon = "✅" if r.status == "PASS" else "❌"
                print(f"  {icon} [{i}] {r.description} — {r.message}")
                time.sleep(0.05)

        # 3. Résultats
        self._print_standard_summary(all_results)

        # 4. Analyse IA
        ai_analysis = ""
        try:
            agent = GeminiAgent(api_key)
            self.log("🧠 Analyse IA des résultats...", style="dim")
            ai_analysis = agent.analyze_results(test_plan, all_results)
            self.print(f"\n[purple]🧠 Analyse IA :[/purple] {ai_analysis}" if HAS_RICH
                       else f"\n🧠 Analyse IA : {ai_analysis}")
        except Exception:
            pass

        # 5. Save to history
        if HistoryDB:
            try:
                db = HistoryDB()
                passed = sum(1 for r in all_results if r.get("status") == "PASS")
                total = len(all_results)
                summary = {
                    "total": total,
                    "passed": passed,
                    "failed": sum(1 for r in all_results if r.get("status") == "FAIL"),
                    "errors": sum(1 for r in all_results if r.get("status") == "ERROR"),
                    "success_rate": (passed / total * 100) if total > 0 else 0,
                }
                # Extract load_test_metrics from LOAD_TEST actions
                load_test_metrics = [r.get("load_metrics") for r in all_results if r.get("load_metrics")]
                db.save_run("standard", base_url, scenario[:100], 0, summary,
                           load_test_metrics=load_test_metrics if load_test_metrics else None)
                db.close()
            except Exception:
                pass  # Ignore history failures

        # 6. Rapport
        self._save_output(output_path, "standard", test_plan, all_results, base_url,
                          ai_analysis=ai_analysis)

    # ── Mode Security ─────────────────────────────────────────────────────────

    def _run_security(self, base_url: str, api_key: str, output_path: str = None, 
                      auth_config: dict = None):
        self.section("Audit de Sécurité OWASP")

        # Afficher statut authentification si configuré
        if auth_config:
            auth_type = auth_config.get("type", "unknown")
            self.log(f"🔐 Auth configurée: {auth_type}", style="cyan" if HAS_RICH else None)

        app_desc = self.ask("📋 Description de l'application (optionnel)", default="")

        # ═══════════════════════════════════════════════════════════════════
        # ÉTAPE 1: Détecter le framework (Phase 1.3)
        # ═══════════════════════════════════════════════════════════════════
        if HAS_RICH:
            self.console.print("[dim]Détection du framework API...[/dim]")
        else:
            print("Détection du framework...")

        try:
            detector = FrameworkDetector()
            framework, confidence = detector.detect(base_url, app_desc, verbose=False)
            self.log(f"🔍 Framework détecté : {framework.upper()} ({confidence:.0%})", 
                    style="cyan" if HAS_RICH else None)
        except Exception as e:
            framework = "generic"
            confidence = 0.0
            self.log(f"⚠️  Détection échouée, fallback à 'generic': {e}", 
                    style="yellow" if HAS_RICH else None)

        if HAS_RICH:
            self.console.print("[dim]Génération du plan d'audit par Gemini...[/dim]")
        else:
            print("Génération du plan d'audit...")

        # ═══════════════════════════════════════════════════════════════════
        # ÉTAPE 2: Créer l'auditer avec le framework détecté
        # ═══════════════════════════════════════════════════════════════════
        # 1. Générer le plan d'audit
        try:
            auditor = SecurityAuditor(base_url, api_key, framework=framework)
            audit_plan = auditor.generate_audit_plan(app_desc)
        except Exception as e:
            self.log(f"❌ Erreur : {e}", style="red")
            return

        # Compter les checks
        all_check_defs = []
        for cat in audit_plan.get("owasp_checks", []):
            for check in cat.get("checks", []):
                check["_cat"] = cat.get("category", "")
                check["_owasp"] = cat.get("id", "")
                all_check_defs.append(check)

        total = len(all_check_defs)
        self.log(f"✅ Plan généré : {total} checks OWASP", style="green" if HAS_RICH else None)

        # 2. Exécuter les checks
        all_results = []
        vulns = []

        if HAS_RICH:
            with Progress(
                SpinnerColumn(), TextColumn("{task.description}"),
                BarColumn(bar_width=30), TextColumn("{task.completed}/{task.total}"),
                console=self.console
            ) as progress:
                task = progress.add_task("🔍 Audit en cours...", total=total)
                for check_def in all_check_defs:
                    check = SecurityCheck(check_def)
                    auditor._run_check(check)
                    r = check.to_dict()
                    r["category"] = check_def.get("_cat", "")
                    r["owasp_id"]  = check_def.get("_owasp", "")
                    all_results.append(r)
                    if r["status"] == "VULN":
                        vulns.append(r)
                        progress.update(task, advance=1,
                            description=f"⚠️  VULN [{r['severity']}] {r['name'][:40]}")
                    else:
                        progress.update(task, advance=1,
                            description=f"✅ {r.get('name', r.get('description',''))[:45]}")
                    time.sleep(0.08)
        else:
            for i, check_def in enumerate(all_check_defs, 1):
                check = SecurityCheck(check_def)
                auditor._run_check(check)
                r = check.to_dict()
                r["owasp_id"] = check_def.get("_owasp", "")
                all_results.append(r)
                if r["status"] == "VULN":
                    vulns.append(r)
                    print(f"  ⚠️  [{i}/{total}] VULN [{r['severity']}] {r['name']}")
                else:
                    print(f"  ✅ [{i}/{total}] {r.get('name','')[:55]}")
                time.sleep(0.08)

        # 3. Score
        score = auditor.calculate_score(all_results)
        self._print_security_summary(score, vulns)

        # 4. Générer des fixes (optionnel, si disponible)
        fixes = []
        if self.fix_advisor and vulns:
            self.log("🔧 Génération des recommendations de fix par Gemini...", style="dim")
            try:
                # ═══════════════════════════════════════════════════════
                # UTILISER LE FRAMEWORK DÉTECTÉ AU LIEU DE HARDCODER
                # ═══════════════════════════════════════════════════════
                fixes = self.fix_advisor.generate_fixes_batch(
                    vulns,
                    app_framework=framework,  # ✅ Framework détecté, pas "flask" hardcodé
                    app_description=app_desc or ""
                )
                if fixes:
                    self.log(f"✅ {len(fixes)} correction(s) générée(s)", style="green")
                    self._print_fixes(fixes)
            except Exception as e:
                self.log(f"⚠️  Erreur Fix Advisor: {e}", style="yellow")

        # 5. Envoyer notifications (optionnel)
        if self.notifier and vulns:
            critical = [v for v in vulns if v.get("severity") == "CRITICAL"]
            high = [v for v in vulns if v.get("severity") == "HIGH"]
            
            if critical or high:
                self.log("📤 Envoi des notifications...", style="dim")
                notify_result = self.notifier.notify_security_vulns(base_url, score, vulns)
                if notify_result.get("sent_to"):
                    self.log(f"✅ Notifications envoyées à: {', '.join(notify_result['sent_to'])}", style="green")

        # 6. Rapport
        self._save_output(output_path, "security", audit_plan, all_results, base_url,
                          score=score, audit_plan=audit_plan, fixes=fixes)

    # ── Mode Sentinel ─────────────────────────────────────────────────────────

    def _run_sentinel(self, base_url: str, api_key: str, scenario: str,
                      output_path: str = None, reset_baseline: bool = False, 
                      auth_config: dict = None):
        self.section("Mode Sentinelle — Surveillance")

        # Afficher statut authentification si configuré
        if auth_config:
            auth_type = auth_config.get("type", "unknown").upper()
            self.log(f"🔐 Auth configurée: {auth_type}", style="cyan" if HAS_RICH else None)

        sentinel = SentinelRunner(base_url)

        if reset_baseline:
            sentinel.delete_baseline()
            self.log("🗑  Baseline supprimée — sera recréée à cette exécution.", style="yellow")

        # Infos baseline existante
        baseline_info_before = sentinel.get_baseline_info()
        if baseline_info_before:
            self.log(
                f"📌 Baseline trouvée : créée le {baseline_info_before['created_at'][:19]}",
                style="dim"
            )
        else:
            self.log("ℹ️  Aucune baseline — cette exécution servira de référence.", style="cyan")

        # 1. Générer le plan
        test_plan = self._generate_plan(api_key, base_url, scenario)
        if not test_plan:
            return

        # 2. Exécuter avec sentinel (streaming manuel)
        import requests as req_lib
        from urllib.parse import urljoin

        steps = test_plan.get("steps", [])
        session = req_lib.Session()
        session.headers.update({"User-Agent": "QA-Gemini-Sentinel/1.0"})
        current_snapshot = BaselineSnapshot(base_url, test_plan.get("scenario_title", ""))
        all_results = []
        last_response = None
        last_json = None

        def _execute_step(step_def):
            nonlocal last_response, last_json
            action = step_def.get("action", "")
            endpoint = step_def.get("endpoint", "/")
            start_ts = time.time()
            result = {
                "step": step_def.get("step", 0),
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
                    url = urljoin(base_url.rstrip("/") + "/", endpoint.lstrip("/"))
                    kwargs = {"timeout": 10, "verify": False, "allow_redirects": True}
                    if step_def.get("data") and action in ("POST_REQUEST", "PUT_REQUEST"):
                        kwargs["json"] = step_def["data"]
                    resp = session.request(method, url, **kwargs)
                    last_response = resp
                    dur = int((time.time() - start_ts) * 1000)
                    body_size = len(resp.content)
                    json_keys = []
                    try:
                        bj = resp.json()
                        json_keys = list(bj.keys()) if isinstance(bj, dict) else []
                        last_json = bj
                    except Exception:
                        last_json = None
                    current_snapshot.add_step(endpoint, method, resp.status_code,
                                              dur, body_size, json_keys)
                    result.update({
                        "status": "PASS", "response_status": resp.status_code,
                        "duration_ms": dur, "body_size": body_size, "json_keys": json_keys,
                        "message": f"{method} {endpoint} → {resp.status_code} ({dur}ms)",
                    })
                elif action == "CHECK_STATUS" and last_response:
                    expected = step_def.get("expected_status", 200)
                    actual = last_response.status_code
                    passed = actual == expected
                    result.update({
                        "status": "PASS" if passed else "FAIL",
                        "response_status": actual,
                        "message": f"HTTP {actual} {'= ✓' if passed else f'≠ {expected} ✗'}",
                    })
                elif action == "CHECK_CONTENT" and last_response:
                    text = step_def.get("text", "")
                    found = text.lower() in last_response.text.lower()
                    result.update({
                        "status": "PASS" if found else "FAIL",
                        "message": f"'{text}' {'trouvé ✓' if found else 'introuvable ✗'}",
                    })
                else:
                    result["status"] = "PASS"
                    result["message"] = f"Action '{action}'"
            except Exception as ex:
                result["status"] = "ERROR"
                result["message"] = str(ex)[:100]

            result["duration_ms"] = result.get("duration_ms") or int((time.time() - start_ts) * 1000)
            return result

        if HAS_RICH:
            with Progress(
                SpinnerColumn(), TextColumn("{task.description}"),
                BarColumn(bar_width=30), TextColumn("{task.completed}/{task.total}"),
                console=self.console
            ) as progress:
                task = progress.add_task("👁  Surveillance...", total=len(steps))
                for step_def in steps:
                    r = _execute_step(step_def)
                    all_results.append(r)
                    icon = "✅" if r["status"] == "PASS" else "❌"
                    progress.update(task, advance=1,
                                    description=f"{icon} {r['description'][:45]}")
                    time.sleep(0.05)
        else:
            for i, step_def in enumerate(steps, 1):
                r = _execute_step(step_def)
                all_results.append(r)
                icon = "✅" if r["status"] == "PASS" else "❌"
                print(f"  {icon} [{i}] {r['description']} — {r['message']}")
                time.sleep(0.05)

        # 3. Comparaison baseline
        baseline = sentinel.load_baseline()
        regressions = []
        baseline_info = None

        if baseline:
            regressions = [r.to_dict() for r in sentinel._compare(baseline, current_snapshot)]
            baseline_info = {
                "exists": True,
                "created_at": baseline.created_at,
                "plan_title": baseline.plan_title,
                "steps_count": len(baseline.steps),
            }
        else:
            sentinel.save_baseline(current_snapshot)
            baseline_info = {
                "exists": False,
                "message": "Baseline créée — référence pour les prochains tests.",
            }

        passed = sum(1 for r in all_results if r.get("status") == "PASS")
        reg_critical = sum(1 for r in regressions if r.get("severity") == "CRITICAL")
        reg_warn = sum(1 for r in regressions if r.get("severity") == "WARNING")
        health = ("CRITICAL" if reg_critical > 0 or
                  sum(1 for r in all_results if r.get("status") == "FAIL") > 2
                  else "DEGRADED" if reg_warn > 0 or
                  sum(1 for r in all_results if r.get("status") == "FAIL") > 0
                  else "HEALTHY")

        summary = {
            "total_steps": len(all_results),
            "passed": passed,
            "failed": sum(1 for r in all_results if r.get("status") in ("FAIL", "ERROR")),
            "errors": sum(1 for r in all_results if r.get("status") == "ERROR"),
            "regressions_total": len(regressions),
            "regressions_critical": reg_critical,
            "regressions_warning": reg_warn,
            "health_status": health,
        }

        # 4. Affichage
        self._print_sentinel_summary(summary, regressions, baseline_info)

        # 5. Envoyer notifications si régressions critiques (optionnel)
        if self.notifier and regressions:
            critical = [r for r in regressions if r.get("severity") == "CRITICAL"]
            if critical:
                self.log("📤 Envoi des alertes de régression...", style="dim")
                notify_result = self.notifier.notify_sentinel_critical(base_url, regressions, summary)
                if notify_result.get("sent_to"):
                    self.log(f"✅ Alertes envoyées à: {', '.join(notify_result['sent_to'])}", style="green")

        # 6. Rapport
        self._save_output(output_path, "sentinel", test_plan, all_results, base_url,
                          regressions=regressions, baseline_info=baseline_info, summary=summary)

    # ── Affichage résultats ────────────────────────────────────────────────────

    def _print_standard_summary(self, results: list):
        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        errors = sum(1 for r in results if r.get("status") == "ERROR")
        total = len(results)
        rate = (passed / total * 100) if total else 0

        self.print("")
        if HAS_RICH:
            color = "green" if failed == 0 and errors == 0 else "red"
            self.console.rule(f"[{color}]{'✅ SUCCÈS' if failed==0 and errors==0 else '❌ ÉCHECS'} — {passed}/{total} ({rate:.0f}%)[/{color}]")
            for r in results:
                icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️"}.get(r.get("status"), "?")
                status_style = {"PASS": "green", "FAIL": "red", "ERROR": "yellow"}.get(r.get("status"), "dim")
                self.console.print(
                    f"  {icon}  [dim]étape {r.get('step')}[/dim]  [{status_style}]{r.get('message','')}[/{status_style}]"
                    f"  [dim]{r.get('duration_ms',0)}ms[/dim]"
                )
        else:
            print(f"\n{'SUCCÈS' if failed==0 and errors==0 else 'ÉCHECS'} — {passed}/{total} ({rate:.0f}%)")
            for r in results:
                icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️"}.get(r.get("status"), "?")
                print(f"  {icon} {r.get('message','')}  ({r.get('duration_ms',0)}ms)")

    def _print_security_summary(self, score: dict, vulns: list):
        grade = score.get("grade", "?")
        s = score.get("score", 0)
        risk = score.get("risk_level", "?")
        grade_color = {"A": "green", "B": "green", "C": "yellow", "D": "red", "F": "red"}.get(grade, "dim")

        self.print("")
        if HAS_RICH:
            self.console.rule("[bold]Résultat Audit Sécurité")
            self.console.print(
                f"\n  Score : [{grade_color}]{s}/100  Grade {grade}[/{grade_color}]"
                f"  — Risque [bold]{risk}[/bold]"
            )
            self.console.print(
                f"  {score.get('passed',0)} checks passés  ·  "
                f"[red]{len(vulns)} vulnérabilité(s)[/red]  ·  "
                f"{score.get('errors',0)} erreurs\n"
            )
            if vulns:
                t = Table(show_header=True, header_style="bold red", border_style="dim")
                t.add_column("Sévérité", width=10)
                t.add_column("OWASP", width=6)
                t.add_column("Vulnérabilité", width=40)
                t.add_column("Endpoint", width=20)
                for v in vulns:
                    sev_color = {"CRITICAL": "red", "HIGH": "orange3", "MEDIUM": "yellow"}.get(v.get("severity"), "dim")
                    t.add_row(
                        f"[{sev_color}]{v.get('severity')}[/{sev_color}]",
                        v.get("owasp_id", "?"),
                        v.get("name", v.get("description", ""))[:40],
                        v.get("endpoint", "?"),
                    )
                self.console.print(t)
        else:
            print(f"\nSCORE : {s}/100 — Grade {grade} — Risque {risk}")
            print(f"  {score.get('passed',0)} passés · {len(vulns)} vulnérabilité(s)")
            if vulns:
                print("\n  VULNÉRABILITÉS :")
                for v in vulns:
                    print(f"  ⚠️  [{v.get('severity')}] {v.get('name','')} — {v.get('endpoint','')}")

    def _print_fixes(self, fixes: list):
        """Affiche les recommendations de fix générées par Gemini."""
        if not fixes:
            return

        self.print("")
        if HAS_RICH:
            self.console.rule("[bold cyan]📋 Guide de Remédiation — Code Corrigé")
            for idx, fix in enumerate(fixes, 1):
                sev_color = {
                    "CRITICAL": "red", "HIGH": "orange3", "MEDIUM": "yellow"
                }.get(fix.get("severity"), "dim")
                
                # En-tête
                self.console.print(
                    f"\n  [{sev_color}]█[/{sev_color}] "
                    f"{idx}. [{sev_color}]{fix.get('severity')}[/{sev_color}] "
                    f"[bold]{fix.get('vulnerability_type', '?')}[/bold]"
                )
                self.console.print(f"     Endpoint: [cyan]{fix.get('endpoint', '?')}[/cyan]")
                
                # Cause racine
                if fix.get("root_cause"):
                    self.console.print(f"     Cause: {fix['root_cause']}")
                
                # Code AVANT/APRÈS (panel)
                if fix.get("affected_code") and fix.get("fixed_code"):
                    from rich.panel import Panel
                    from rich.syntax import Syntax
                    
                    before_code = fix["affected_code"][:250]
                    after_code = fix["fixed_code"][:250]
                    
                    before_panel = Panel(
                        before_code, title="[red]❌ AVANT (VULNÉRABLE)[/red]",
                        border_style="red", expand=False
                    )
                    after_panel = Panel(
                        after_code, title="[green]✅ APRÈS (CORRIGÉ)[/green]",
                        border_style="green", expand=False
                    )
                    
                    self.console.print(before_panel)
                    self.console.print(after_panel)
                elif fix.get("fixed_code"):
                    self.console.print("     [green]✓ Code corrigé:[/green]")
                    self.console.print(f"       [dim]{fix['fixed_code'][:200]}[/dim]")
                
                # Explication
                if fix.get("explanation"):
                    self.console.print(f"     [dim]💡 {fix['explanation'][:120]}[/dim]")
                
                # Test case
                if fix.get("test_case"):
                    self.console.print(f"     [dim]🧪 Test: {fix['test_case'][:100]}[/dim]")
                
                # Références
                if fix.get("references"):
                    refs_str = " • ".join(fix["references"][:2])
                    self.console.print(f"     [dim]📚 {refs_str}[/dim]")
        else:
            # Fallback plain text
            print("\n" + "="*60)
            print("GUIDE DE REMÉDIATION")
            print("="*60)
            for idx, fix in enumerate(fixes, 1):
                print(f"\n{idx}. [{fix.get('severity')}] {fix.get('vulnerability_type', '?')}")
                print(f"   Endpoint: {fix.get('endpoint', '?')}")
                if fix.get("root_cause"):
                    print(f"   Cause: {fix['root_cause']}")
                if fix.get("explanation"):
                    print(f"   Solution: {fix['explanation'][:120]}")
                if fix.get("test_case"):
                    print(f"   Test: {fix['test_case'][:100]}")

    def _print_sentinel_summary(self, summary: dict, regressions: list, baseline_info: dict):
        health = summary.get("health_status", "?")
        health_color = {"HEALTHY": "green", "DEGRADED": "yellow", "CRITICAL": "red"}.get(health, "dim")
        health_icon = {"HEALTHY": "✅", "DEGRADED": "⚠️", "CRITICAL": "🔴"}.get(health, "?")

        self.print("")
        if HAS_RICH:
            self.console.rule("[bold]Résultat Sentinelle")
            self.console.print(
                f"\n  Santé : [{health_color}]{health_icon} {health}[/{health_color}]"
                f"  ·  {summary['passed']}/{summary['total_steps']} étapes OK"
                f"  ·  {summary['regressions_total']} régression(s)\n"
            )
            if baseline_info and not baseline_info.get("exists"):
                self.console.print("[cyan]  ✅ Baseline créée — référence pour les prochains tests.[/cyan]\n")
            if regressions:
                t = Table(show_header=True, header_style="bold yellow", border_style="dim")
                t.add_column("Sévérité", width=10)
                t.add_column("Type", width=24)
                t.add_column("Endpoint", width=22)
                t.add_column("Détail", width=35)
                sev_colors = {"CRITICAL": "red", "WARNING": "yellow", "INFO": "blue"}
                for r in regressions:
                    c = sev_colors.get(r.get("severity"), "dim")
                    t.add_row(
                        f"[{c}]{r.get('severity')}[/{c}]",
                        r.get("label", r.get("type", "")),
                        r.get("endpoint", "?"),
                        r.get("details", "")[:35],
                    )
                self.console.print(t)
            else:
                self.console.print("[green]  ✅ Aucune régression — comportement identique à la baseline.[/green]")
        else:
            print(f"\nSANTÉ : {health_icon} {health}")
            print(f"  {summary['passed']}/{summary['total_steps']} OK · {summary['regressions_total']} régression(s)")
            if baseline_info and not baseline_info.get("exists"):
                print("  ✅ Baseline créée.")
            for r in regressions:
                print(f"  ⚠️  [{r.get('severity')}] {r.get('label','')} sur {r.get('endpoint','')}")
                print(f"      {r.get('baseline','')} → {r.get('current','')}")

    def _display_plan_table(self, test_plan: dict):
        title = test_plan.get("scenario_title", "Plan de test")
        steps = test_plan.get("steps", [])

        if HAS_RICH:
            self.console.print(f"\n[bold green]✅ Plan :[/bold green] {title}  [dim]({len(steps)} étapes)[/dim]\n")
            t = Table(show_header=True, header_style="bold cyan", border_style="dim")
            t.add_column("#", width=4)
            t.add_column("Action", width=18)
            t.add_column("Description", width=38)
            t.add_column("Attendu", width=28)
            for step in steps:
                t.add_row(
                    str(step.get("step", "")),
                    step.get("action", ""),
                    step.get("description", ""),
                    step.get("expected", ""),
                )
            self.console.print(t)
        else:
            print(f"\n✅ Plan : {title} ({len(steps)} étapes)")
            for step in steps:
                print(f"  {step.get('step')}. [{step.get('action')}] {step.get('description')}")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _check_connectivity(self, base_url: str):
        executor = TestExecutor(base_url)
        self.log(f"Vérification de {base_url}...", style="dim")
        ok, msg = executor.check_connectivity()
        if ok:
            self.log(f"✅ {msg}", style="green")
        else:
            self.log(f"⚠️  {msg} (l'application n'est peut-être pas démarrée)", style="yellow")

    def _generate_plan(self, api_key: str, base_url: str, scenario: str):
        agent = GeminiAgent(api_key)
        if not agent.is_configured():
            self.log("❌ Clé API Gemini manquante — définissez GEMINI_API_KEY.", style="red")
            return None
        try:
            if HAS_RICH:
                with self.console.status("[purple]🧠 Gemini génère le plan...[/purple]"):
                    return agent.generate_test_plan(scenario, base_url)
            else:
                print("🧠 Génération du plan par Gemini...")
                return agent.generate_test_plan(scenario, base_url)
        except Exception as e:
            self.log(f"❌ Erreur Gemini : {e}", style="red")
            return None

    def _ask_scenario(self, mode: str = "standard") -> str:
        prompts = {
            "standard": "📝 Scénario de test (ou 'quit' pour quitter)",
            "sentinel": "👁  Scénario à surveiller (ou 'quit' pour quitter)",
        }
        prompt = prompts.get(mode, "📝 Scénario")
        if HAS_RICH:
            self.console.print("\n[dim]Exemples : 'Tester la page d\\'accueil', 'Vérifier l\\'API /api/users'[/dim]")
            return Prompt.ask(f"\n{prompt}")
        return input(f"\n{prompt}: ").strip()

    def _resolve_auth_config(self, base_url: str, api_key: str = None) -> dict:
        """Resolve auth configuration from config file or interactive prompt."""
        try:
            import yaml
            with open("qa_gemini.yml", "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
        except Exception:
            cfg = self._parse_yaml_simple()
        
        auth_cfg = cfg.get("auth", {})
        
        if auth_cfg.get("type") not in (None, "none"):
            return auth_cfg
        
        # Interactive auth config if requested
        if self.confirm("\n🔐 Configurer l'authentification ?", default=False):
            return self._ask_auth_config_interactive()
        
        return {}

    def _ask_auth_config_interactive(self) -> dict:
        """Ask user for auth configuration interactively."""
        if not HAS_RICH:
            return {}
        
        auth_type = Prompt.ask(
            "\n🔐 Type d'auth", 
            choices=["none", "jwt", "session", "api_key", "basic"],
            default="none"
        )
        
        if auth_type == "none":
            return {}
        
        config = {"type": auth_type}
        
        if auth_type == "jwt":
            config["login_endpoint"] = Prompt.ask("Login endpoint", default="/api/auth/login")
            config["method"] = "POST"
            config["credentials"] = {
                "email": Prompt.ask("Email"),
                "password": Prompt.ask("Password", password=True),
            }
            config["token_path"] = Prompt.ask("Token path in response", default="token")
            config["header_name"] = "Authorization"
            config["header_prefix"] = "Bearer"
        
        elif auth_type == "api_key":
            config["api_key"] = Prompt.ask("API Key", password=True)
            config["api_key_param"] = Prompt.ask("Param name (header or query)", default="X-Api-Key")
        
        elif auth_type == "basic":
            config["credentials"] = {
                "username": Prompt.ask("Username"),
                "password": Prompt.ask("Password", password=True),
            }
        
        return config

    def _run_openapi(self, base_url: str, api_key: str, output_path: str|None, auth_config: dict|None):
        """Lance le mode OpenAPI complet avec auto-découverte et test."""
        from core.openapi_parser import OpenAPIParser
        
        self.section("Mode OpenAPI — Auto-découverte et Test")
        
        parser = OpenAPIParser(base_url)
        
        # Auto-découverte
        self.log("🔍 Découverte automatique de la spec OpenAPI...", style="cyan")
        found_url = parser.auto_discover()
        
        if not found_url:
            spec_url = self.ask("📋 URL ou chemin local de la spec OpenAPI", "")
            if not spec_url:
                self.print("[red]❌ Spec OpenAPI non trouvée et non fournie.[/red]" if HAS_RICH 
                          else "❌ Spec manquante.")
                return
            if spec_url.startswith("http"):
                parser.load_from_url(spec_url)
            else:
                parser.load_from_file(spec_url)
        else:
            self.log(f"✅ Spec trouvée : {found_url}", style="green")
        
        # Obtenir infos
        info = parser.get_info()
        self.print(f"[bold]{info['title']}[/bold] v{info['version']}" if HAS_RICH 
                  else f"{info['title']} v{info['version']}")
        self.log(f"{info['endpoints_count']} endpoints documentés", style="dim")
        
        # Choix du mode de génération
        if HAS_RICH:
            test_mode = self.ask("Mode de génération", "standard",
                               choices={"standard": "Happy path + erreurs basiques",
                                       "thorough": "Standard + edge cases",
                                       "security": "Orienté failles OWASP"})
        else:
            print("\nMode de génération (standard/thorough/security) :")
            test_mode = input("  Choix [standard]: ").strip() or "standard"
        
        enrich = self.confirm("🧠 Enrichir avec Gemini (cas d'erreur intelligents) ?", default=bool(api_key))
        
        # Génération du plan
        self.log("📋 Génération du plan de test...", style="cyan")
        test_plan = parser.generate_test_plan(mode=test_mode)
        
        # Enrichissement optionnel
        if enrich and api_key:
            self.log("🧠 Enrichissement Gemini...", style="purple")
            try:
                agent = GeminiAgent(api_key)
                test_plan = agent.enrich_openapi_plan(test_plan, base_url)
            except Exception as e:
                self.log(f"⚠️  Enrichissement échoué : {e}", style="yellow")
        
        # Afficher le plan
        steps = test_plan.get("steps", [])
        self.print(f"\n[green]✅ {len(steps)} étapes générées[/green]" if HAS_RICH 
                  else f"\n✅ {len(steps)} étapes générées")
        
        if not self.confirm("\n[bold]▶ Exécuter ?[/bold]" if HAS_RICH else "Exécuter ?"):
            return
        
        # Exécution
        executor = TestExecutor(base_url, auth_config=auth_config)
        
        # Auth si configurée
        if auth_config:
            try:
                auth_report = executor.authenticate()
                self.log(f"✅ Authentification OK", style="green")
            except Exception as e:
                self.log(f"⚠️  Auth échouée : {e}", style="yellow")
        
        # Exécution avec barre de progrès
        all_results = []
        if HAS_RICH:
            from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
            with Progress(
                SpinnerColumn(),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                task = progress.add_task("[cyan]Exécution...", total=len(steps))
                for step_def in steps:
                    try:
                        result_obj = executor._execute_step(step_def)
                        all_results.append(result_obj.to_dict())
                        progress.update(task, advance=1)
                    except Exception as e:
                        all_results.append({"step": len(all_results)+1, "status": "ERROR", "message": str(e)})
        else:
            for i, step_def in enumerate(steps, 1):
                try:
                    result_obj = executor._execute_step(step_def)
                    all_results.append(result_obj.to_dict())
                    print(f"  [{i}/{len(steps)}] ✅")
                except Exception as e:
                    all_results.append({"step": len(all_results)+1, "status": "ERROR", "message": str(e)})
        
        # Résultats
        passed = sum(1 for r in all_results if r.get("status") == "PASS")
        failed = sum(1 for r in all_results if r.get("status") == "FAIL")
        errors = sum(1 for r in all_results if r.get("status") == "ERROR")
        
        self.print("")
        self._display_summary_table([
            ("Passed", passed),
            ("Failed", failed),
            ("Errors", errors),
            ("Total", len(all_results)),
        ])
        
        # Sauvegarder le rapport
        if output_path:
            try:
                saved = self.reporter.auto_save("openapi", output_path, test_plan, all_results, base_url)
                self.log(f"📄 Rapport sauvegardé : {saved}", style="green")
            except Exception as e:
                self.log(f"⚠️  Impossible de sauvegarder le rapport : {e}", style="yellow")

    def show_history(self, args):
        """Display run history."""
        if not HistoryDB:
            self.log("❌ HistoryDB not available", style="red")
            return
        
        db = HistoryDB()
        
        try:
            base_url = getattr(args, "url", None) or self.ask("🌐 URL de l'application", "http://localhost:5000")
            mode = getattr(args, "mode", "TESTS").upper()
            days = getattr(args, "days", 30)
            export_path = getattr(args, "export", None)
            
            history = db.get_history(base_url, mode, limit=100)
            
            if not history:
                self.log(f"Aucun historique pour {base_url} en mode {mode}", style="yellow")
                return
            
            if HAS_RICH:
                table = Table(title=f"📊 Historique — {mode}")
                table.add_column("Date", style="cyan")
                table.add_column("Passed", style="green")
                table.add_column("Failed", style="red")
                table.add_column("Success %", style="blue")
                table.add_column("Duration", style="magenta")
                
                for run in history[:20]:  # Last 20
                    date_str = run.get("run_at", "")[:19]  # YYYY-MM-DD HH:MM:SS
                    passed = run.get("passed", 0)
                    failed = run.get("failed", 0)
                    rate = run.get("success_rate", 0)
                    duration = run.get("duration_s", 0)
                    
                    table.add_row(
                        date_str,
                        str(passed),
                        str(failed),
                        f"{rate:.1f}%",
                        f"{duration:.1f}s"
                    )
                
                self.print("\n")
                self.console.print(table)
            else:
                print(f"\n📊 Historique — {mode}")
                print(f"{'Date':<20} {'Passed':<8} {'Failed':<8} {'Success %':<12} {'Duration':<10}")
                print("─" * 60)
                for run in history[:20]:
                    date_str = run.get("run_at", "")[:19]
                    passed = run.get("passed", 0)
                    failed = run.get("failed", 0)
                    rate = run.get("success_rate", 0)
                    duration = run.get("duration_s", 0)
                    print(f"{date_str:<20} {passed:<8} {failed:<8} {rate:>10.1f}% {duration:>8.1f}s")
            
            # Export optionnel
            if export_path:
                import json
                with open(export_path, "w") as f:
                    json.dump(history, f, indent=2)
                self.log(f"✅ Exported to {export_path}", style="green")
        
        finally:
            db.close()

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _check_connectivity(self, base_url: str):
        executor = TestExecutor(base_url)
        self.log(f"Vérification de {base_url}...", style="dim")
        ok, msg = executor.check_connectivity()
        if ok:
            self.log(f"✅ {msg}", style="green")
        else:
            self.log(f"⚠️  {msg} (l'application n'est peut-être pas démarrée)", style="yellow")

        try:
            saved = self.reporter.auto_save(mode, output_path, test_plan, results, base_url, **kwargs)
            if HAS_RICH:
                self.console.print(f"\n[dim]📄 Rapport sauvegardé : {saved}[/dim]")
            else:
                print(f"\n📄 Rapport : {saved}")
        except Exception as e:
            self.log(f"⚠️  Impossible de sauvegarder le rapport : {e}", style="yellow")