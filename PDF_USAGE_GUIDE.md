# 🎯 Guide d'Utilisation — PDF Professionnel v2.0

## 📖 Table des Matières

1. [Installation](#installation)
2. [Utilisation rapide](#utilisation-rapide)
3. [Exemples de code](#exemples-de-code)
4. [Personnalisation](#personnalisation)
5. [Troubleshooting](#troubleshooting)

---

## Installation

Aucune installation supplémentaire requise!

```bash
# Vérifier que reportlab est installé
pip list | grep reportlab

# Si absent, installer
pip install reportlab>=4.0.0
```

**Dépendances:**
- reportlab>=4.0.0 ✅ (pdf generation)
- google-genai>=0.1.0 ✅ (dépend déjà du projet)
- requests, flask, rich, pyyaml ✅ (existants)

---

## Utilisation Rapide

### 1️⃣ Via CLI (Ligne de commande)

**Audit de Sécurité:**
```bash
python main.py cli --mode security --url https://api.example.com --output audit.pdf
```

**Tests Standards:**
```bash
python main.py cli --mode standard --url https://api.example.com --output tests.pdf
```

**Sentinelle (Regression Detection):**
```bash
python main.py cli --mode sentinel --url https://api.example.com --output sentinel.pdf
```

### 2️⃣ Via Web UI

```bash
# Lancer le serveur web
python main.py web

# Aller à http://localhost:7777/security
# Cliquer sur "Run Audit"
# Attendre la fin
# Cliquer sur "📥 Télécharger PDF"
```

### 3️⃣ Via Code Python

```python
from core.pdf_reporter import PDFReporter

# Créer le reporter
reporter = PDFReporter()

# Générer PDF audit sécurité
pdf_bytes = reporter.generate_security_pdf(
    base_url="https://api.example.com",
    audit_plan={...},
    results=[...],
    score={"score": 72, "grade": "C", "risk_level": "MEDIUM", "passed": 22},
    fixes=[...]  # optionnel
)

# Sauvegarder
with open("audit.pdf", "wb") as f:
    f.write(pdf_bytes)
```

---

## Exemples de Code

### Exemple 1: Audit de Sécurité Complet

```python
from core.pdf_reporter import PDFReporter
from datetime import datetime

# Initialiser
reporter = PDFReporter()

# Données réelles d'audit
audit_results = [
    {
        'status': 'PASS',
        'name': 'SQL Injection Protection',
        'endpoint': '/api/login',
        'severity': 'CRITICAL',
        'owasp_id': 'A03:2021',
        'message': 'Parameters are properly escaped',
        'vuln_details': ''
    },
    {
        'status': 'VULN',
        'name': 'Weak Password Policy',
        'endpoint': '/api/register',
        'severity': 'HIGH',
        'owasp_id': 'A04:2021',
        'message': 'Passwords can be as short as 3 characters',
        'vuln_details': 'Password field accepts weak credentials'
    },
    {
        'status': 'VULN',
        'name': 'Missing CORS Headers',
        'endpoint': '/api/users',
        'severity': 'MEDIUM',
        'owasp_id': 'A05:2021',
        'message': 'No CORS restrictions detected',
        'vuln_details': 'CORS is not properly configured'
    }
]

# Audit score
audit_score = {
    'score': 72,
    'grade': 'C',
    'risk_level': 'MEDIUM',
    'passed': 19,
    'vulnerabilities': 2
}

# Audit plan
audit_plan = {
    'owasp_checks': [
        {'category': 'OWASP Top 10 2021'}
    ]
}

# Corrections suggérées
fixes = [
    {
        'severity': 'HIGH',
        'vulnerability_type': 'Weak Password',
        'endpoint': '/api/register',
        'root_cause': 'No password validation',
        'explanation': 'Implement minimum password length of 12 characters',
        'fixed_code': '''
def validate_password(password):
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    if not any(c.isupper() for c in password):
        raise ValueError("Password must contain uppercase letter")
    return True
        ''',
        'test_case': 'Test with password "short" → should fail'
    },
    {
        'severity': 'MEDIUM',
        'vulnerability_type': 'Missing CORS',
        'endpoint': '/api/users',
        'root_cause': 'CORS not configured',
        'explanation': 'Add CORS headers with proper origins',
        'fixed_code': '''
@app.before_request
def set_cors_headers():
    response = make_response()
    response.headers['Access-Control-Allow-Origin'] = 'https://trusted-domain.com'
    response.headers['Access-Control-Allow-Methods'] = 'GET,POST'
    return response
        ''',
        'test_case': 'Test CORS preflight → should return allowed origins'
    }
]

# Générer PDF
pdf_bytes = reporter.generate_security_pdf(
    base_url='https://secure-app.example.com',
    audit_plan=audit_plan,
    results=audit_results,
    score=audit_score,
    fixes=fixes
)

# Sauvegarder
with open('security_audit_report.pdf', 'wb') as f:
    f.write(pdf_bytes)
    print('✅ Rapport généré: security_audit_report.pdf')
```

---

### Exemple 2: Tests Standards

```python
from core.pdf_reporter import PDFReporter

reporter = PDFReporter()

# Résultats de tests
test_results = [
    {
        'status': 'PASS',
        'step': 1,
        'description': 'Login with valid credentials',
        'message': 'User logged in successfully',
        'duration_ms': 234
    },
    {
        'status': 'PASS',
        'step': 2,
        'description': 'Fetch user profile',
        'message': 'Profile data returned correctly',
        'duration_ms': 156
    },
    {
        'status': 'FAIL',
        'step': 3,
        'description': 'Create new project',
        'message': 'Timeout after 5000ms',
        'duration_ms': 5000
    },
    {
        'status': 'PASS',
        'step': 4,
        'description': 'List projects',
        'message': '15 projects returned',
        'duration_ms': 423
    }
]

# Plan de test
test_plan = {
    'scenario_title': 'API Client Workflow Tests'
}

# Analyse IA (optionnel)
ai_analysis = """
**Résumé d'Analyse:**

Le scénario de test montre une bonne couverture avec un taux de succès de 75% (3/4 étapes).

**Points Forts:**
- Authentification rapide et fiable (234ms)
- Récupération de données performante (156ms)
- Listage des ressources stable (423ms)

**Problèmes Identifiés:**
1. Création de projet lente (timeout 5000ms)
   - Cause probable: Opération I/O inefficace
   - Recommandation: Optimiser la création avec caching ou async

**Prochaines Étapes:**
1. Investiguer la timeout sur l'étape 3
2. Ajouter des tests de performance
3. Implémenter circuit breaker
"""

# Générer PDF
pdf_bytes = reporter.generate_standard_pdf(
    base_url='https://api.example.com',
    test_plan=test_plan,
    results=test_results,
    ai_analysis=ai_analysis
)

# Sauvegarder
with open('test_results_report.pdf', 'wb') as f:
    f.write(pdf_bytes)
    print('✅ Rapport de test généré: test_results_report.pdf')
```

---

### Exemple 3: Rapport Sentinelle

```python
from core.pdf_reporter import PDFReporter

reporter = PDFReporter()

# Résultats de baseline
baseline_results = [
    {'status': 'PASS', 'name': 'API Response Time', 'expected': '< 200ms', 'actual': '180ms'},
    {'status': 'PASS', 'name': 'Error Rate', 'expected': '< 0.1%', 'actual': '0.05%'},
]

# Régressions détectées
regressions = [
    {
        'severity': 'CRITICAL',
        'label': 'API Response Time Degradation',
        'type': 'Performance',
        'endpoint': '/api/users',
        'baseline': '200ms',
        'current': '5000ms',
        'details': 'API is 25x slower than baseline'
    },
    {
        'severity': 'WARNING',
        'label': 'Database Connection Pool Exhausted',
        'type': 'Resource',
        'endpoint': '/api/query',
        'baseline': 'All connections available',
        'current': '95% of pool in use',
        'details': 'Possible memory leak in connection handling'
    }
]

# Résumé de santé
health_summary = {
    'health_status': 'DEGRADED',  # ou 'HEALTHY', 'CRITICAL'
    'total_steps': 50,
    'passed': 48,
    'failed': 2,
    'regressions_total': 2,
    'regressions_critical': 1,
    'regressions_warning': 1
}

# Plan de test
test_plan = {
    'scenario_title': 'Production API Baseline Monitoring'
}

# Générer PDF
pdf_bytes = reporter.generate_sentinel_pdf(
    base_url='https://api.example.com',
    test_plan=test_plan,
    results=baseline_results,
    regressions=regressions,
    summary=health_summary
)

# Sauvegarder
with open('sentinel_report.pdf', 'wb') as f:
    f.write(pdf_bytes)
    print('✅ Rapport Sentinelle généré: sentinel_report.pdf')
```

---

## Personnalisation

### Modifier les Couleurs

Éditez `core/pdf_reporter.py` ligne 22:

```python
COLORS = {
    # Sévérités (modifiez selon votre charte)
    "critical": "#c0392b",  # Rouge
    "high": "#e74c3c",      # Orange
    "medium": "#f39c12",    # Jaune
    "low": "#f1c40f",       # Vert
    
    # Neutrals (votre palette corporate)
    "dark": "#2c3e50",      # Couleur primaire
    "accent": "#3498db",    # Couleur d'accent
}
```

### Modifier les Styles

Éditez `_create_styles()` pour changer polices, tailles, etc:

```python
# Exemple: Augmenter titre
styles.add(ParagraphStyle(
    name="TitleMain",
    fontSize=32,  # était 28
    fontName="Helvetica-Bold"
))
```

### Modifier le Layout

Éditez les marges et espacements:

```python
doc = SimpleDocTemplate(
    buffer,
    pagesize=A4,
    rightMargin=15*mm,    # Augmenter pour plus d'espace
    leftMargin=15*mm,
    topMargin=25*mm,      # Plus d'espace pour en-tête
    bottomMargin=25*mm
)
```

---

## Troubleshooting

### Erreur: "reportlab not found"

**Solution:**
```bash
pip install reportlab>=4.0.0
```

### Erreur: "Style 'BodyText' already defined"

**Solution:** Utiliser des noms uniques de styles (déjà corrigé dans v2.0)
- Les styles utilisent `{name}_Premium` pour éviter conflits
- Pas besoin d'ajouter au stylesheet partagé

### PDF généré mais vide

**Cause:** Données non fournies  
**Solution:** Vérifier que `results`, `score`, `audit_plan` ne sont pas vides

```python
# ❌ Mauvais
results = []  # Vide!
pdf_bytes = reporter.generate_security_pdf(base_url, audit_plan, results, score)

# ✅ Correct
results = [
    {'status': 'PASS', 'name': 'Test 1', ...},
    {'status': 'VULN', 'name': 'Test 2', ...}
]
pdf_bytes = reporter.generate_security_pdf(base_url, audit_plan, results, score)
```

### PDF généré mais sans en-tête/pied

**Cause:** Peut arriver si PDF viewer ne supporte pas les callbacks  
**Solution:** Utiliser Adobe Reader ou autre lecteur standard

### Fonts manquantes dans PDF

**Cause:** reportlab ne trouve pas les fonts  
**Solution:** Utiliser fonts par défaut (`Helvetica`, `Courier`, non `Arial`)

```python
# ❌ Mauvais
fontName="Arial"  # Pas disponible

# ✅ Correct
fontName="Helvetica"  # Toujours disponible
```

---

## 🎉 Exemples de Résultats

### Audit de Sécurité (Score A → F)

```
Grade A (95/100) → Vert   ✅ Sécurisé
Grade B (85/100) → Bleu   ✅ Bon
Grade C (72/100) → Orange ⚠️ À améliorer
Grade D (55/100) → Orange ⚠️ Dangereux
Grade F (20/100) → Rouge  🔴 Critique
```

### Tests (Taux de Succès)

```
>90% → Vert   ✅ Excellent
70-90% → Orange ⚠️ Acceptable
<70% → Rouge  🔴 Problématique
```

### Sentinelle (Santé)

```
HEALTHY → Vert        ✅ Système stable
DEGRADED → Orange     ⚠️ Dégradation
CRITICAL → Rouge      🔴 Urgence
```

---

## 📌 Checklist avant Production

- [ ] Vérifier `reportlab>=4.0.0` installé
- [ ] Tester avec vraies données d'audit
- [ ] Vérifier que PDFs s'ouvrent correctement
- [ ] Tester sur tous les lecteurs PDF (Adobe, Edge, Chrome)
- [ ] Vérifier que les couleurs s'affichent bien
- [ ] Tester avec données minimales (few_checks)
- [ ] Tester avec gros volume (100+ vulnérabilités)
- [ ] Vérifier footer/header sur toutes les pages

---

## 🚀 Prochaines Fonctionnalités

**En développement (optionnel):**
- [ ] Graphiques (matplotlib) – Diagrammes vulnérabilités
- [ ] Export multi-format – DOCX, XLSX, PPT
- [ ] Signatares – Approbation digitale
- [ ] Historique – Comparaison audits
- [ ] Custom logo – Branding

---

## 📞 Support Technique

Pour toute question sur le PDF:

1. Vérifier `PDF_DESIGN_SPEC.md` pour spécifications
2. Vérifier `PDF_IMPROVEMENTS_DELIVERED.md` pour améliorations
3. Consulter les exemples ci-dessus
4. Lancer un audit de test: `python main.py cli --mode security`

---

**Version:** 2.0 Premium Edition  
**Dernière mise à jour:** 2 Mars 2026  
**Status:** ✅ Production Ready
