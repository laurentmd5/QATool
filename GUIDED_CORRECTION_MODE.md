# 📋 Mode "Correction Guidée" — Guide Complet

## Vue d'ensemble

Le mode "Correction Guidée" transforme les rapports de sécurité en **actions concrètes** en générant :
- ✅ **Code exact Django/Flask** à copier-coller
- ✅ **Cause racine** de chaque vulnérabilité  
- ✅ **Code AVANT/APRÈS** côte à côte
- ✅ **Test cases** de validation
- ✅ **Références OWASP** officielles

## Activation

### 1. Configuration (qa_gemini.yml)

```yaml
fix_advisor:
  enabled: true              # Activer les recommandations de fix
  max_fixes: 10              # Max fixes à générer par audit
  framework: "flask"         # flask | django | fastapi
  auto_include_in_report: true  # Inclure dans rapports PDF/HTML
```

### 2. Clé API Gemini

Assurez-vous d'avoir `GEMINI_API_KEY` configurée :
```bash
export GEMINI_API_KEY="AIzaSy..."
```

## Utilisation

### CLI — Affichage interactif

```bash
python main.py cli --url http://localhost:5000 --mode security
```

**Résultat** : Après l'audit, affichage du "Guide de Remédiation" avec :
```
════════════════════════════════════════════════════════════════════
📋 Guide de Remédiation — Code Corrigé
════════════════════════════════════════════════════════════════════

  [RED]█[/RED] 1. [RED]CRITICAL[/RED] Broken Access Control
     Endpoint: /admin
     Cause: Pas de vérification de rôle utilisateur
     
     ┌─ ❌ AVANT (Vulnérable) ─────────────────────────────┐
     │ @app.route('/admin')                               │
     │ def admin_panel():                                 │
     │     return render_template('admin.html')  ❌ VULN  │
     └────────────────────────────────────────────────────┘
     
     ┌─ ✅ APRÈS (Corrigé) ──────────────────────────────┐
     │ @app.route('/admin')                              │
     │ @admin_required                                   │
     │ def admin_panel():                                │
     │     return render_template('admin.html')  ✅ OK   │
     └───────────────────────────────────────────────────┘
     
     💡 Explication: Ajouter un décorateur pour vérifier...
     🧪 Test: Accès sans token admin → doit retourner 403
     📚 OWASP A01:2021 • Flask Security Best Practices
```

### Web UI — Onglet "Fixes"

1. Lancez l'audit de sécurité
2. Allez à l'onglet **"Fixes"** dans Mission Control
3. Chaque vuln CRITICAL/HIGH affiche :
   - Code AVANT/APRÈS côte à côte
   - Cause racine
   - Solution détaillée
   - Test case
   - Références OWASP

### PDF — Section "Guide de Remédiation"

```bash
python main.py cli --url http://localhost:5000 --mode security \
  --output audit_report.pdf
```

**Section PDF** : Pages 4+ contiennent :
- En-tête de fix avec sévérité
- Cause racine
- Code affecté (surligné en rouge)
- Code corrigé (surligné en vert)
- Explication complète
- Test case à appliquer
- Références OWASP

## Structure des données FIX

Chaque fix générée contient :

```json
{
  "fix_id": "FIX-A01-001",
  "vulnerability_type": "Broken Access Control",
  "severity": "CRITICAL",
  "endpoint": "/admin",
  "root_cause": "Pas de vérification de rôle utilisateur",
  "affected_code": "Code vulnérable...",
  "fixed_code": "Code corrigé...",
  "explanation": "Description du problème et de la solution",
  "test_case": "Comment tester que la vuln est corrigée",
  "references": ["OWASP A01:2021", "Flask Security Best Practices"]
}
```

## Flux complet : CLI

```
1. Audit génère vulnérabilités (détection)
   └─ Génère ~20 vulns

2. FixAdvisor appelle Gemini (remédiation)
   └─ Génère fixes pour les vulns CRITICAL/HIGH
   └─ Max 10 fixes (configurable)

3. Affichage interactif (CLI/Rich)
   └─ Guide de Remédiation avec code
   └─ Code AVANT/APRÈS côte à côte
   └─ Test cases + références

4. Sauvegarde rapport (PDF/HTML/JSON/TXT)
   └─ Inclut section "Guide de Remédiation"
```

## Flux complet : Web UI

```
1. Utilisateur configure URL + description
   
2. Clic "GÉNÉRER & EXÉCUTER"
   
3. Audit en temps réel (SSE)
   └─ Vulnérabilités détectées
   
4. Après audit → Génération automatique des fixes
   
5. Onglet "Fixes" se remplit
   └─ Affiche top 3 fixes
   └─ Code AVANT/APRÈS interactif
   └─ Test case + références
```

## Exemples de fixes générées

### 1. SQL Injection → Paramétrage

**Endpoint** : `/search?q=...`

**AVANT (Vulnérable)**
```python
@app.route('/search')
def search():
    q = request.args.get('q')
    users = db.execute(f"SELECT * FROM users WHERE name = '{q}'")  # ❌ SQL Injection!
    return jsonify(users)
```

**APRÈS (Corrigé)**
```python
@app.route('/search')
def search():
    q = request.args.get('q')
    users = db.execute("SELECT * FROM users WHERE name = ?", (q,))  # ✅ Paramétré
    return jsonify(users)
```

**Test** : `GET /search?q='; DROP TABLE users;--` → Doit retourner "0 résultats", pas erreur SQL

---

### 2. Authentification manquante → JWT

**Endpoint** : `/api/users`

**AVANT**
```python
@app.route('/api/users')
def list_users():
    return jsonify(db.query(User).all())  # ❌ Public!
```

**APRÈS**
```python
from functools import wraps
import jwt

def require_auth(f):
    @wraps(f)
    def wrapper():
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        try:
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            request.user_id = payload.get('user_id')
        except:
            return {'error': 'Unauthorized'}, 401
        return f()
    return wrapper

@app.route('/api/users')
@require_auth
def list_users():
    return jsonify(db.query(User).all())  # ✅ Protégé
```

**Test** : `GET /api/users` sans token → `401 Unauthorized`

---

### 3. Rate Limiting manquant

**Endpoint** : `/api/login`

**APRÈS**
```python
from flask_limiter import Limiter

limiter = Limiter(app, key_func=lambda: request.remote_addr)

@app.route('/api/login', methods=['POST'])
@limiter.limit("5 per minute")  # Max 5 tentatives/min
def login():
    # ...
    return jsonify({'token': token})
```

**Test** : 6 requêtes en 1 minute → 6ème retourne `429 Too Many Requests`

## Améliorations v2 (implémentées)

✅ **CLI** : Affichage "Guide de Remédiation" avec code AVANT/APRÈS  
✅ **PDF** : Section complète avec tous les détails (300+ chars par field)  
✅ **Web UI** : Onglet "Fixes" avec code côte à côte  
✅ **Frontend** : Affiche test_case + références OWASP  
✅ **Config** : qa_gemini.yml secttion `fix_advisor`  

## Bonnes pratiques

1. **Toujours tester** la fix avant de la déployer
2. **Valider les test cases** dans l'environnement
3. **Vérifier les dépendances** (JWT, limiter, etc.)
4. **Appliquer par endpoint** (une vulnérabilité = un endpoint)
5. **Commit chaque fix** avec message explicite

## Commandes rapides

```bash
# Audit complet avec fixes → PDF
python main.py cli --url http://localhost:5000 --mode security \
  --output audit_final.pdf

# Audit verbose avec stats
python main.py cli --url http://localhost:5000 --mode security

# Web UI (interactif)
python main.py web --port 7777

# Preset "audit"
python main.py cli --preset audit
```

---

**Mode "Correction Guidée" = Rapport d'audit → Actions concrètes** 🎯
