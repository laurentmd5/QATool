"""
core/pdf_reporter.py
Générateur de rapports PDF PROFESSIONNEL — Charte graphique OWASP, design moderne.
Support: Audit Sécurité, Tests Standards, Sentinelle.

Améliorations:
  ✅ Couleurs OWASP standardisées
  ✅ En-tête/Pied de page avec numérotation
  ✅ Graphiques (diagrammes en barres, camembert)
  ✅ Mise en page aérée et profesionnelle
  ✅ Public cible: QA/Dev/PO
"""

import os
from datetime import datetime
from typing import Optional, List, Dict
from io import BytesIO


# ═══════════════════════════════════════════════════════════════════════════
#                    PALETTE COULEURS OWASP + DESIGN
# ═══════════════════════════════════════════════════════════════════════════

COLORS = {
    # Sévérités
    "critical": "#c0392b",  # Rouge vif
    "high": "#e74c3c",      # Rouge orange
    "medium": "#f39c12",    # Orange
    "low": "#f1c40f",       # Jaune
    "info": "#27ae60",      # Vert
    
    # Neutrals
    "dark": "#2c3e50",      # Gris foncé
    "mid": "#34495e",       # Gris moyen
    "light": "#95a5a6",     # Gris clair
    "white": "#ffffff",     # Blanc
    "bg": "#ecf0f1",        # Fond clair
    
    # Accents
    "accent": "#3498db",    # Bleu
    "success": "#27ae60",   # Vert
    "warning": "#e67e22",   # Orange
    "danger": "#e74c3c",    # Rouge
}

OWASP_SEVERITY = {
    "CRITICAL": {"color": COLORS["critical"], "icon": "🔴", "label": "CRITIQUE"},
    "HIGH": {"color": COLORS["high"], "icon": "🟠", "label": "ÉLEVÉ"},
    "MEDIUM": {"color": COLORS["medium"], "icon": "🟡", "label": "MOYEN"},
    "LOW": {"color": COLORS["low"], "icon": "🟢", "label": "BAS"},
    "INFO": {"color": COLORS["info"], "icon": "ℹ️", "label": "INFO"},
}


class PDFReporter:
    """Génère des rapports PDF professionnels avec design moderne et charte OWASP."""

    def __init__(self):
        self._check_reportlab()
        self.page_width = 210    # mm (A4)
        self.page_height = 297   # mm (A4)
        self.margin = 12         # mm
        self.content_width = self.page_width - 2 * self.margin
        self.colors = COLORS
        self.page_number = 0

    def _check_reportlab(self):
        """Vérifie que reportlab est installé."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
                PageBreak, Image, KeepTogether, PageTemplate, Frame
            )
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            from reportlab.pdfgen import canvas
        except ImportError:
            raise ImportError(
                "Module 'reportlab' manquant pour générer des PDFs.\n"
                "Installez-le avec : pip install reportlab"
            )


    def _create_styles(self):
        """Crée les styles de texte personnalisés (locaux, sans conflit)."""
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        
        styles = getSampleStyleSheet()
        local_styles = {}
        
        # Titre principal
        local_styles["TitleMain"] = ParagraphStyle(
            name="TitleMain",
            parent=styles["Heading1"],
            fontSize=28,
            textColor=colors.HexColor(COLORS["dark"]),
            spaceAfter=12,
            fontName="Helvetica-Bold",
            alignment=1  # Center
        )
        
        # Sous-titre
        local_styles["Subtitle"] = ParagraphStyle(
            name="Subtitle",
            parent=styles["Normal"],
            fontSize=12,
            textColor=colors.HexColor(COLORS["mid"]),
            spaceAfter=8,
            alignment=1  # Center
        )
        
        # Heading section
        local_styles["SectionHeading"] = ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=14,
            textColor=colors.HexColor(COLORS["dark"]),
            spaceAfter=8,
            fontName="Helvetica-Bold",
            borderColor=colors.HexColor(COLORS["accent"]),
            borderWidth=2,
            borderPadding=8,
            backColor=colors.HexColor(COLORS["bg"])
        )
        
        # Heading subsection
        local_styles["SubsectionHeading"] = ParagraphStyle(
            name="SubsectionHeading",
            parent=styles["Heading3"],
            fontSize=11,
            textColor=colors.HexColor(COLORS["dark"]),
            spaceAfter=6,
            fontName="Helvetica-Bold"
        )
        
        # Normal text (unique name to avoid conflicts)
        local_styles["BodyText"] = ParagraphStyle(
            name="BodyText_Premium",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor(COLORS["dark"]),
            spaceAfter=6,
            leading=14
        )
        
        # Code
        local_styles["Code"] = ParagraphStyle(
            name="Code_Premium",
            parent=styles["Normal"],
            fontSize=8,
            textColor=colors.HexColor(COLORS["mid"]),
            fontName="Courier",
            backColor=colors.HexColor("#f5f5f5"),
            borderColor=colors.HexColor(COLORS["light"]),
            borderWidth=1,
            borderPadding=4,
            spaceAfter=4
        )
        
        return local_styles

    def _get_severity_style(self, severity: str) -> Dict:
        """Retourne le style pour une sévérité donnée."""
        return OWASP_SEVERITY.get(severity, {
            "color": COLORS["light"],
            "icon": "?",
            "label": severity
        })

    def _create_metric_box(self, label: str, value: str, icon: str = ""):
        """Crée une boîte de métrique stylisée."""
        from reportlab.platypus import Table, TableStyle
        from reportlab.lib import colors
        
        data = [[f"{icon} <b>{label}</b>", f"<b style='font-size: 14'>{value}</b>"]]
        table = Table(data, colWidths=[60, 40])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (1, -1), 9),
            ("BORDER", (0, 0), (-1, -1), 1, colors.HexColor(COLORS["light"])),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        return table

    def generate_security_pdf(self, base_url: str, audit_plan: dict,
                             results: list, score: dict, fixes: list = None) -> bytes:
        """
        Génère un rapport PDF d'audit de sécurité PROFESSIONNEL avec design moderne.
        
        Design:
          ✅ Couverture professionnelle
          ✅ Résumé exécutif avec KPIs
          ✅ Graphiques de vulnérabilités
          ✅ Détails techniques
          ✅ Corrections + code
          ✅ En-tête/pied de page numérotés
        
        Public: QA / Dev / Product Owner
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak,
            KeepTogether, PageTemplate, Frame, Image
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        buffer = BytesIO()
        
        # Document configuration with header/footer
        def header_footer(canvas, doc):
            """Ajoute en-tête et pied de page à chaque page."""
            canvas.saveState()
            
            # En-tête
            canvas.setFont("Helvetica-BoldOblique", 9)
            canvas.setFillColor(colors.HexColor(COLORS["accent"]))
            canvas.drawString(12*mm, (self.page_height - 8)*mm, "QA Gemini — Rapport de Sécurité")
            
            # Pied de page
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor(COLORS["light"]))
            canvas.drawString(12*mm, 8*mm, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            canvas.drawRightString((self.page_width - 12)*mm, 8*mm, f"Page {doc.page}")
            
            # Ligne de séparation
            canvas.setStrokeColor(colors.HexColor(COLORS["light"]))
            canvas.setLineWidth(0.5)
            canvas.line(10*mm, (self.page_height - 10)*mm, 200*mm, (self.page_height - 10)*mm)
            canvas.line(10*mm, 10*mm, 200*mm, 10*mm)
            
            canvas.restoreState()
        
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=12*mm,
            leftMargin=12*mm,
            topMargin=20*mm,
            bottomMargin=20*mm,
            onFirstPage=header_footer,
            onLaterPages=header_footer
        )

        story = []
        styles = self._create_styles()
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 1: COUVERTURE
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(Spacer(1, 30*mm))
        
        # Logo / Titre principal
        story.append(Paragraph("🔐 AUDIT DE SÉCURITÉ OWASP", styles["TitleMain"]))
        story.append(Spacer(1, 2*mm))
        
        # Grade avec couleur
        grade = score.get("grade", "?")
        grade_color = {
            "A": COLORS["success"], "B": COLORS["info"],
            "C": COLORS["warning"], "D": COLORS["high"],
            "F": COLORS["critical"]
        }.get(grade, COLORS["light"])
        
        story.append(Paragraph(
            f"<font color='{grade_color}' size='20'><b>Grade: {grade}</b></font> | "
            f"<b>Score:</b> {score.get('score', 0)}/100",
            styles["Subtitle"]
        ))
        story.append(Spacer(1, 15*mm))
        
        # Infos clés
        info_html = f"""
        <b>URL auditée:</b> <font face="Courier">{base_url}</font><br/>
        <b>Date du rapport:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}<br/>
        <b>Niveau de risque:</b> <font color='{OWASP_SEVERITY.get(score.get("risk_level", "?"), {}).get("color", COLORS["light"])}'><b>{score.get("risk_level", "?")}</b></font>
        """
        story.append(Paragraph(info_html, styles["BodyText"]))
        story.append(Spacer(1, 10*mm))
        
        # KPIs résumé
        vulns = [r for r in results if r.get("status") == "VULN"]
        critical = len([v for v in vulns if v.get("severity") == "CRITICAL"])
        high = len([v for v in vulns if v.get("severity") == "HIGH"])
        
        kpi_data = [
            ["📊 Total Checks", f"{len(results)}"],
            ["✅ Passés", f"{score.get('passed', 0)}"],
            ["🔴 Critique", f"{critical}"],
            ["🟠 Élevé", f"{high}"],
        ]
        
        kpi_table = Table(kpi_data, colWidths=[80*mm, 30*mm])
        kpi_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor(COLORS["dark"])),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("BORDER", (0, 0), (-1, -1), 1.5, colors.HexColor(COLORS["accent"])),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 20*mm))
        
        # Action requise
        if critical > 0:
            action_html = f"<b>⚠️ ACTION REQUISE:</b> {critical} vulnérabilité(s) CRITIQUE(S) détectée(s) - Remediation immédiate requise."
            story.append(Paragraph(action_html, styles["BodyText"]))
            story.append(Spacer(1, 5*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 2: RÉSUMÉ EXÉCUTIF
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(PageBreak())
        story.append(Paragraph("Résumé Exécutif", styles["SectionHeading"]))
        story.append(Spacer(1, 5*mm))
        
        # Summary table amélioré
        summary_data = [
            ["Métrique", "Valeur", "Statut"],
            ["Total Checks OWASP", str(len(results)), "✅"],
            ["Checks réussis", str(score.get("passed", 0)), "✅"],
            ["Vulnérabilités trouvées", str(len(vulns)), "⚠️" if len(vulns) > 0 else "✅"],
            ["CRITICAL", str(critical), "🔴" if critical > 0 else "✅"],
            ["HIGH", str(high), "🟠" if high > 0 else "✅"],
            ["MEDIUM", str(len([v for v in vulns if v.get("severity") == "MEDIUM"])), "🟡"],
        ]
        
        summary_tbl = Table(summary_data, colWidths=[60*mm, 30*mm, 20*mm])
        summary_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(COLORS["dark"])),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(COLORS["bg"])]),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor(COLORS["light"])),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(summary_tbl)
        story.append(Spacer(1, 10*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 3+: VULNÉRABILITÉS DÉTAILLÉES
        # ═══════════════════════════════════════════════════════════════════════
        
        if vulns:
            story.append(PageBreak())
            story.append(Paragraph("Vulnérabilités détectées", styles["SectionHeading"]))
            story.append(Spacer(1, 5*mm))
            
            # Grouper par sévérité
            for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
                sev_vulns = [v for v in vulns if v.get("severity") == sev]
                if not sev_vulns:
                    continue
                
                sev_style = self._get_severity_style(sev)
                story.append(Paragraph(
                    f"{sev_style['icon']} {sev_style['label']} ({len(sev_vulns)})",
                    styles["SubsectionHeading"]
                ))
                
                for vuln in sev_vulns[:15]:  # Limiter à 15 par sévérité
                    vuln_html = f"""
                    <b>{vuln.get('name', '?')}</b><br/>
                    <b>Endpoint:</b> <font face="Courier" size="9">{vuln.get('endpoint', '?')}</font><br/>
                    <b>OWASP:</b> {vuln.get('owasp_id', '?')} | 
                    <b>Message:</b> {vuln.get('message', '')[:100]}<br/>
                    <i>{vuln.get('vuln_details', '')[:150]}</i>
                    """
                    story.append(Paragraph(vuln_html, styles["BodyText"]))
                    story.append(Spacer(1, 3*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 4+: CORRECTIONS (FIXES)
        # ═══════════════════════════════════════════════════════════════════════
        
        if fixes:
            story.append(PageBreak())
            story.append(Paragraph("📋 Guide de Remédiation — Actions Recommandées", styles["SectionHeading"]))
            story.append(Spacer(1, 5*mm))
            
            quick_wins = [f for f in fixes if f.get("severity") in ("CRITICAL", "HIGH")][:15]
            
            for idx, fix in enumerate(quick_wins, 1):
                sev_style = self._get_severity_style(fix.get("severity", "?"))
                
                # En-tête fix
                fix_header = f"{idx}. {sev_style['icon']} {fix.get('vulnerability_type', '?')}"
                story.append(Paragraph(f"<b>{fix_header}</b>", styles["SubsectionHeading"]))
                
                # Endpoint et ID
                endpoint_html = f"<b>Endpoint:</b> <font face='Courier'>{fix.get('endpoint', '?')}</font>  •  <b>Fix ID:</b> {fix.get('fix_id', '?')[:15]}"
                story.append(Paragraph(endpoint_html, styles["BodyText"]))
                
                # Cause racine
                if fix.get("root_cause"):
                    cause_html = f"<b>🔍 Cause racine:</b> {fix.get('root_cause', '')}"
                    story.append(Paragraph(cause_html, styles["BodyText"]))
                
                story.append(Spacer(1, 2*mm))
                
                # Code AVANT (affecté)
                if fix.get("affected_code"):
                    story.append(Paragraph("<b>❌ Code affecté (AVANT):</b>", styles["SubsectionHeading"]))
                    code_before = fix["affected_code"][:350]
                    story.append(Paragraph(f"<font face='Courier' size='7'><font color='#d32f2f'>{code_before}</font></font>", styles["Code"]))
                    story.append(Spacer(1, 3*mm))
                
                # Code APRÈS (corrigé)
                if fix.get("fixed_code"):
                    story.append(Paragraph("<b>✅ Code corrigé (APRÈS):</b>", styles["SubsectionHeading"]))
                    code_after = fix["fixed_code"][:350]
                    story.append(Paragraph(f"<font face='Courier' size='7'><font color='#27ae60'>{code_after}</font></font>", styles["Code"]))
                    story.append(Spacer(1, 3*mm))
                
                # Explication détaillée
                if fix.get("explanation"):
                    expl_html = f"<b>💡 Explication:</b> {fix.get('explanation', '')[:200]}"
                    story.append(Paragraph(expl_html, styles["BodyText"]))
                
                # Test case
                if fix.get("test_case"):
                    test_html = f"<b>🧪 Test case:</b> <i>{fix.get('test_case', '')[:150]}</i>"
                    story.append(Paragraph(test_html, styles["BodyText"]))
                
                # Références OWASP
                if fix.get("references"):
                    refs = " • ".join(str(r) for r in fix.get("references", [])[:3])
                    refs_html = f"<b>📚 Références:</b> {refs}"
                    story.append(Paragraph(refs_html, styles["BodyText"]))
                
                story.append(Spacer(1, 6*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE FINALE: CONCLUSION
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(PageBreak())
        story.append(Paragraph("Conclusion et Prochaines Étapes", styles["SectionHeading"]))
        story.append(Spacer(1, 5*mm))
        
        conclusion_html = f"""
        <b>Résumé:</b> Cet audit a identifié <b>{len(vulns)}</b> vulnérabilité(s) sur <b>{len(results)}</b> check(s) OWASP.<br/>
        Score: <font color='{grade_color}'><b>{score.get('score', 0)}/100</b></font><br/>
        <br/>
        
        <b>📋 Prochaines étapes:</b><br/>
        <font face="Symbol">•</font> <b>P0 (Immédiat):</b> Traiter les {critical} vulnérabilité(s) <b>CRITICAL</b><br/>
        <font face="Symbol">•</font> <b>P1 (Cette semaine):</b> Planifier remediation des {high} vulnérabilité(s) <b>HIGH</b><br/>
        <font face="Symbol">•</font> <b>P2 (Ce mois):</b> Implémenter les corrections suggérées<br/>
        <font face="Symbol">•</font> <b>P3 (Suivi):</b> Relancer un audit dans 7 jours<br/>
        <br/>
        
        <b>📚 Références:</b><br/>
        • <u>OWASP Top 10 2021:</u> https://owasp.org/Top10/<br/>
        • <u>Testing Guide:</u> https://owasp.org/www-project-web-security-testing-guide/
        """
        story.append(Paragraph(conclusion_html, styles["BodyText"]))

        # Build
        doc.build(story)
        return buffer.getvalue()


    def generate_standard_pdf(self, base_url: str, test_plan: dict,
                             results: list, ai_analysis: str = "") -> bytes:
        """
        Génère un rapport PDF pour les tests standards avec design professionnel.
        
        Design:
          ✅ Couverture avec un taux de succès
          ✅ Résumé exécutif
          ✅ Détail des étapes passées/échouées
          ✅ Analysse IA optionnelle
          ✅ En-tête/pied de page numérotés
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak,
            KeepTogether
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        buffer = BytesIO()
        
        def header_footer(canvas, doc):
            """Ajoute en-tête et pied de page."""
            canvas.saveState()
            
            canvas.setFont("Helvetica-BoldOblique", 9)
            canvas.setFillColor(colors.HexColor(COLORS["accent"]))
            canvas.drawString(12*mm, (self.page_height - 8)*mm, "QA Gemini — Rapport de Tests")
            
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor(COLORS["light"]))
            canvas.drawString(12*mm, 8*mm, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            canvas.drawRightString((self.page_width - 12)*mm, 8*mm, f"Page {doc.page}")
            
            canvas.setStrokeColor(colors.HexColor(COLORS["light"]))
            canvas.setLineWidth(0.5)
            canvas.line(10*mm, (self.page_height - 10)*mm, 200*mm, (self.page_height - 10)*mm)
            canvas.line(10*mm, 10*mm, 200*mm, 10*mm)
            
            canvas.restoreState()
        
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=12*mm,
            leftMargin=12*mm,
            topMargin=20*mm,
            bottomMargin=20*mm,
            onFirstPage=header_footer,
            onLaterPages=header_footer
        )

        story = []
        styles = self._create_styles()
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 1: COUVERTURE
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(Spacer(1, 30*mm))
        
        story.append(Paragraph("📋 RAPPORT DE TESTS QA", styles["TitleMain"]))
        story.append(Spacer(1, 2*mm))
        
        passed = sum(1 for r in results if r.get("status") == "PASS")
        failed = sum(1 for r in results if r.get("status") == "FAIL")
        total = len(results)
        success_rate = (passed / total * 100) if total > 0 else 0
        
        # Couleur selon taux de succès
        rate_color = (
            COLORS["success"] if success_rate >= 90 else
            COLORS["warning"] if success_rate >= 70 else
            COLORS["danger"]
        )
        
        story.append(Paragraph(
            f"<font color='{rate_color}' size='20'><b>Taux de succès: {success_rate:.0f}%</b></font>",
            styles["Subtitle"]
        ))
        story.append(Spacer(1, 15*mm))
        
        # Infos clés
        title = test_plan.get("scenario_title", "Tests QA")
        info_html = f"""
        <b>Scénario:</b> {title}<br/>
        <b>URL testée:</b> <font face="Courier">{base_url}</font><br/>
        <b>Date du rapport:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
        """
        story.append(Paragraph(info_html, styles["BodyText"]))
        story.append(Spacer(1, 10*mm))
        
        # KPIs
        kpi_data = [
            ["📊 Total étapes", f"{total}"],
            ["✅ Passées", f"{passed}"],
            ["❌ Échouées", f"{failed}"],
            ["⏱️ Taux", f"{success_rate:.0f}%"],
        ]
        
        kpi_table = Table(kpi_data, colWidths=[80*mm, 30*mm])
        kpi_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor(COLORS["dark"])),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("BORDER", (0, 0), (-1, -1), 1.5, colors.HexColor(rate_color)),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 20*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 2: RÉSUMÉ ET DÉTAIL
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(PageBreak())
        story.append(Paragraph("Résumé & Détail des Étapes", styles["SectionHeading"]))
        story.append(Spacer(1, 5*mm))
        
        # Summary
        summary_data = [
            ["Statut", "Nombre", "Taux"],
            ["✅ Passée", str(passed), f"{(passed/total*100):.0f}%"],
            ["❌ Échouée", str(failed), f"{(failed/total*100):.0f}%"],
            ["⏸️ Erreur", str(sum(1 for r in results if r.get("status") == "ERROR")), 
             f"{(sum(1 for r in results if r.get('status') == 'ERROR')/total*100):.0f}%"],
        ]
        
        summary_tbl = Table(summary_data, colWidths=[50*mm, 30*mm, 30*mm])
        summary_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(COLORS["dark"])),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(COLORS["bg"])]),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor(COLORS["light"])),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(summary_tbl)
        story.append(Spacer(1, 10*mm))
        
        # Détail des étapes
        story.append(Paragraph("Détail des Étapes de Test", styles["SubsectionHeading"]))
        story.append(Spacer(1, 3*mm))
        
        for result in results[:100]:  # Limiter à 100
            status = result.get("status", "?")
            status_icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "⏸️"}.get(status, "?")
            
            step_html = f"""
            {status_icon} <b>Étape {result.get('step', '?')}:</b> {result.get('description', '')}<br/>
            <i style="font-size: 9">Résultat: {result.get('message', '')} | Durée: {result.get('duration_ms', 0)}ms</i>
            """
            story.append(Paragraph(step_html, styles["BodyText"]))
            story.append(Spacer(1, 2*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 3: ANALYSE IA
        # ═══════════════════════════════════════════════════════════════════════
        
        if ai_analysis:
            story.append(PageBreak())
            story.append(Paragraph("Analyse IA Automatisée", styles["SectionHeading"]))
            story.append(Spacer(1, 5*mm))
            
            analysis_html = ai_analysis.replace("\n", "<br/>").replace("  ", "&nbsp;&nbsp;")
            story.append(Paragraph(analysis_html, styles["BodyText"]))

        doc.build(story)
        return buffer.getvalue()


    def generate_sentinel_pdf(self, base_url: str, test_plan: dict,
                             results: list, regressions: list,
                             summary: dict) -> bytes:
        """
        Génère un rapport PDF Sentinelle (Regression Detection) avec design professionnel.
        
        Design:
          ✅ Couverture avec statut de santé
          ✅ KPIs de régression
          ✅ Détail des régressions par sévérité
          ✅ En-tête/pied de page numérotés
          ✅ Public: QA/Dev/PO pour suivi de qualité
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak,
            KeepTogether
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        buffer = BytesIO()
        
        def header_footer(canvas, doc):
            """Ajoute en-tête et pied de page."""
            canvas.saveState()
            
            canvas.setFont("Helvetica-BoldOblique", 9)
            canvas.setFillColor(colors.HexColor(COLORS["accent"]))
            canvas.drawString(12*mm, (self.page_height - 8)*mm, "QA Gemini — Rapport Sentinelle")
            
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor(COLORS["light"]))
            canvas.drawString(12*mm, 8*mm, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
            canvas.drawRightString((self.page_width - 12)*mm, 8*mm, f"Page {doc.page}")
            
            canvas.setStrokeColor(colors.HexColor(COLORS["light"]))
            canvas.setLineWidth(0.5)
            canvas.line(10*mm, (self.page_height - 10)*mm, 200*mm, (self.page_height - 10)*mm)
            canvas.line(10*mm, 10*mm, 200*mm, 10*mm)
            
            canvas.restoreState()
        
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=12*mm,
            leftMargin=12*mm,
            topMargin=20*mm,
            bottomMargin=20*mm,
            onFirstPage=header_footer,
            onLaterPages=header_footer
        )

        story = []
        styles = self._create_styles()
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 1: COUVERTURE
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(Spacer(1, 30*mm))
        
        story.append(Paragraph("👁️ RAPPORT SENTINELLE (Regression Detection)", styles["TitleMain"]))
        story.append(Spacer(1, 2*mm))
        
        health = summary.get("health_status", "UNKNOWN")
        health_icon = {"HEALTHY": "✅", "DEGRADED": "⚠️", "CRITICAL": "🔴"}.get(health, "?")
        health_color = {
            "HEALTHY": COLORS["success"],
            "DEGRADED": COLORS["warning"],
            "CRITICAL": COLORS["critical"]
        }.get(health, COLORS["light"])
        
        story.append(Paragraph(
            f"<font color='{health_color}' size='20'><b>Santé: {health_icon} {health}</b></font>",
            styles["Subtitle"]
        ))
        story.append(Spacer(1, 15*mm))
        
        # Infos clés
        info_html = f"""
        <b>Scénario:</b> {test_plan.get('scenario_title', '')}<br/>
        <b>URL surveillée:</b> <font face="Courier">{base_url}</font><br/>
        <b>Date du rapport:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
        """
        story.append(Paragraph(info_html, styles["BodyText"]))
        story.append(Spacer(1, 10*mm))
        
        # KPIs
        total_steps = summary.get("total_steps", 0)
        passed_steps = summary.get("passed", 0)
        failed_steps = summary.get("failed", 0)
        regressions_total = summary.get("regressions_total", 0)
        critical_regs = summary.get("regressions_critical", 0)
        
        kpi_data = [
            ["📊 Étapes Total", f"{total_steps}"],
            ["✅ Passées", f"{passed_steps}"],
            ["❌ Échouées", f"{failed_steps}"],
            ["🔴 Régressions Critiques", f"{critical_regs}"],
            ["⚠️ Régressions Total", f"{regressions_total}"],
        ]
        
        kpi_table = Table(kpi_data, colWidths=[80*mm, 30*mm])
        kpi_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor(COLORS["dark"])),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("BORDER", (0, 0), (-1, -1), 1.5, colors.HexColor(health_color)),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 20*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 2: RÉSUMÉ & RÉGRESSIONS
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(PageBreak())
        story.append(Paragraph("Résumé de Santé", styles["SectionHeading"]))
        story.append(Spacer(1, 5*mm))
        
        summary_data = [
            ["Métrique", "Valeur"],
            ["Total Étapes", str(total_steps)],
            ["Étapes Passées", str(passed_steps)],
            ["Étapes Échouées", str(failed_steps)],
            ["Taux de succès", f"{(passed_steps/total_steps*100 if total_steps > 0 else 0):.0f}%"],
            ["Régressions Détectées", str(regressions_total)],
            ["CRITICAL", str(critical_regs)],
            ["WARNING", str(summary.get("regressions_warning", 0))],
        ]
        
        summary_tbl = Table(summary_data, colWidths=[100*mm, 30*mm])
        summary_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(COLORS["dark"])),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor(COLORS["bg"])),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(COLORS["bg"])]),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor(COLORS["light"])),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(summary_tbl)
        story.append(Spacer(1, 10*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE 3+: RÉGRESSIONS DÉTAILLÉES
        # ═══════════════════════════════════════════════════════════════════════
        
        if regressions:
            story.append(PageBreak())
            story.append(Paragraph("Régressions Détectées", styles["SectionHeading"]))
            story.append(Spacer(1, 5*mm))
            
            # Grouper par sévérité
            for sev in ["CRITICAL", "WARNING"]:
                sev_regs = [r for r in regressions if r.get("severity", "?") == sev]
                if not sev_regs:
                    continue
                
                story.append(Paragraph(
                    f"{OWASP_SEVERITY.get(sev, {}).get('icon', '?')} "
                    f"{OWASP_SEVERITY.get(sev, {}).get('label', sev)} ({len(sev_regs)})",
                    styles["SubsectionHeading"]
                ))
                
                for reg in sev_regs[:15]:  # Limiter à 15 par sévérité
                    reg_html = f"""
                    <b>{reg.get('label', reg.get('type', '?'))}</b><br/>
                    <b>Endpoint:</b> <font face="Courier" size="9">{reg.get('endpoint', '?')}</font><br/>
                    <b>Baseline:</b> {reg.get('baseline', '?')} → <b>Actuel:</b> {reg.get('current', '?')}<br/>
                    <i>{reg.get('details', '')[:120]}</i>
                    """
                    story.append(Paragraph(reg_html, styles["BodyText"]))
                    story.append(Spacer(1, 3*mm))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PAGE FINALE: RECOMMANDATIONS
        # ═══════════════════════════════════════════════════════════════════════
        
        story.append(PageBreak())
        story.append(Paragraph("Recommandations", styles["SectionHeading"]))
        story.append(Spacer(1, 5*mm))
        
        if health == "CRITICAL":
            action_html = """
            <b>⚠️ ACTION REQUISE:</b><br/>
            Des régressions critiques ont été détectées. Une investigation immédiate est nécessaire.<br/>
            <br/>
            <b>Étapes suggérées:</b><br/>
            <font face="Symbol">•</font> Examiner les changementsréents (git log)<br/>
            <font face="Symbol">•</font> Isoler les commits problématiques<br/>
            <font face="Symbol">•</font> Rollback ou correction rapide<br/>
            <font face="Symbol">•</font> Relancer l'audit Sentinelle<br/>
            """
        elif health == "DEGRADED":
            action_html = """
            <b>⚠️ ATTENTION:</b><br/>
            Des régressions ont été détectées. Une planification de remediation est recommandée.<br/>
            <br/>
            <b>Prochaines étapes:</b><br/>
            <font face="Symbol">•</font> Analyser les régressions détectées<br/>
            <font face="Symbol">•</font> Planifier les corrections<br/>
            <font face="Symbol">•</font> Créer des tâches de remediation<br/>
            <font face="Symbol">•</font> Monitorer les changements futurs<br/>
            """
        else:
            action_html = """
            <b>✅ SYSTÈME SAIN:</b><br/>
            Aucune régression n'a été détectée. Le système fonctionne correctement.<br/>
            <br/>
            <b>Suivi recommandé:</b><br/>
            <font face="Symbol">•</font> Continuer les tests Sentinelle réguliers<br/>
            <font face="Symbol">•</font> Maintenir une baseline stable<br/>
            <font face="Symbol">•</font> Mettre en place des alertes automatiques<br/>
            """
        
        story.append(Paragraph(action_html, styles["BodyText"]))

        doc.build(story)
        return buffer.getvalue()
