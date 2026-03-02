# 🎯 GUIDE: V1 VS V2 — QUAND UTILISER QUOI?

**Date:** 2 Mars 2026  
**Version:** post-fusion unified

---

## 🔄 État Actuel

### ✅ Deux Classes Disponibles

Après la fusion, le système supporteoboth:

```python
# V1: Audit guidé par Gemini (Plan dynamique)
from core.security_auditor import SecurityAuditor

# V2: Tests OWASP réels (Vrais payloads)
from core.security_auditor import SecurityAuditorV2
```

### ✅ Backward Compatible

CLI et Web UI continuent de fonctionner SANS changement:

```
interfaces/cli.py      → Utilise SecurityAuditor (v1) par défaut ✅
interfaces/web_ui.py   → Utilise SecurityAuditor (v1) par défaut ✅
```

---

## 📊 Matrice de Décision

### Utiliser **V1 (SecurityAuditor - Gemini)**

✅ **Cas d'usage:**
```
✅ Vous avez une clé API Gemini
✅ Vous voulez une approche ADAPTATIVE (différents checks à chaque fois)
✅ Vous cherchez à générer dynamiquement de nouveaux vecteurs d'attaque
✅ Vous veulent couvrir des cas UNIQUE/spécifiques à votre API
✅ Budget API: vous pouvez payer chaque audit

❌ Inconvénients:
❌ Résultats VARIENT à chaque exécution (peu crédible pour rapports)
❌ Coûts API Gemini à chaque audit
❌ Peut MANQUER des vulnérabilités (dépend de Gemini)
❌ Pas reproductible
```

✅ **Code V1:**
```python
from core.security_auditor import SecurityAuditor

auditor = SecurityAuditor("http://localhost:5000", 
                          api_key="votre_cle_gemini")

# Étape 1: Générer un plan d'audit
plan = auditor.generate_audit_plan("Flask REST API")

# Étape 2: Exécuter les checks du plan
results = auditor.run_audit(plan)

# Étape 3: Calculer le score
score = auditor.calculate_score(results)
print(f"Score: {score['score']}/100")
```

✅ **Exemple d'utilisation:**
- Audit ad-hoc pour une app spécifique
- Génération dynamique basée sur description
- Exploration de nouveaux vecteurs d'attaque
- Audit créatif/adaptatif


---

### Utiliser **V2 (SecurityAuditorV2 - Vrais Tests)**

✅ **Cas d'usage:**
```
✅ Vous voulez des résultats REPRODUCTIBLES (0 dépendance API)
✅ Vous cherchez les vulnérabilités RÉELLES (pas des patterns)
✅ Vous avez besoin de crédibilité pour rapports de sécurité
✅ Vous exécutez régulièrement les mêmes audits
✅ Vous comparez avant/après corrections
✅ Vous documentez la posture de sécurité
✅ Budget: Zéro coût (pas d'API tierce)

✅ Avantages:
✅ Résultats identiques à chaque exécution
✅ Détecte VRAIES vulnérabilités (SQL, IDOR, weak auth)
✅ Aucun coût API
✅ Rapports aux stakeholders: Crédible ✨
✅ Baseline de sécurité mesurable
```

✅ **Code V2:**
```python
from core.security_auditor import SecurityAuditorV2

auditor = SecurityAuditorV2("http://localhost:5000")

# Une seule étape: Exécuter les tests OWASP réels
results = auditor.run_real_security_tests()

# Calculer le risque basé sur vulnérabilités réelles
risk = auditor.calculate_risk_score(results)
print(f"Risque: {risk['grade']} - {risk['total_vulns']} vulns trouvées")
```

✅ **Exemple d'utilisation:**
- Audits de sécurité officiels
- Tests de régression (avant/après patch)
- Rapports de conformité OWASP
- Baseline de posture de sécurité
- CI/CD security gates


---

## 🏆 Recommandations

### **Pour les DEV (Lors du Développement)**
**→ Utilisez V2 (Vrais tests)**

```python
# Dans vos tests d'intégration
def test_security_owasp():
    auditor = SecurityAuditorV2("http://localhost:5000")
    results = auditor.run_real_security_tests()
    
    # Aucune vulnérabilité critique/high tolérée
    critical = [r for r in results if r['status'] == 'VULN' and r['severity'] == 'CRITICAL']
    assert len(critical) == 0, f"Vulnérabilités trouvées: {critical}"
```

_Avantage: Feedback immédiat, testing rapide, zéro dépendance_

---

### **Pour les QA (Tests de Régression)**
**→ Utilisez V2 (Vrais tests)**

```python
# Exécuter les mêmes tests après chaque correction
v2 = SecurityAuditorV2(app_url)
before = v2.run_real_security_tests()
# >>> Fix security issue
after = v2.run_real_security_tests()

# Comparer les résultats (REPRODUCTIBLES)
assert after['total_vulns'] < before['total_vulns']
```

_Avantage: Baseline stable, comparaisons exactes, traçabilité_

---

### **Pour les Product Owners (Rapports)**
**→ Utilisez V2 + PDF (Crédibilité)**

```python
# Audit de sécurité avec rapport professionnel
auditor_v2 = SecurityAuditorV2(app_url)
results = auditor_v2.run_real_security_tests()
risk = auditor_v2.calculate_risk_score(results)

# Générer le rapport PDF
from core.pdf_reporter import PDFReporter
reporter = PDFReporter()
reporter.generate_security_pdf(results, risk, "audit_rapport.pdf")
```

_Avantage: Rapport crédible, scores reproductibles, professionnel_

---

### **Pour les Security Researchers (Exploration)**
**→ Utilisez V1 (Dynamique) OU V2 (Tests réels)**

```python
# Option 1: Exploration dynamique avec Gemini
auditor_v1 = SecurityAuditor(app_url)
plan = auditor_v1.generate_audit_plan("API REST complexe")
v1_results = auditor_v1.run_audit(plan)

# Option 2: Tests détaillés réels
auditor_v2 = SecurityAuditorV2(app_url)
v2_results = auditor_v2.run_real_security_tests()

# Combiner les deux perspectives
combined = merge_results(v1_results, v2_results)
```

_Avantage: Couverture maximale, exploration + validation_

---

## 📋 Cas d'Usage Pratiques

### 1. CI/CD SecurityGate

```yaml
# .github/workflows/security.yml
- name: "OWASP Audit"
  run: |
    python -c "
    from core.security_auditor import SecurityAuditorV2
    auditor = SecurityAuditorV2('http://localhost:5000')
    results = auditor.run_real_security_tests()
    critical = [r for r in results if r['status']=='VULN' 
                 and r['severity']=='CRITICAL']
    exit(1 if critical else 0)
    "
```

**→ Utiliser: V2 (tests reproductibles + déterministes)**

---

### 2. Audit de Sécurité Mensuel Pour Stakeholders

```python
from core.security_auditor import SecurityAuditorV2
from core.pdf_reporter import PDFReporter
from datetime import datetime

# Exécuter audit
auditor = SecurityAuditorV2("https://app.example.com")
results = auditor.run_real_security_tests()
risk = auditor.calculate_risk_score(results)

# Générer rapport
reporter = PDFReporter()
filename = f"security_audit_{datetime.now().strftime('%Y%m%d')}.pdf"
reporter.generate_security_pdf(results, risk, filename)

# Livrer au CSO/CISO
print(f"Rapport généré: {filename}")
print(f"Grade de sécurité: {risk['grade']}")
print(f"Total vulnérabilités: {risk['total_vulns']}")
```

**→ Utiliser: V2 + PDF (crédibilité professionnelle)**

---

### 3. Test Avant Déploiement Production

```bash
# Avant de déployer sur prod
echo "Validation sécurité OWASP v2..."
python main.py cli --mode security --url http://staging:5000 --use-v2

# Si Grade >= A: OK pour production
# Si Grade < A: Non, à corriger d'abord
```

**→ Utiliser: V2 ("gate" de déploiement)**

---

### 4. Exploration de Nouvelles Vulnérabilités

```python
# Vous soupçonnez une vulnérabilité spécifique
from core.security_auditor import SecurityAuditor

# Utiliser Gemini pour générer des checks adaptés
auditor = SecurityAuditor(app_url, api_key="...")
plan = auditor.generate_audit_plan(
    "App Flask + SQLAlchemy: cherche injections SQL "
    "à travers les paramètres query et JSON"
)
results = auditor.run_audit(plan)

# Puis valider avec V2
auditor_v2 = SecurityAuditorV2(app_url)
v2_results = auditor_v2.run_real_security_tests()
```

**→ Utiliser: V1 + V2 (exploration puis validation)**

---

## 🎓 Apprendre Plus

### Tests Inclus en V2

```
✅ A01: Broken Access Control
   - Direct Object Reference (IDOR)
   - Horizontal Privilege Escalation
   
✅ A03: Injection
   - SQL Injection (Time-based)
   - SQL Injection (Union-based)
   - Command Injection
   
✅ A04: Insecure Data Exposure
   - Sensitive Data in Query String
   
✅ A06: Vulnerable & Outdated Components
   - Outdated Dependencies Detection
   
✅ A07: Authentication Failures
   - Weak Password Policy
   - JWT Signature Bypass
   - Session Fixation
```

Chaque test est:
- **Réel:** Envoie des payloads authentiques
- **Mesurable:** Timing, réponse, comportement
- **Reproductible:** Mêmes résultats chaque fois
- **Crédible:** Basé sur standards OWASP

---

## 💡 TL;DR

| Besoin | Recommandation |
|--------|---|
| **CI/CD + Gates** | ✅ **V2** (reproductible) |
| **Rapports Stakeholders** | ✅ **V2** (crédible) |
| **Baselines Sécurité** | ✅ **V2** (mesurable) |
| **Exploration Dynamique** | ✅ **V1** (adaptatif) |
| **Recherche Vulnérabilités** | ✅ **V1 + V2** (combiné) |
| **Audit Mensuel** | ✅ **V2 + PDF** (professional) |
| **Tests Avant Déploiement** | ✅ **V2** (gate) |

---

## 🚀 Next Steps

### Immédiat
1. ✅ Décidez si vous utiliserez V1, V2, ou les deux
2. ✅ Testez sur votre application
3. ✅ Comparez les résultats

### Court terme (optionnel)
1. Ajouter argument `--use-v2` au CLI
2. Mettre en place security gates CI/CD
3. Générer rapports PDF automatiques

### Documentation
- 📄 V2 détecte VRAIES vulnérabilités
- 📄 V1 génère dynamiquement des checks
- 📄 Les deux peuvent coexister

---

**Status:** 🟢 **PRÊT À CHOISIR votre approche!**
