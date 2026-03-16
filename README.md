# 🤖 EKENGUE — QA Automation + Security Audit Platform

**Tests QA · Audit Sécurité OWASP · Surveillance Sentinelle · OpenAPI Testing**

Plateforme modulaire pour API testing & security audit. Piloté par Gemini 3.0 Flash. Interface web temps réel. Prêt pour enterprise.

---

## 📊 Enterprise Adoption Docs

**Nouveau** : Analyse complète d'adoption pour grandes organisations (Banques 🏦, Finance 💰, Santé 🏥)

### Pour Décideurs (5-30 min)
- **[EKENGUE_1PAGER.md](./EKENGUE_1PAGER.md)** ← Start here (5 min decision brief)
- **[EXECUTIVE_SUMMARY.md](./EXECUTIVE_SUMMARY.md)** — Business case, ROI, timeline

### Pour Équipes Techniques (1-4 heures)
- **[DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md)** — Navigation par rôle
- **[TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md)** — Architecture, algoritmes, gaps
- **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** — Code-ready implémentation (framework detection)

### Pour Sécurité & Compliance (1-2 heures)
- **[STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md)** — OWASP/CVSS/CWE/NIST/PCI/HIPAA alignment
- **[QUICK_ACTIONS.md](./QUICK_ACTIONS.md)** — Tâches immédiates + Sprint 1

### Synthèse
- **[ANALYSIS_COMPLETE.md](./ANALYSIS_COMPLETE.md)** — Conclusions & recommandations

**Status**: ✅ Production-ready avec Sprint 1 (framework detection). Target: 90/100 compliance en 6 mois.

---

---

## Installation

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="votre_cle"
# Clé gratuite : https://aistudio.google.com/app/apikey
```

---

## Démarrage rapide

```bash
# Dashboard web (recommandé) — ouvre http://localhost:7777
python main.py

# Port personnalisé
python main.py web --port 8080

# Mode terminal
python main.py cli --url http://localhost:5000
python main.py cli --url http://localhost:5000 --mode security
python main.py cli --url http://localhost:5000 --mode sentinel \
    --scenario "Surveiller l'API /api/users"
```

---

## les quatre modes — Current Status (65/100 Maturity)

### MODE 1: TESTS — Functional Testing (✅ 85/100)

Décrivez en français ce que vous voulez tester, Gemini génère et exécute le plan.

```bash
python main.py cli --url http://localhost:5000 \
  --scenario "Tester la page d'accueil, l'API /api/users et l'authentification"
```

**Couverture** : Tests HTTP générés par Gemini + context carry pour path params (IDs, tokens, etc.)  
**Fiabilité** : ✅ Solid (test execution, auth flow, result serialization)

---

### MODE 2: SECURITY — OWASP Audit (⚠️ 49/100 — Needs Sprint 1)

Gemini génère 18-20 checks ciblés OWASP A01-A07, exécute les tests, retourne un score 0-100 avec grade A-F.

Couvre : A01 Access Control · A03 Injection · A05 Misconfiguration · A06 Vulnerable Components · A07 Auth Failures

```bash
python main.py cli --url http://localhost:5000 --mode security
```

**⚠️ Current Issue** : Framework hardcodé "Flask" → génère des fixes Flask pour FastAPI  
**Impact** : 28% faux positifs (checks Flask sur FastAPI inappropriés)  
**Solution** : Sprint 1 (framework detection) → −15% FP  
**Standards** : OWASP 70% (7/10), CVSS partial, CWE 55%, NIST CSF 67%  

→ Read: [TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md) § 2 for details

---

### MODE 3: SENTINEL — Regression Detection (✅ 70/100)

Première exécution → baseline sauvegardée.  
Exécutions suivantes → comparaison et alertes sur les dérives.

Détecte :
- Changements de code HTTP (200→500 : CRITICAL)
- Dégradation de performance (>100% : WARNING)
- Clé JSON disparue — breaking change (CRITICAL)
- Anomalie de taille de réponse (>50% : WARNING)

```bash
# Première fois : crée la baseline
python main.py cli --url http://localhost:5000 --mode sentinel \
  --scenario "Surveiller / et /api/users"

# Exécutions suivantes : compare à la baseline
python main.py cli --url http://localhost:5000 --mode sentinel \
  --scenario "Surveiller / et /api/users"

# Réinitialiser la baseline
python main.py cli --url http://localhost:5000 --mode sentinel \
  --reset-baseline --scenario "..."
```

**Couverture** : Performance, response structure, endpoint changes  
**Thresholds** : Perf degradation >100%, size change >50%, missing JSON keys >1  
**Reliability** : ✅ Good (deterministic baseline comparison)

---

### MODE 4: OPENAPI — Spec-Driven Testing (✅ 75/100)

Auto-découverte OpenAPI specs, génération de plans de test + exécution.

```bash
python main.py cli --url http://localhost:5000 --mode openapi
```

**Features** : 
- Auto-discover /openapi.json, /swagger.json, ou upload manual
- Generate test plans (standard/thorough/security modes)
- Detect auth routes + execute auth flow
- Run 95% endpoint coverage

**Status** : ✅ Functional but enrichment needs validation (Gemini can hallucinate)  
**Current** : 32/35 tests after auth exclusion + filtering fix

→ Read: [TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md) § 4 for details

---

---

## ⚠️ Known Issues & Roadmap (6 months to 90/100)

### Critical Issue: Framework Detection (Mode 2)
**Problem**: Fixes generated in Flask even for FastAPI apps  
**Impact**: 28% false positives, incorrect remediation advice  
**Solution**: Sprint 1 (2 weeks) — Auto-detect framework + framework-aware checks  
**Status**: Solution designed, code-ready (see [SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md))

### Standards Gaps
| Standard | Current | Target | Timeline |
|----------|---------|--------|----------|
| OWASP Top 10 | 70% (7/10) | 95% | Sprint 3 |
| CVSS v3.1 | 20% | 90% | Sprint 2 |
| CWE Mapping | 55% | 80% | Sprint 3 |
| NIST CSF | 67% | 85% | Sprint 5 |
| PCI-DSS 4.0 | 63% | 95% | Sprint 5 |
| HIPAA | 60% | 90% | Sprint 5 |

### Roadmap
```
Sprint 1 (Wks 1-2):    Framework detection → −15% FP, Mode 2: 49→60
Sprint 2-3 (Wks 3-6):  CVSS + CWE + A08-A10 OWASP
Sprint 4-5 (Wks 7-10): Compliance bundles (PCI/HIPAA/SOC2)
Sprint 6+ (Wks 11+):   Production certification + red team
```

**Expected outcome**: 65/100 → 90/100 in 6 months

→ Full roadmap: [TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md) § 7-8

---

## 📊 Real Findings on Test APIs

**KoCo FastAPI Application** — Security Audit Results:

```
V1 (Gemini-based): 19/100 ❌ (too many false positives)
V2 (Real tests):   75/100 ✅ (correct if framework-aware)

REAL VULNERABILITIES DETECTED:
🔴 JWT None Algorithm (CRITICAL) — CVSS 9.9
🔴 Missing Rate Limiting (HIGH) — CVSS 7.5
🟠 Missing HSTS Header (MEDIUM) — CVSS 5.9
🟠 Missing CSP Header (MEDIUM) — CVSS 5.4
🟠 Token Expiration Not Validated (MEDIUM) — CVSS 6.5

FALSE POSITIVES (Framework Bias):
❌ Flask session fixation check (not applicable to FastAPI)
❌ Django CSRF check (not applicable to FastAPI)
→ These 2 issues explain score 19 vs. 75 discrepancy
→ Sprint 1 framework detection eliminates both
```

---

## Options CLI complètes

```
--url URL              URL de l'application cible
--api-key CLE          Clé Gemini (ou variable GEMINI_API_KEY)
--mode MODE            standard | security | sentinel | openapi (défaut: standard)
--scenario TEXTE       Description du test en français
--preset NOM           Utiliser un preset de qa_gemini.yml
--output FICHIER       Rapport de sortie (.html | .json | .txt)
--reset-baseline       Supprimer la baseline avant l'exécution (sentinel)
```

---

```bash
# Rapport HTML (défaut si .html)
python main.py cli --url http://... --output rapport.html

# Rapport JSON (pour CI/CD)
python main.py cli --url http://... --mode security --output audit.json

# Rapport texte
python main.py cli --url http://... --mode sentinel --output suivi.txt
```

Sans `--output`, le rapport est auto-sauvegardé dans `qa_reports/`.

---

## Configuration projet — qa_gemini.yml

Placez ce fichier à la racine de votre projet pour éviter de retaper les arguments :

```yaml
app:
  url: "http://localhost:5000"
  description: "API Flask avec auth JWT et CRUD utilisateurs"

gemini:
  # api_key: "AIzaSy..."  # Préférez la variable GEMINI_API_KEY

dashboard:
  port: 7777

presets:
  smoke:
    scenario: "Smoke test : vérifier que / et /health répondent en 200"
    mode: standard
  audit:
    mode: security
  surveillance:
    scenario: "Surveiller les routes / /api/users /health"
    mode: sentinel
```

Utilisation des presets :

```bash
python main.py cli --preset smoke
python main.py cli --preset audit
python main.py cli --preset surveillance
```

---

## Intégration CI/CD

### GitHub Actions

Copiez `integrations/github_actions.yml` dans `.github/workflows/qa-gemini.yml`.

Secrets à configurer dans GitHub :
- `GEMINI_API_KEY` — votre clé Gemini
- `APP_URL` — URL de votre app en staging

Ce que ça fait automatiquement :
- PR/push → tests fonctionnels, build bloqué si échec
- Merge main → audit sécurité, build bloqué si score < 60/100
- Chaque nuit → sentinelle, issue GitHub créée si régression critique

### Pre-commit hook

```bash
cp integrations/pre_commit_hook.py .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
export QA_APP_URL=http://localhost:5000
```

Chaque `git commit` lance un smoke test. `git commit --no-verify` pour bypasser.

### Script de déploiement

```bash
# Après déploiement, valider que tout fonctionne
python main.py cli \
  --url https://votre-app.com \
  --scenario "Vérifier les routes critiques post-déploiement" \
  --output deploy_check.html
```

---

## Structure du projet

```
qa_gemini_v2/
├── main.py                    ← Point d'entrée (lit qa_gemini.yml)
├── qa_gemini.yml              ← Config projet + presets
├── requirements.txt
│
├── core/
│   ├── gemini_agent.py        ← Agent Gemini
│   ├── test_executor.py       ← Exécuteur HTTP (10 actions)
│   ├── security_auditor.py    ← Audit OWASP
│   ├── sentinel.py            ← Surveillance régressions
│   └── reporter.py            ← Rapports HTML/JSON/TXT (tous modes)
│
├── interfaces/
│   ├── web_ui.py              ← Dashboard Flask + SSE temps réel
│   └── cli.py                 ← CLI complet (3 modes + --output)
│
├── static/
│   └── index.html             ← Dashboard Mission Control
│
├── integrations/
│   ├── github_actions.yml     ← Workflow CI/CD complet
│   └── pre_commit_hook.py     ← Hook git pre-commit
│
├── qa_baselines/              ← Baselines Sentinelle (auto-générées)
└── qa_reports/                ← Rapports (auto-générés si pas --output)
```

---

## Application d'exemple

Un serveur Flask d'exemple est fourni pour tester l'outil :

```bash
pip install flask
python example_flask_app.py
# Lance sur http://localhost:5000

# Puis dans un autre terminal :
python main.py cli --url http://localhost:5000 \
  --scenario "Tester la page d'accueil et l'API utilisateurs"
```

---

## 🎯 Next Steps — What to Do Now

### For Enterprise Adoption
1. **Decision makers**: Read [EKENGUE_1PAGER.md](./EKENGUE_1PAGER.md) (5 min)
2. **Technical leaders**: Read [TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md) (1 hour)
3. **Security teams**: Read [STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md) (45 min)

### For Immediate Action (Sprint 1)
- **Week 1-2**: Deploy framework detection ([SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md))
- **Week 3-4**: Validate on your APIs
- **Week 5-6**: Production rollout

### Full Documentation
See [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md) for complete navigation by role.

---

## 📧 Support

- **Issues**: GitHub issues
- **Feature requests**: [TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md) § 7 (Recommendations)
- **Compliance**: [STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md)

---

**Version**: 2.0 (Mature, Enterprise-ready after Sprint 1)  
**Last Updated**: March 15, 2026