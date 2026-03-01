# 🤖 QA Gemini Tool v2 — Mission Control

Tests QA · Audit Sécurité OWASP · Surveillance Sentinelle  
Piloté par Gemini 2.0 Flash. Interface web temps réel. CLI complet.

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

## Les trois modes

### TESTS — Tests fonctionnels

Décrivez en français ce que vous voulez tester, Gemini génère et exécute le plan.

```bash
python main.py cli --url http://localhost:5000 \
  --scenario "Tester la page d'accueil, l'API /api/users et l'authentification"
```

### SÉCURITÉ — Audit OWASP automatique

Gemini génère 20-30 checks ciblés, exécute les tests, retourne un score 0-100 avec grade A-F.

Couvre : A01 Access Control · A02 Crypto · A03 Injection · A05 Misconfiguration · A07 Auth Failures

```bash
python main.py cli --url http://localhost:5000 --mode security
```

### SENTINELLE — Détection de régressions silencieuses

Première exécution → baseline sauvegardée.  
Exécutions suivantes → comparaison et alertes sur les dérives.

Détecte :
- Changements de code HTTP (200→500 : CRITICAL)
- Dégradation de performance (>30% plus lent : WARNING)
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

---

## Options CLI complètes

```
--url URL              URL de l'application cible
--api-key CLE          Clé Gemini (ou variable GEMINI_API_KEY)
--mode MODE            standard | security | sentinel (défaut: standard)
--scenario TEXTE       Description du test en français
--preset NOM           Utiliser un preset de qa_gemini.yml
--output FICHIER       Rapport de sortie (.html | .json | .txt)
--reset-baseline       Supprimer la baseline avant l'exécution (sentinel)
```

---

## Rapports — --output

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