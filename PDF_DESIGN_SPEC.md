# 📋 Rapport PDF — Spécification Design

**Status:** ✅ IMPLÉMENTÉ  
**Date:** 2 Mars 2026  
**Version:** 2.0 (Premium Edition)

---

## 🎯 Objectifs

Créer des **rapports PDF professionnels** qui répondent aux besoins de plusieurs audiences:

| Public | Besoin | Découverte |
|--------|--------|-----------|
| **QA** | Vue d'ensemble + détails techniques | Récapitulatif + métriques + détail |
| **Dev** | Corrections + Code implémentation | Fixes avec snippets + explications |
| **Product Owner** | Score + Risques + Timeline | Grade + KPIs + Action requise |

---

## 🎨 Charte Graphique OWASP

### Palette de Couleurs

```python
COLORS = {
    # Sévérités
    "critical": "#c0392b",  # Rouge vif (OWASP Top 10)
    "high": "#e74c3c",      # Rouge orange
    "medium": "#f39c12",    # Orange
    "low": "#f1c40f",       # Jaune
    "info": "#27ae60",      # Vert
    
    # Neutrals
    "dark": "#2c3e50",      # Gris foncé (headers)
    "mid": "#34495e",       # Gris moyen
    "light": "#95a5a6",     # Gris clair
    "white": "#ffffff",     # Blanc
    
    # Accents
    "accent": "#3498db",    # Bleu (lignes)
}
```

### Iconographie Standardisée

| Sévérité | Icon | Label | Couleur |
|----------|------|-------|---------|
| CRITICAL | 🔴 | CRITIQUE | #c0392b |
| HIGH | 🟠 | ÉLEVÉ | #e74c3c |
| MEDIUM | 🟡 | MOYEN | #f39c12 |
| LOW | 🟢 | BAS | #f1c40f |
| STATUS OK | ✅ | PASSÉ | #27ae60 |
| STATUS KO | ❌ | ÉCHOUÉ | #c0392b |

---

## 📄 Structures PDF (par type de rapport)

### 1. AUDIT DE SÉCURITÉ (Security PDF)

**Pages:**
```
┌─ Page 1: COUVERTURE
│  ├─ Titre: "🔐 AUDIT DE SÉCURITÉ OWASP"
│  ├─ Grade (couleur dynamique A:vert → F:rouge)
│  ├─ Score: X/100
│  ├─ URL auditée
│  ├─ Date/Heure
│  └─ KPIs résumé (Checks, Passés, Critiques, Élevés)
│
├─ Page 2: RÉSUMÉ EXÉCUTIF
│  ├─ Table résumé complet
│  │  ├─ Total Checks
│  │  ├─ Checks réussis
│  │  ├─ Vulnérabilités trouvées
│  │  ├─ CRITICAL / HIGH / MEDIUM
│  │  └─ Statut
│  └─ Table stylisée (dark header, alternating rows)
│
├─ Pages 3+: VULNÉRABILITÉS DÉTAILLÉES
│  ├─ Groupées par sévérité
│  ├─ Pour chaque vulnérabilité:
│  │  ├─ Nom
│  │  ├─ Endpoint (Courier monospace)
│  │  ├─ OWASP ID
│  │  ├─ Message
│  │  └─ Détails techniques
│  └─ Limité à 15 par sévérité (évite surcharge)
│
├─ Page(s): GUIDE DE REMEDIATION
│  ├─ Corrections par ordre de sévérité
│  ├─ Pour chaque fix:
│  │  ├─ Endpoint
│  │  ├─ Cause racine
│  │  ├─ Explication
│  │  └─ Code corrigé (avec boîte stylisée)
│  └─ Max 10 fixes
│
└─ Page finale: CONCLUSION & PROCHAINES ÉTAPES
   ├─ Résumé chiffré
   ├─ Priorités: P0 (Immédiat) → P2 (Suivi)
   └─ Références OWASP

En-tête/Pied: Numérotation, date, titre du rapport
```

**Améliorations clés:**
- ✅ En-tête/pied de page automatisés avec numérotation
- ✅ Couleurs OWASP sur tous les éléments
- ✅ Mise en page aérée (espaces blancs)
- ✅ Tables alternées (alternating row colors)
- ✅ Code en boîte avec fond gris
- ✅ Action requise en rouge si CRITICAL détecté

---

### 2. TESTS STANDARDS (Standard PDF)

**Pages:**
```
┌─ Page 1: COUVERTURE
│  ├─ Titre: "📋 RAPPORT DE TESTS QA"
│  ├─ Taux de succès (couleur dynamique: >90%=vert, >70%=orange, <70%=rouge)
│  ├─ Scénario de test
│  ├─ URL testée
│  └─ KPIs (Total, Passées, Échouées, Taux%)
│
├─ Page 2: RÉSUMÉ & DÉTAIL
│  ├─ Table résumé
│  │  ├─ Statut (PASS/FAIL/ERROR)
│  │  ├─ Nombre
│  │  └─ Taux %
│  └─ Détail de chaque étape
│     ├─ Icône statut (✅/❌/⏸️)
│     ├─ Description
│     ├─ Message
│     └─ Durée (ms)
│
└─ Page 3+: ANALYSE IA (optionnelle)
   └─ Recommandations générées par Gemini

En-tête/Pied: Numérotation, date
```

**Améliorations clés:**
- ✅ Taux de succès en couleur dynamique
- ✅ Tables avec alternating row colors
- ✅ Icônes de statut cohérentes
- ✅ Analyse IA intégrée comme section finale

---

### 3. SENTINEL (Regression Detection PDF)

**Pages:**
```
┌─ Page 1: COUVERTURE
│  ├─ Titre: "👁️ RAPPORT SENTINELLE"
│  ├─ Statut de santé (HEALTHY/DEGRADED/CRITICAL)
│  ├─ Couleur dynamique selon santé
│  ├─ Scénario surveillé
│  ├─ URL
│  └─ KPIs Sentinelle
│
├─ Page 2: RÉSUMÉ DE SANTÉ
│  ├─ Table complète avec:
│  │  ├─ Étapes (Total/Passées/Échouées)
│  │  ├─ Taux de succès
│  │  ├─ Régressions détectées (Total/CRITICAL/WARNING)
│  │  └─ Statut global
│  └─ Border coloré selon statut santé
│
├─ Pages 3+: RÉGRESSIONS DÉTAILLÉES
│  ├─ Groupées par: CRITICAL → WARNING
│  ├─ Pour chaque régression:
│  │  ├─ Label/Type
│  │  ├─ Endpoint
│  │  ├─ Baseline value → Valeur actuelle
│  │  └─ Détails
│  └─ Max 15 par sévérité
│
└─ Page finale: RECOMMANDATIONS
   ├─ SI CRITICAL:
   │  ├─ ⚠️ ACTION REQUISE
   │  └─ Étapes: Examiner, Isoler, Rollback, Relancer
   ├─ SI DEGRADED:
   │  ├─ ⚠️ ATTENTION
   │  └─ Étapes: Analyser, Planifier, Créer tâches
   └─ SI HEALTHY:
      ├─ ✅ SYSTÈME SAIN
      └─ Suivi: Continuer tests, Maintenir baseline

En-tête/Pied: Numérotation, date, titre
```

**Améliorations clés:**
- ✅ Couleur dynamique selon santé (HEALTHY/DEGRADED/CRITICAL)
- ✅ Recommandations contextuelles
- ✅ Group par sévérité comme Sécurité
- ✅ Baseline vs Current value visible

---

## 🎯 Éléments Visuels

### En-têtes et Pieds de Page

**En-tête (top):**
```
═══════════════════════════════════════════════════════════════════════════
QA Gemini — Rapport de Sécurité          |          [Ligne séparation]
───────────────────────────────────────────────────────────────────────────
```

**Pied de page (bottom):**
```
───────────────────────────────────────────────────────────────────────────
Généré le 02/03/2026 à 14:30                           Page 2
═══════════════════════════════════════════════════════════════════════════
```

### Boîtes de Contenu

**Boîte KPI:**
```
┌──────────────────────────────────────────────┐
│ 📊 Total Checks          │    28             │
│ ✅ Passés                │    22             │
│ 🔴 Critique              │     2             │
│ 🟠 Élevé                 │     4             │
└──────────────────────────────────────────────┘
  [Border: couleur accent bleu]
  [Fond: gris clair #ecf0f1]
```

**Boîte Code:**
```
┌──────────────────────────────────────────────┐
│ ✓ Code corrigé:                              │
│ ┌──────────────────────────────────────────┐ │
│ │ function auth(user, pass) {              │ │
│ │   if (pass === "admin123") return true;  │ │
│ │   return false; }                        │ │
│ └──────────────────────────────────────────┘ │
│ [Font: Courier 8pt, Fond: #f5f5f5]           │
└──────────────────────────────────────────────┘
```

**Tables Stylisées:**
```
┌──────────────────────────┬──────────┬────────┐
│ Métrique    (dark bg)    │ Valeur   │ Statut │
├──────────────────────────┼──────────┼────────┤
│ Total Checks             │    28    │   ✅   │  ← Alternating: white
│ Vulnérabilités trouvées  │     6    │   ⚠️   │  ← Alternating: #ecf0f1
│ CRITICAL                 │     2    │   🔴   │  ← Alternating: white
└──────────────────────────┴──────────┴────────┘
  [Border: 1px gris clair partout]
  [Padding: 8px]
```

---

## 🎨 Mise en Page Professionnelle

### Espacement
- **Margin Page:** 12mm (pro)
- **Top Margin:** 20mm (header)
- **Bottom Margin:** 20mm (footer)
- **Space après titre:** 2mm
- **Space après heading:** 5mm
- **Space après contenu:** 6mm
- **Space entre vulnérabilités:** 3mm

### Typographie
| Élément | Font | Size | Color |
|---------|------|------|-------|
| Titre Principal | Helvetica-Bold | 28 | #2c3e50 (dark) |
| Section Heading | Helvetica-Bold | 14 | #2c3e50 + border |
| Subsection | Helvetica-Bold | 11 | #2c3e50 |
| Body Text | Helvetica | 10 | #2c3e50 |
| Code | Courier | 8 | #34495e |
| Pied de page | Helvetica | 8 | #95a5a6 (light) |

### Couleurs Dynamiques
- **Grade A:** ✅ Vert (#27ae60)
- **Grade B:** ✅ Bleu (#2ecc71)
- **Grade C:** ⚠️ Orange (#f39c12)
- **Grade D:** 🟠 Orange foncé (#e67e22)
- **Grade F:** 🔴 Rouge (#c0392b)

- **Taux Succès >90%:** Vert
- **Taux Succès >70%:** Orange
- **Taux Succès <70%:** Rouge

---

## 🔄 Intégration avec Code Existant

### Utilisation Simple

```python
from core.pdf_reporter import PDFReporter

reporter = PDFReporter()

# Audit de sécurité
pdf_bytes = reporter.generate_security_pdf(
    base_url="https://api.example.com",
    audit_plan=audit_plan,
    results=audit_results,
    score={"score": 72, "grade": "C", "risk_level": "MEDIUM", "passed": 22},
    fixes=fixes_list
)

# Tests standards
pdf_bytes = reporter.generate_standard_pdf(
    base_url="https://api.example.com",
    test_plan=test_plan,
    results=test_results,
    ai_analysis="L'API présente une bonne couverture..."
)

# Sentinelle
pdf_bytes = reporter.generate_sentinel_pdf(
    base_url="https://api.example.com",
    test_plan=test_plan,
    results=results,
    regressions=regressions_list,
    summary={"health_status": "DEGRADED", "total_steps": 28, ...}
)
```

### Sauvegarde

```python
# Via CLI
python main.py cli --mode security --url https://api.example.com --output audit.pdf

# Via Web UI
# Sélectionner format "PDF" → bouton "Export" → Téléchargement

# Via Code
with open("audit.pdf", "wb") as f:
    f.write(pdf_bytes)
```

---

## ✨ Améliorations Apportées

### Avant (v1)
- ❌ Tables brutes sans coulreurs
- ❌ Pas de mise en page aérée
- ❌ Pas d'en-tête/pied de page
- ❌ Pas de numérotation de pages
- ❌ Couleurs inconsistentes
- ❌ Peu de visuels
- ❌ Public cible unique (QA)

### Après (v2 Premium)
- ✅ **Charte graphique OWASP** complète
- ✅ **En-têtes/pieds de page** automatisés
- ✅ **Numérotation** de pages
- ✅ **Mise en page aérée** avec espacements
- ✅ **Couleurs dynamiques** selon sévérité/score
- ✅ **Tables stylisées** avec alternating rows
- ✅ **Boîtes de code** avec fond gris
- ✅ **KPIs visuels** en haut de page
- ✅ **Public multi-cible** (QA/Dev/PO)
- ✅ **Recommandations contextuelles**
- ✅ **Sections claires et structurées**

---

## 📊 Exemple Visuel (Audit Sécurité)

```
╔════════════════════════════════════════════════════════════════════════╗
║                   QA Gemini — Rapport de Sécurité           Page 1    ║
╠════════════════════════════════════════════════════════════════════════╣
║                                                                        ║
║                    🔐 AUDIT DE SÉCURITÉ OWASP                        ║
║                                                                        ║
║                      Grade: C | Score: 72/100                        ║
║                                                                        ║
║  URL auditée: https://api.example.com                                ║
║  Date du rapport: 02/03/2026 14:30:23                               ║
║  Niveau de risque: MEDIUM                                            ║
║                                                                        ║
║  ┌───────────────────────────────────────────────────────────────┐  ║
║  │ 📊 Total Checks        │    28                                │  ║
║  │ ✅ Passés              │    22                                │  ║
║  │ 🔴 Critique            │     2                                │  ║
║  │ 🟠 Élevé               │     4                                │  ║
║  └───────────────────────────────────────────────────────────────┘  ║
║                                                                        ║
║  ⚠️ ACTION REQUISE: 2 vulnérabilité(s) CRITIQUE(S) détectée(s)       ║
║                                                                        ║
╠════════════════════════════════════════════════════════════════════════╣
║  Généré le 02/03/2026 à 14:30                          Page 1         ║
╚════════════════════════════════════════════════════════════════════════╝
```

---

## 🚀 Prochaines Améliorations (v3)

- [ ] Graphiques (matplotlib) - Diagrammes en barres des vulnérabilités
- [ ] Logo/Branding personnalisé
- [ ] Export multi-format (DOCX, XLSX)
- [ ] Historique des audits (comparaison)
- [ ] Signatures électroniques
- [ ] Table des matières automatique
- [ ] Bookmarks PDF interactifs

---

## ✅ Checklist Implémentation

- ✅ Palette OWASP standardisée
- ✅ En-têtes/pieds de page
- ✅ Numérotation automatique
- ✅ 3 templates PDF (Sécurité, Tests, Sentinelle)
- ✅ Mise en page aérée
- ✅ Tables stylisées
- ✅ Boîtes de contenu (KPI, Code)
- ✅ Couleurs dynamiques
- ✅ Public multi-cible (QA/Dev/PO)
- ✅ Recommandations contextuelles
- ✅ Compilation sans erreurs
- ✅ Intégration avec code existant

---

**Status:** 🎉 **PRÊT POUR PRODUCTION**  
**Testable via:** `python main.py cli --mode security --url http://localhost:5000 --output audit.pdf`
