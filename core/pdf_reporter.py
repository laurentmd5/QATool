"""
core/pdf_reporter.py
Générateur de rapports PDF — Utilise reportlab pour des rapports professionnels.
Support: Audit Sécurité, Tests Standards, Sentinelle.
"""

import os
from datetime import datetime
from typing import Optional, List, Dict
from io import BytesIO


class PDFReporter:
    """Génère des rapports PDF professionnels avec reportlab."""

    def __init__(self):
        self._check_reportlab()
        self.page_width = 210  # mm (A4)
        self.page_height = 297  # mm (A4)
        self.margin = 10  # mm
        self.content_width = self.page_width - 2 * self.margin

    def _check_reportlab(self):
        """Vérifie que reportlab est installé."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm
        except ImportError:
            raise ImportError(
                "Module 'reportlab' manquant pour générer des PDFs.\n"
                "Installez-le avec : pip install reportlab"
            )

    def generate_security_pdf(self, base_url: str, audit_plan: dict, 
                             results: list, score: dict, fixes: list = None) -> bytes:
        """
        Génère un rapport PDF d'audit de sécurité professionnel.
        
        Args:
            base_url: URL auditée
            audit_plan: Plan d'audit généré
            results: Résultats des checks
            score: Score d'audit {score, grade, risk_level, vulnerabilities, passed, errors}
            fixes: (Optionnel) Liste des corrections générées
            
        Returns:
            bytes: PDF généré
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas

        buffer = BytesIO()
        
        # Document setup
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=10*mm,
            leftMargin=10*mm,
            topMargin=15*mm,
            bottomMargin=15*mm
        )

        # Styles
        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#c0392b'),
            spaceAfter=6,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=6,
            fontName='Helvetica-Bold',
            borderColor=colors.HexColor('#bdc3c7'),
            borderWidth=1,
            borderPadding=5
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=4
        )

        # ─── Page 1: Couverture et résumé ───────────────────────────────────

        story.append(Paragraph("🔍 AUDIT DE SÉCURITÉ OWASP", title_style))
        story.append(Spacer(1, 5*mm))

        # Score visuel
        grade = score.get("grade", "?")
        grade_color = {
            "A": colors.HexColor('#27ae60'),
            "B": colors.HexColor('#2ecc71'),
            "C": colors.HexColor('#f39c12'),
            "D": colors.HexColor('#e67e22'),
            "F": colors.HexColor('#c0392b')
        }.get(grade, colors.grey)
        
        score_text = f"<b>Score:</b> {score.get('score', 0)}/100  |  <b>Grade:</b> <font color='{grade_color.hexval() if hasattr(grade_color, 'hexval') else grade_color}'>{grade}</font>  |  <b>Risque:</b> {score.get('risk_level', '?')}"
        story.append(Paragraph(score_text, normal_style))
        story.append(Spacer(1, 3*mm))

        # Informations
        info_text = f"""
        <b>URL auditée:</b> {base_url}<br/>
        <b>Date du rapport:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}<br/>
        <b>Framework:</b> {audit_plan.get('owasp_checks', [{}])[0].get('category', 'OWASP Top 10')}
        """
        story.append(Paragraph(info_text, normal_style))
        story.append(Spacer(1, 5*mm))

        # Résumé stats
        vulns = [r for r in results if r.get("status") == "VULN"]
        critical = [v for v in vulns if v.get("severity") == "CRITICAL"]
        high = [v for v in vulns if v.get("severity") == "HIGH"]
        medium = [v for v in vulns if v.get("severity") == "MEDIUM"]

        summary_table_data = [
            ["Métrique", "Valeur"],
            ["Total checks", str(len(results))],
            ["✅ Passés", str(score.get("passed", 0))],
            ["⚠️ Vulnérabilités", str(len(vulns))],
            ["🔴 CRITICAL", str(len(critical))],
            ["🟠 HIGH", str(len(high))],
            ["🟡 MEDIUM", str(len(medium))],
        ]

        summary_table = Table(summary_table_data, colWidths=[80*mm, 40*mm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 5*mm))

        # ─── Page 2+: Vulnérabilités détaillées ────────────────────────────

        if vulns:
            story.append(PageBreak())
            story.append(Paragraph("Vulnérabilités détectées", heading_style))
            story.append(Spacer(1, 3*mm))

            for vuln in vulns[:50]:  # Limiter à 50 pour ne pas surcharger le PDF
                sev = vuln.get("severity", "?")
                sev_icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(sev, "⚪")
                
                vuln_title = f"{sev_icon} [{sev}] {vuln.get('name', vuln.get('description', ''))}"
                story.append(Paragraph(vuln_title, styles['Heading3']))
                
                vuln_detail = f"""
                <b>Endpoint:</b> <font face="Courier">{vuln.get('endpoint', '?')}</font><br/>
                <b>OWASP ID:</b> {vuln.get('owasp_id', '?')}<br/>
                <b>Message:</b> {vuln.get('message', '')}<br/>
                <b>Détails:</b> {vuln.get('vuln_details', '')[:150]}
                """
                story.append(Paragraph(vuln_detail, normal_style))
                story.append(Spacer(1, 3*mm))

        # ─── Page 3+: Recommendations (Fixes) ───────────────────────────────

        if fixes:
            story.append(PageBreak())
            story.append(Paragraph("Recommendations et corrections", heading_style))
            story.append(Spacer(1, 3*mm))

            quick_wins = [f for f in fixes if f.get("severity") in ("CRITICAL", "HIGH")][:10]
            
            for fix in quick_wins:
                fix_title = f"[{fix.get('severity')}] {fix.get('vulnerability_type', '?')}"
                story.append(Paragraph(fix_title, styles['Heading3']))
                
                fix_detail = f"""
                <b>Endpoint:</b> <font face="Courier">{fix.get('endpoint', '?')}</font><br/>
                <b>Cause:</b> {fix.get('root_cause', '')}<br/>
                <b>Explication:</b> {fix.get('explanation', '')[:150]}<br/>
                <b>Test:</b> {fix.get('test_case', '')[:100]}
                """
                story.append(Paragraph(fix_detail, normal_style))
                
                # Code snippet (simplifié)
                if fix.get("fixed_code"):
                    code_snippet = f"""<b>Code corrigé:</b><br/><font face="Courier" size="8">{fix['fixed_code'][:300]}...</font>"""
                    story.append(Paragraph(code_snippet, styles['Normal']))
                
                story.append(Spacer(1, 4*mm))

        # ─── Page finale: Conclusion ──────────────────────────────────────

        story.append(PageBreak())
        story.append(Paragraph("Conclusion et recommandations", heading_style))
        story.append(Spacer(1, 3*mm))

        conclusion = f"""
        <b>Résumé:</b> Cet audit a identifié {len(vulns)} vulnérabilité(s) sur {len(results)} check(s) OWASP.<br/><br/>
        
        <b>Prochaines étapes:</b><br/>
        1. Traiter en urgence les {len(critical)} vulnérabilité(s) CRITICAL<br/>
        2. Planifier la remediation des {len(high)} vulnérabilité(s) HIGH<br/>
        3. Implémenter les corrections suggérées<br/>
        4. Relancer un audit dans 7 jours<br/><br/>
        
        <b>Références:</b><br/>
        • OWASP Top 10 2021: https://owasp.org/Top10/<br/>
        • OWASP Testing Guide: https://owasp.org/www-project-web-security-testing-guide/<br/>
        """
        story.append(Paragraph(conclusion, normal_style))

        # Build PDF
        doc.build(story)
        return buffer.getvalue()

    def generate_standard_pdf(self, base_url: str, test_plan: dict,
                             results: list, ai_analysis: str = "") -> bytes:
        """
        Génère un rapport PDF pour les tests standards.
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=10*mm,
            leftMargin=10*mm,
            topMargin=15*mm,
            bottomMargin=15*mm
        )

        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#3498db'),
            spaceAfter=6,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=6,
            fontName='Helvetica-Bold'
        )

        # Couverture
        story.append(Paragraph("📋 RAPPORT DE TESTS QA", title_style))
        story.append(Spacer(1, 5*mm))

        title = test_plan.get("scenario_title", "Tests QA")
        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        total = len(results)

        info_text = f"""
        <b>Scénario:</b> {title}<br/>
        <b>URL:</b> {base_url}<br/>
        <b>Date:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}<br/>
        <b>Taux de succès:</b> {(passed/total*100):.0f}% ({passed}/{total})
        """
        story.append(Paragraph(info_text, styles['Normal']))
        story.append(Spacer(1, 5*mm))

        # Résumé
        summary_data = [
            ["Métrique", "Valeur"],
            ["Total étapes", str(total)],
            ["✅ Passées", str(passed)],
            ["❌ Échouées", str(failed)],
            ["⚠️ Erreurs", str(sum(1 for r in results if r.get("status") == "ERROR"))],
        ]

        summary_table = Table(summary_data, colWidths=[80*mm, 40*mm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1'))
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 5*mm))

        # Détail des étapes
        story.append(PageBreak())
        story.append(Paragraph("Détail des étapes", heading_style))
        story.append(Spacer(1, 3*mm))

        for result in results[:100]:  # Limiter à 100
            status = result.get("status", "?")
            status_icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⚠️"}.get(status, "?")
            
            step_text = f"""
            <b>{status_icon} Étape {result.get('step', '?')}:</b> {result.get('description', '')}<br/>
            {result.get('message', '')}<br/>
            <i>Durée: {result.get('duration_ms', 0)}ms</i>
            """
            story.append(Paragraph(step_text, styles['Normal']))
            story.append(Spacer(1, 2*mm))

        # Analyse IA si disponible
        if ai_analysis:
            story.append(PageBreak())
            story.append(Paragraph("Analyse IA", heading_style))
            story.append(Spacer(1, 3*mm))
            story.append(Paragraph(ai_analysis.replace("\n", "<br/>"), styles['Normal']))

        doc.build(story)
        return buffer.getvalue()

    def generate_sentinel_pdf(self, base_url: str, test_plan: dict,
                             results: list, regressions: list, 
                             summary: dict) -> bytes:
        """
        Génère un rapport PDF pour le mode Sentinelle.
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=10*mm,
            leftMargin=10*mm,
            topMargin=15*mm,
            bottomMargin=15*mm
        )

        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#9b59b6'),
            spaceAfter=6,
            fontName='Helvetica-Bold'
        )

        # Couverture
        story.append(Paragraph("👁 RAPPORT SENTINELLE", title_style))
        story.append(Spacer(1, 5*mm))

        health = summary.get("health_status", "UNKNOWN")
        health_icon = {"HEALTHY": "✅", "DEGRADED": "⚠️", "CRITICAL": "🔴"}.get(health, "?")

        info_text = f"""
        <b>Scénario:</b> {test_plan.get('scenario_title', '')}<br/>
        <b>URL:</b> {base_url}<br/>
        <b>Date:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}<br/>
        <b>Santé:</b> {health_icon} {health}
        """
        story.append(Paragraph(info_text, styles['Normal']))
        story.append(Spacer(1, 5*mm))

        # Résumé
        summary_data = [
            ["Métrique", "Valeur"],
            ["Total étapes", str(summary.get("total_steps", 0))],
            ["✅ Passées", str(summary.get("passed", 0))],
            ["❌ Échouées", str(summary.get("failed", 0))],
            ["Régressions", str(summary.get("regressions_total", 0))],
            ["🔴 CRITICAL", str(summary.get("regressions_critical", 0))],
            ["🟡 WARNING", str(summary.get("regressions_warning", 0))],
        ]

        summary_table = Table(summary_data, colWidths=[80*mm, 40*mm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9b59b6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1'))
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 5*mm))

        # Régressions
        if regressions:
            story.append(PageBreak())
            story.append(Paragraph("Régressions détectées", styles['Heading2']))
            story.append(Spacer(1, 3*mm))

            for reg in regressions[:50]:
                sev = reg.get("severity", "?")
                sev_icon = {"CRITICAL": "🔴", "WARNING": "🟡", "INFO": "ℹ️"}.get(sev, "?")
                
                reg_text = f"""
                <b>{sev_icon} [{sev}] {reg.get('label', reg.get('type', ''))}</b><br/>
                Endpoint: {reg.get('endpoint', '?')}<br/>
                Avant: {reg.get('baseline', '?')} → Après: {reg.get('current', '?')}<br/>
                {reg.get('details', '')}
                """
                story.append(Paragraph(reg_text, styles['Normal']))
                story.append(Spacer(1, 3*mm))

        doc.build(story)
        return buffer.getvalue()
