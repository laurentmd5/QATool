# 📚 Documentation complète — Ekengue QA Gemini Tool v2

## 1. Présentation générale

Ekengue QA & Sec Tool est une plateforme d’audit QA et sécurité automatisée pour APIs et applications web (Flask, Django, etc.), pilotée par IA (Gemini 3). Elle propose :
- Génération et exécution de plans de tests fonctionnels et sécurité (OWASP)
- Détection de régressions (mode Sentinelle)
- Notifications multi-canaux (Slack, Discord, Email)
- Rapports professionnels (HTML, JSON, TXT, PDF)
- Intégration CI/CD, CLI et Dashboard web temps réel

## 2. Architecture et modules principaux

```
qa_gemini_v2/
├── main.py                # Point d’entrée (CLI/web)
├── qa_gemini.yml          # Config projet + presets
├── core/
│   ├── gemini_agent.py    # Agent IA Gemini (génère plans de test)
│   ├── test_executor.py   # Exécuteur HTTP (toutes actions)
│   ├── security_auditor.py# Audit OWASP v2 (vrais tests)
│   ├── sentinel.py        # Surveillance régressions
│   ├── notifier.py        # Orchestrateur notifications (Slack, Discord, Email)
│   ├── reporter.py        # Génération rapports HTML/JSON/TXT
│   ├── pdf_reporter.py    # Génération PDF pro (OWASP)
│   ├── fix_advisor.py     # Génération de correctifs IA
│   ├── auth_manager.py    # Authentification (JWT, API Key, Basic, Session)
│   ├── openapi_parser.py  # Parsing specs OpenAPI/Swagger
│   └── history_db.py      # Historique runs/tests (SQLite)
├── interfaces/
│   ├── cli.py             # CLI complète (3 modes)
│   └── web_ui.py          # Dashboard Flask + SSE
├── static/                # Fichiers web UI
├── integrations/          # CI/CD, hooks
├── qa_baselines/          # Baselines Sentinelle
└── qa_reports/            # Rapports générés
```

## 3. Fonctionnalités principales & séquences d’utilisation

### 3.1. Modes d’utilisation
- **Standard** : tests fonctionnels générés par IA à partir d’un scénario en français/anglais
- **Security** : audit automatisé OWASP (A01, A02, A03, A05, A07)
- **Sentinelle** : détection de régressions par comparaison à une baseline

### 3.2. Séquence type (CLI)
1. Lancement : `python main.py cli --url http://localhost:5000 --mode security`
2. Chargement config (qa_gemini.yml, presets, clés API)
3. Génération du plan de test (GeminiAgent)
4. Exécution des étapes (TestExecutor)
5. Audit sécurité (SecurityAuditor)
6. Détection régressions (Sentinel)
7. Notification (Notifier)
8. Génération rapport (Reporter/PDFReporter)

### 3.3. Séquence type (Web UI)
1. Lancement : `python main.py` (ouvre dashboard Flask)
2. Saisie du scénario/test dans l’UI
3. Suivi temps réel via SSE (Server-Sent Events)
4. Visualisation des résultats, téléchargement du rapport

### 3.4. Intégration CI/CD
- GitHub Actions : audit automatique sur PR/merge, blocage si score < 60/100
- Pre-commit hook : smoke test à chaque commit

## 4. Détail des modules et cas d’utilisation

### 4.1. GeminiAgent (core/gemini_agent.py)
- Génère des plans de test HTTP à partir de scénarios naturels
- Utilise Gemini 3 (API clé requise)
- Cas d’usage : automatiser la création de tests, coverage rapide

### 4.2. TestExecutor (core/test_executor.py)
- Exécute toutes les actions du plan (GET, POST, CHECK_STATUS, etc.)
- Supporte tests de charge, validation JSON, headers, etc.
- Cas d’usage : exécution fiable, mesure de performance

### 4.3. SecurityAuditor (core/security_auditor.py)
- Réalise un audit OWASP v2 réel (tests HTTP, injections, auth, etc.)
- Génère un score, grade, et liste de vulnérabilités
- Cas d’usage : audit sécurité automatisé, détection de failles critiques

### 4.4. Sentinel (core/sentinel.py)
- Compare les résultats actuels à une baseline sauvegardée
- Détecte : régressions, changements de perf, breaking changes JSON
- Cas d’usage : surveillance continue, alertes proactives

### 4.5. Notifier (core/notifier.py)
- Orchestrateur multi-canaux : Slack, Discord, Email (SMTP)
- Envoie alertes critiques/high, dégradations, régressions
- Cas d’usage : alerting temps réel, intégration équipe

### 4.6. Reporter & PDFReporter (core/reporter.py, core/pdf_reporter.py)
- Génèrent des rapports professionnels (HTML, JSON, TXT, PDF)
- PDF : charte graphique OWASP, graphiques, résumé, détails
- Cas d’usage : reporting pour PO, dev, audit externe

### 4.7. FixAdvisor (core/fix_advisor.py)
- Génère des correctifs de code pour chaque vulnérabilité détectée
- Explique la cause, propose un patch, donne un test case
- Cas d’usage : remédiation rapide, pédagogie sécurité

### 4.8. AuthManager (core/auth_manager.py)
- Gère l’authentification pour les tests (JWT, API Key, Basic, Session)
- Cas d’usage : tests sécurisés, simulation d’utilisateurs

### 4.9. OpenAPIParser (core/openapi_parser.py)
- Parse specs OpenAPI/Swagger, génère plans de test couvrant tous les endpoints
- Cas d’usage : coverage exhaustif, tests de non-régression

### 4.10. HistoryDB (core/history_db.py)
- Stocke l’historique des runs/tests (SQLite, thread-safe)
- Cas d’usage : suivi des tendances, analyse de la qualité

### 4.11. Interfaces (CLI & Web UI)
- CLI : 3 modes, presets, output multi-format, intégration CI/CD
- Web UI : dashboard Flask, SSE temps réel, visualisation, téléchargement rapport

## 5. Exemples de séquences d’utilisation

### 5.1. Audit sécurité complet (CLI)
```bash
python main.py cli --url http://localhost:5000 --mode security --output audit.html
```
- Génère un plan de test sécurité (GeminiAgent)
- Exécute les tests (TestExecutor)
- Réalise l’audit OWASP (SecurityAuditor)
- Génère un rapport HTML
- Envoie notifications si failles critiques

### 5.2. Détection de régression (Sentinelle)
```bash
python main.py cli --url http://localhost:5000 --mode sentinel
```
- Compare à la baseline précédente (Sentinel)
- Détecte régressions, alertes, génère rapport

### 5.3. Génération de correctif automatique
```bash
python main.py cli --url http://localhost:5000 --mode security
# Après détection d’une faille, FixAdvisor propose un patch et un test case
```

### 5.4. Utilisation Web UI
- Lancer `python main.py` puis ouvrir http://localhost:7777
- Saisir un scénario, suivre l’exécution en temps réel
- Télécharger le rapport généré

## 6. Dépendances principales
- Python 3.8+
- Flask, requests, pyyaml, reportlab, rich, google-genai

## 7. Points d’entrée et configuration
- `main.py` : point d’entrée CLI/web
- `qa_gemini.yml` : configuration projet, presets, notifications
- `requirements.txt` : dépendances Python

## 8. Pour aller plus loin
- Voir README.md pour quickstart, options CLI, intégration CI/CD, structure projet
- Voir les fichiers .md pour guides détaillés, analyses, rapports

---

*Documentation générée automatiquement le 10 mars 2026.*
