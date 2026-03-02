"""
core/reporter.py
Génère des rapports de tests en JSON, HTML, texte et PDF.
"""

import json
import os
from datetime import datetime
from typing import Optional

# Optional PDF support
try:
    from .pdf_reporter import PDFReporter
    HAS_PDF = True
except ImportError:
    HAS_PDF = False


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Rapport QA - {title}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0f1117; color: #e2e8f0; padding: 2rem; }}
  .header {{ background: linear-gradient(135deg, #1a1f2e, #252d3d); border: 1px solid #2d3748; border-radius: 12px; padding: 2rem; margin-bottom: 2rem; }}
  h1 {{ font-size: 1.8rem; color: #7c3aed; margin-bottom: 0.5rem; }}
  .meta {{ color: #94a3b8; font-size: 0.9rem; }}
  .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }}
  .stat {{ background: #1a1f2e; border-radius: 10px; padding: 1.2rem; text-align: center; border: 1px solid #2d3748; }}
  .stat .value {{ font-size: 2rem; font-weight: 700; }}
  .stat .label {{ color: #94a3b8; font-size: 0.85rem; margin-top: 0.3rem; }}
  .pass {{ color: #10b981; }} .fail {{ color: #ef4444; }} .error {{ color: #f59e0b; }} .total {{ color: #7c3aed; }}
  .steps {{ background: #1a1f2e; border-radius: 10px; border: 1px solid #2d3748; overflow: hidden; }}
  .step {{ padding: 1rem 1.5rem; border-bottom: 1px solid #2d3748; display: flex; align-items: center; gap: 1rem; }}
  .step:last-child {{ border-bottom: none; }}
  .step-num {{ background: #252d3d; border-radius: 50%; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center; font-size: 0.85rem; font-weight: 600; flex-shrink: 0; }}
  .step-info {{ flex: 1; }}
  .step-desc {{ font-weight: 500; margin-bottom: 0.2rem; }}
  .step-msg {{ font-size: 0.85rem; color: #94a3b8; }}
  .badge {{ padding: 0.2rem 0.7rem; border-radius: 20px; font-size: 0.75rem; font-weight: 600; flex-shrink: 0; }}
  .badge-pass {{ background: #065f46; color: #10b981; }}
  .badge-fail {{ background: #7f1d1d; color: #ef4444; }}
  .badge-error {{ background: #78350f; color: #f59e0b; }}
  .badge-skip {{ background: #1e3a5f; color: #60a5fa; }}
  .duration {{ color: #64748b; font-size: 0.8rem; }}
  .analysis {{ background: #1a1f2e; border: 1px solid #7c3aed33; border-left: 4px solid #7c3aed; border-radius: 10px; padding: 1.5rem; margin-top: 2rem; }}
  .analysis h3 {{ color: #7c3aed; margin-bottom: 0.8rem; }}
  footer {{ text-align: center; margin-top: 2rem; color: #4a5568; font-size: 0.8rem; }}
</style>
</head>
<body>
<div class="header">
  <h1>🤖 Rapport QA Gemini</h1>
  <div class="meta">
    <strong>{title}</strong> &nbsp;|&nbsp; {timestamp} &nbsp;|&nbsp; {base_url}
  </div>
</div>

<div class="stats">
  <div class="stat"><div class="value total">{total}</div><div class="label">Total étapes</div></div>
  <div class="stat"><div class="value pass">{passed}</div><div class="label">Réussies</div></div>
  <div class="stat"><div class="value fail">{failed}</div><div class="label">Échouées</div></div>
  <div class="stat"><div class="value error">{errors}</div><div class="label">Erreurs</div></div>
</div>

<div class="steps">
{steps_html}
</div>

{analysis_html}

<footer>Généré par QA Gemini Tool &bull; {timestamp}</footer>
</body>
</html>"""


def _step_html(result: dict) -> str:
    status = result.get("status", "SKIP")
    badge_class = {
        "PASS": "badge-pass", "FAIL": "badge-fail",
        "ERROR": "badge-error", "SKIP": "badge-skip"
    }.get(status, "badge-skip")

    icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️", "SKIP": "⏭️"}.get(status, "?")
    http = f" <span style='color:#64748b'>HTTP {result['response_status']}</span>" if result.get("response_status") else ""

    return f"""  <div class="step">
    <div class="step-num">{result.get('step', '?')}</div>
    <div class="step-info">
      <div class="step-desc">{result.get('description', '')}</div>
      <div class="step-msg">{result.get('message', '')}{http}</div>
    </div>
    <span class="badge {badge_class}">{icon} {status}</span>
    <span class="duration">{result.get('duration_ms', 0)}ms</span>
  </div>"""


class Reporter:
    """Génère des rapports de tests dans différents formats."""

    def generate_html(self, test_plan: dict, results: list, 
                      base_url: str, ai_analysis: Optional[str] = None) -> str:
        """Génère un rapport HTML."""
        title = test_plan.get("scenario_title", "Rapport de tests")
        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        errors = sum(1 for r in results if r.get("status") == "ERROR")
        total = len(results)

        steps_html = "\n".join(_step_html(r) for r in results)

        analysis_html = ""
        if ai_analysis:
            analysis_html = f"""<div class="analysis">
  <h3>🧠 Analyse IA</h3>
  <p>{ai_analysis.replace(chr(10), '<br>')}</p>
</div>"""

        return HTML_TEMPLATE.format(
            title=title,
            timestamp=datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            base_url=base_url,
            total=total,
            passed=passed,
            failed=failed,
            errors=errors,
            steps_html=steps_html,
            analysis_html=analysis_html,
        )

    def generate_json(self, test_plan: dict, results: list, 
                      base_url: str, ai_analysis: Optional[str] = None) -> dict:
        """Génère un rapport JSON."""
        passed = sum(1 for r in results if r.get("status") == "PASS")
        return {
            "report": {
                "generated_at": datetime.now().isoformat(),
                "base_url": base_url,
                "scenario": test_plan.get("scenario_title", "Test"),
                "description": test_plan.get("description", ""),
            },
            "summary": {
                "total": len(results),
                "passed": passed,
                "failed": sum(1 for r in results if r.get("status") == "FAIL"),
                "errors": sum(1 for r in results if r.get("status") == "ERROR"),
                "success_rate": f"{(passed / len(results) * 100):.1f}%" if results else "0%",
            },
            "steps": results,
            "ai_analysis": ai_analysis,
        }

    def generate_text(self, test_plan: dict, results: list,
                      base_url: str, ai_analysis: Optional[str] = None) -> str:
        """Génère un rapport texte pour le terminal."""
        lines = []
        title = test_plan.get("scenario_title", "Tests QA")
        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        errors = sum(1 for r in results if r.get("status") == "ERROR")
        total = len(results)
        rate = (passed / total * 100) if total > 0 else 0

        lines.append("=" * 60)
        lines.append(f"  📋 RAPPORT QA — {title}")
        lines.append("=" * 60)
        lines.append(f"  URL : {base_url}")
        lines.append(f"  Date : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        lines.append("")
        lines.append(f"  Total : {total}  |  ✅ {passed}  |  ❌ {failed}  |  ⚠️ {errors}")
        lines.append(f"  Taux de succès : {rate:.0f}%")
        lines.append("")
        lines.append("  DÉTAIL DES ÉTAPES :")
        lines.append("  " + "-" * 56)

        for r in results:
            icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️", "SKIP": "⏭️"}.get(r.get("status"), "?")
            http_info = f" [{r['response_status']}]" if r.get("response_status") else ""
            lines.append(f"  {icon} Étape {r.get('step', '?')}: {r.get('description', '')}")
            lines.append(f"      {r.get('message', '')}{http_info}  ({r.get('duration_ms', 0)}ms)")

        if ai_analysis:
            lines.append("")
            lines.append("  🧠 ANALYSE IA :")
            lines.append("  " + "-" * 56)
            for line in ai_analysis.split("\n"):
                lines.append(f"  {line}")

        lines.append("=" * 60)
        return "\n".join(lines)

    # ── Sécurité ──────────────────────────────────────────────────────────────

    def generate_security_json(self, audit_plan: dict, results: list,
                               base_url: str, score: dict) -> dict:
        """Rapport JSON d'audit de sécurité."""
        vulns = [r for r in results if r.get("status") == "VULN"]
        return {
            "report": {
                "mode": "security",
                "generated_at": datetime.now().isoformat(),
                "base_url": base_url,
                "title": audit_plan.get("audit_title", "Audit de sécurité"),
            },
            "security_score": score,
            "summary": {
                "total_checks": len(results),
                "passed": score.get("passed", 0),
                "vulnerabilities": score.get("vulnerabilities", 0),
                "errors": score.get("errors", 0),
                "grade": score.get("grade", "?"),
                "risk_level": score.get("risk_level", "?"),
            },
            "vulnerabilities": vulns,
            "all_checks": results,
        }

    def generate_security_text(self, audit_plan: dict, results: list,
                               base_url: str, score: dict) -> str:
        """Rapport texte d'audit sécurité pour le terminal."""
        lines = []
        vulns = [r for r in results if r.get("status") == "VULN"]
        grade_colors = {"A": "✅", "B": "🟢", "C": "🟡", "D": "🟠", "F": "🔴"}
        grade = score.get("grade", "?")

        lines.append("=" * 60)
        lines.append(f"  🔍 AUDIT SÉCURITÉ OWASP — {audit_plan.get('audit_title', '')}")
        lines.append("=" * 60)
        lines.append(f"  URL    : {base_url}")
        lines.append(f"  Date   : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        lines.append(f"  Score  : {score.get('score', 0)}/100  Grade {grade_colors.get(grade,'?')} {grade}")
        lines.append(f"  Risque : {score.get('risk_level', '?')}")
        lines.append("")
        lines.append(f"  Checks : {len(results)}  |  ✅ {score.get('passed',0)}  |  ⚠️ {len(vulns)} vulnérabilité(s)")
        lines.append("")

        if vulns:
            lines.append("  ⚠️  VULNÉRABILITÉS DÉTECTÉES :")
            lines.append("  " + "-" * 56)
            for v in vulns:
                sev = v.get("severity", "?")
                sev_icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(sev, "⚪")
                lines.append(f"  {sev_icon} [{sev}] {v.get('name', v.get('description', ''))}")
                lines.append(f"      Endpoint : {v.get('endpoint', '?')}")
                if v.get("vuln_details"):
                    lines.append(f"      Détail   : {v['vuln_details'][:80]}")
                lines.append(f"      Message  : {v.get('message', '')[:80]}")
                lines.append("")
        else:
            lines.append("  ✅ Aucune vulnérabilité détectée.")
            lines.append("")

        lines.append("  DÉTAIL DES CHECKS :")
        lines.append("  " + "-" * 56)
        for r in results:
            icon = {"PASS": "✅", "FAIL": "❌", "VULN": "⚠️", "ERROR": "🔧"}.get(r.get("status"), "?")
            lines.append(f"  {icon} [{r.get('owasp_id','??')}] {r.get('name', r.get('description',''))[:55]}")
            lines.append(f"      {r.get('message','')[:70]}  ({r.get('duration_ms',0)}ms)")

        lines.append("=" * 60)
        return "\n".join(lines)

    # ── Sentinelle ────────────────────────────────────────────────────────────

    def generate_sentinel_json(self, test_plan: dict, results: list,
                               base_url: str, regressions: list,
                               baseline_info: dict, summary: dict) -> dict:
        """Rapport JSON du mode Sentinelle."""
        return {
            "report": {
                "mode": "sentinel",
                "generated_at": datetime.now().isoformat(),
                "base_url": base_url,
                "scenario": test_plan.get("scenario_title", ""),
            },
            "health_status": summary.get("health_status", "UNKNOWN"),
            "baseline": baseline_info,
            "summary": summary,
            "regressions": regressions,
            "steps": results,
        }

    def generate_sentinel_text(self, test_plan: dict, results: list,
                               base_url: str, regressions: list,
                               baseline_info: dict, summary: dict) -> str:
        """Rapport texte du mode Sentinelle pour le terminal."""
        lines = []
        health = summary.get("health_status", "UNKNOWN")
        health_icon = {"HEALTHY": "✅", "DEGRADED": "⚠️", "CRITICAL": "🔴"}.get(health, "?")

        lines.append("=" * 60)
        lines.append(f"  👁  RAPPORT SENTINELLE — {test_plan.get('scenario_title','')}")
        lines.append("=" * 60)
        lines.append(f"  URL    : {base_url}")
        lines.append(f"  Date   : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        lines.append(f"  Santé  : {health_icon} {health}")
        lines.append("")

        if baseline_info and not baseline_info.get("exists"):
            lines.append("  ℹ️  Baseline créée — référence pour les prochains tests.")
            lines.append("")
        elif baseline_info and baseline_info.get("exists"):
            lines.append(f"  📌 Comparaison à la baseline du {baseline_info.get('created_at','?')[:19]}")
            lines.append("")

        lines.append(f"  Étapes : {summary['total_steps']}  ✅ {summary['passed']}  ❌ {summary['failed']}  ⚠️ {summary['errors']}")
        lines.append(f"  Régressions : {summary['regressions_total']}  (🔴 {summary['regressions_critical']} critiques, 🟡 {summary['regressions_warning']} warnings)")
        lines.append("")

        if regressions:
            lines.append("  RÉGRESSIONS DÉTECTÉES :")
            lines.append("  " + "-" * 56)
            sev_icon = {"CRITICAL": "🔴", "WARNING": "🟡", "INFO": "🔵"}
            for reg in regressions:
                sev = reg.get("severity", "?")
                lines.append(f"  {sev_icon.get(sev,'?')} [{sev}] {reg.get('label', reg.get('type',''))}")
                lines.append(f"      Endpoint : {reg.get('endpoint','?')}")
                lines.append(f"      Avant    : {reg.get('baseline','?')}  →  Après : {reg.get('current','?')}")
                lines.append(f"      Détail   : {reg.get('details','')[:70]}")
                lines.append("")
        else:
            lines.append("  ✅ Aucune régression — comportement identique à la baseline.")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)

    # ── Sauvegarde ────────────────────────────────────────────────────────────

    def save_report(self, content, path: str, fmt: str = "html") -> str:
        """Sauvegarde le rapport dans un fichier (html, json, txt)."""
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        if fmt == "json" or isinstance(content, dict):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(content, f, ensure_ascii=False, indent=2)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        return path

    def auto_save(self, mode: str, path: str,
                  test_plan: dict, results: list, base_url: str,
                  **kwargs) -> str:
        """
        Méthode unifiée : détecte le format depuis l'extension et sauvegarde.
        Formats supportés: json, html, txt, pdf
        kwargs accepte : ai_analysis, score, regressions, baseline_info, summary, audit_plan, fixes
        """
        fmt = "pdf" if path.endswith(".pdf") else "json" if path.endswith(".json") else "txt" if path.endswith(".txt") else "html"

        if fmt == "pdf":
            # PDF output
            if not HAS_PDF:
                raise ImportError(
                    "Module 'reportlab' manquant pour générer des PDFs.\n"
                    "Installez-le avec : pip install reportlab"
                )
            
            reporter = PDFReporter()
            
            if mode == "standard":
                content = reporter.generate_standard_pdf(
                    base_url, test_plan, results,
                    ai_analysis=kwargs.get("ai_analysis", "")
                )
            elif mode == "security":
                audit_plan = kwargs.get("audit_plan", test_plan)
                score = kwargs.get("score", {})
                fixes = kwargs.get("fixes", None)
                content = reporter.generate_security_pdf(
                    base_url, audit_plan, results, score, fixes
                )
            elif mode == "sentinel":
                content = reporter.generate_sentinel_pdf(
                    base_url, test_plan, results,
                    kwargs.get("regressions", []),
                    kwargs.get("summary", {})
                )
            else:
                content = reporter.generate_standard_pdf(base_url, test_plan, results)
            
            # Save binary PDF
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as f:
                f.write(content)
            return path

        # Standard text/json/html processing
        if mode == "standard":
            if fmt == "json":
                content = self.generate_json(test_plan, results, base_url, kwargs.get("ai_analysis"))
            elif fmt == "txt":
                content = self.generate_text(test_plan, results, base_url, kwargs.get("ai_analysis"))
            else:
                content = self.generate_html(test_plan, results, base_url, kwargs.get("ai_analysis"))

        elif mode == "security":
            audit_plan = kwargs.get("audit_plan", test_plan)
            score = kwargs.get("score", {})
            if fmt == "json":
                content = self.generate_security_json(audit_plan, results, base_url, score)
            else:
                content = self.generate_security_text(audit_plan, results, base_url, score)

        elif mode == "sentinel":
            if fmt == "json":
                content = self.generate_sentinel_json(
                    test_plan, results, base_url,
                    kwargs.get("regressions", []),
                    kwargs.get("baseline_info", {}),
                    kwargs.get("summary", {}),
                )
            else:
                content = self.generate_sentinel_text(
                    test_plan, results, base_url,
                    kwargs.get("regressions", []),
                    kwargs.get("baseline_info", {}),
                    kwargs.get("summary", {}),
                )
        else:
            content = self.generate_json(test_plan, results, base_url)

        return self.save_report(content, path, fmt=fmt)