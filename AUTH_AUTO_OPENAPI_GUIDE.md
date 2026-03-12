# 🔐 Flux d'Authentification Automatique OpenAPI — EKENGUE

## Vue d'ensemble

EKENGUE détecte automatiquement les routes d'authentification dans une spec OpenAPI et exécute le flux complet :
1. **Détection** des routes register/login  
2. **Génération** de credentials valides par Gemini  
3. **Exécution** du flux register → login → extraction JWT  
4. **Injection** du token dans tous les appels suivants  

Aucune configuration requise — tout est automatique ! ✨

---

## Fonctionnement

### ÉTAPE 1 : Détection Auto des Routes d'Auth

La fonction `detect_auth_routes()` analyse la spec OpenAPI et cherche des patterns dans :
- **Paths** : `/auth/register`, `/auth/login`, `/api/auth/signup`, etc.
- **operationId** : `register_user`, `login_user`, `authenticate`, etc.
- **Summary** : "Create account", "User authentication", etc.
- **Tags** : `["auth"]`, `["authentication"]`, etc.

**Patterns détectés :**
```
Register : register, signup, sign-up, create_account, inscription
Login    : login, signin, sign-in, token, authenticate, connexion
Refresh  : refresh, refresh_token, token/refresh
```

### ÉTAPE 2 : Détection des Routes Protégées

La fonction `detect_protected_routes()` cherche les endpoints qui nécessitent une auth (avec `security` dans la spec).

Si routes d'auth ET routes protégées existent → flux automatique déclenché.

### ÉTAPE 3 : Génération des Credentials

Gemini génère des données de test VALIDES selon le schéma exact de l'API :
- **Email** : `ekengue_test_{timestamp}@test.com` (unique par run)
- **Password** : `EkengueTest2026!` (respecte les règles courantes)
- **Other fields** : valeurs réalistes selon le context

**Sans Gemini** : fallback generateur par défaut

### ÉTAPE 4 : Exécution Automatique

```
┌─────────────────────────────────────────┐
│ ÉTAPE 1 : POST /auth/register           │ → HTTP 201
│   Body : { email: "...", password: "..." }
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│ ÉTAPE 2 : POST /auth/login              │ → HTTP 200
│   Body : { email: "...", password: "..." }
│   Response : { access_token: "JWT..." }
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│ ÉTAPE 3 : Injection du JWT              │
│   Authorization: Bearer JWT...
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│ ÉTAPE 4 : Tests des routes protégées    │ ← JWT injécté automatiquement
│   GET /api/profile                      │ → HTTP 200 ✓
│   GET /api/orders                       │ → HTTP 200 ✓
└─────────────────────────────────────────┘
```

### ÉTAPE 5 : Streaming en Temps Réel

Les événements SSE sont streamés au frontend :

```javascript
🔐 Détection auth : routes de login trouvées
🤖 Génération des credentials de test...
📧 Compte de test : ekengue_test_abc123@test.com
🔑 Exécution du flux auth (register → login)...
✓ Auth [register] : POST /auth/register → 201
✓ Auth [login]    : POST /auth/login    → 200
✅ JWT obtenu (eyJhbGc...) — injecté dans tous les appels suivants
◈ Plan OpenAPI: 35 étapes (mode: standard)
✓ [1/35] GET /api/users → 200 ✓
...
```

---

## Utilisation dans l'Interface

### Mode OpenAPI

1. **Entrez l'URL** de votre application  
2. **Cliquez "▶ Générer et Tester"**  
3. **EKENGUE fait le reste automatiquement** 🎯

Pas besoin de :
- ❌ Créer manuellement un compte de test
- ❌ Se connecter et copier le token
- ❌ Ajouter le token dans les headers

Tout est **détecté, généré et injecté automatiquement** ✨

### Exemple Visuel

```
🔐 Détection auth : routes de login trouvées
│
├─ 🤖 Génération des credentials de test...
│  └─ 📧 Compte de test : ekengue_test_xyz789@test.com
│
├─ 🔑 Exécution du flux auth (register → login)...
│  ├─ ✓ Auth [register] : POST /api/v1/auth/register → 201
│  └─ ✓ Auth [login]    : POST /api/v1/auth/login    → 200
│
└─ ✅ JWT obtenu (eyJhbGciOiJIUzI1NiIs...) — injecté
                            ↓
   Tous les appels GET /api/users, POST /api/orders, etc.
   incluent automatiquement : Authorization: Bearer eyJ...
```

---

## Cas Spéciaux

### 1️⃣ Si l'email existe déjà (409 Conflict)

```
✗ Auth [register] : POST /auth/register → 409
✓ Auth [login]    : POST /auth/login    → 200  ← Continue
✅ JWT obtenu — injecté dans tous les appels suivants
```

**Comportement** : Ne bloque pas — tente la connexion même si l'enregistrement échoue.

### 2️⃣ Si login échoue (401 Unauthorized)

```
✗ Auth [login] : POST /auth/login → 401
⚠ Auth échouée : Login échoué : HTTP 401
```

**Comportement** : 
- Les tests continuent SANS token
- Les routes protégées retournent 401 (marquées FAIL)
- Les routes publiques sont testées normalement

### 3️⃣ Pas de routes d'auth détectées

```
🔓 Pas d'auth requise — démarrage direct des tests
```

**Comportement** : Mode traditionnel, aucune authentification.

---

## Format de Réponse Login

EKENGUE cherche automatiquement le token dans les clés courantes :

```json
// ✓ Format standard
{
  "access_token": "eyJhbGc...",
  "token_type": "Bearer",
  "expires_in": 3600
}

// ✓ Variante : clé "token"
{
  "token": "eyJhbGc...",
  "token_type": "Bearer"
}

// ✓ Variante : imbriquée
{
  "data": {
    "access_token": "eyJhbGc..."
  },
  "success": true
}

// ✓ Format JWT
{
  "jwt": "eyJhbGc..."
}

// ✓ Format id_token (OAuth2)
{
  "id_token": "eyJhbGc...",
  "access_token": "..."
}
```

**Algorithme de détection** :
1. Cherche dans les clés racines : `access_token`, `token`, `jwt`, `id_token`, etc.
2. Si absent, explore les objets imbriqués 1 niveau
3. Si toujours absent → erreur claire avec les clés disponibles

---

## Architecture Implémentée

### Fichiers Modifiés

#### 1. `core/openapi_parser.py`
```python
def detect_auth_routes(spec) → dict
  Détecte les routes d'enregistrement et connexion
  
def detect_protected_routes(spec) → list
  Retourne les routes nécessitant authentification
  
def _extract_request_schema(operation, spec) → dict
  Extrait le schéma du body de requête
```

#### 2. `core/gemini_agent.py`
```python
def generate_test_credentials(register_schema, login_schema) → dict
  Génère des credentials valides par Gemini
  Fallback générique si API non configurée
```

#### 3. `core/test_executor.py`
```python
def run_auth_flow(auth_routes, credentials) → dict
  Exécute register → login → extraction JWT
  
def _inject_bearer_token(token) → None
  Injecte le JWT dans les headers par défaut
  
def _build_headers() → dict
  Fusionne les headers de base + JWT injecté
```

#### 4. `interfaces/web_ui.py`
```python
# Route /run/openapi améliorée avec :
- Détection auto auth_routes
- Détection auto protected_routes
- Exécution du flux avant les tests
- Streaming SSE des étapes auth
```

#### 5. `static/js/handlers/executor.js`
```javascript
// Nouveaux handlers SSE :
data.type === 'auth_step'     // Affiche chaque étape register/login
data.type === 'auth_success'  // JWT obtenu avec succès
data.type === 'auth_warning'  // Auth échouée avec avertissement
```

#### 6. `static/js/app.js`
```javascript
window.showAuthBanner(type, message)
  Affiche une bannière verte/orange pour l'auth
```

---

## Tests Disponibles

Fichier : `tests/test_auth_flow_openapi.py`

### Tests Implémentés

```bash
# Détection des routes
test_detect_auth_routes_with_register_and_login()
test_detect_auth_routes_without_auth()
test_detect_auth_routes_with_alternate_names()

# Détection des routes protégées
test_detect_protected_routes()
test_detect_protected_routes_with_global_security()

# Génération credentials
test_generate_default_credentials()
test_generate_credentials_with_extra_fields()

# Token injection
test_inject_bearer_token()
test_build_headers_includes_injected_token()
test_run_auth_flow_missing_login_route()

# Intégration complète
test_full_auth_flow_structure()
```

**Lancer les tests** :
```bash
pytest tests/test_auth_flow_openapi.py -v
```

---

## Exemples de Specs Supportées

### 1. API REST Classique

```yaml
paths:
  /api/v1/auth/register:
    post:
      summary: Create new account
      requestBody:
        content:
          application/json:
            schema:
              properties:
                email: { type: string }
                password: { type: string }
                name: { type: string }
              required: [email, password]
  
  /api/v1/auth/login:
    post:
      summary: User authentication
      requestBody:
        content:
          application/json:
            schema:
              properties:
                email: { type: string }
                password: { type: string }
              required: [email, password]
      responses:
        200:
          content:
            application/json:
              schema:
                properties:
                  access_token: { type: string }
                  token_type: { type: string }
  
  /api/v1/users:
    get:
      security:
        - bearerAuth: []
      responses:
        200:
          content:
            application/json:
              schema:
                type: array
```

### 2. API avec Signup/Signin

```yaml
paths:
  /auth/signup:
    post:
      tags: [auth]
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SignupRequest'
  
  /auth/signin:
    post:
      tags: [auth]
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SigninRequest'
      responses:
        200:
          content:
            application/json:
              schema:
                properties:
                  jwt: { type: string }
```

### 3. API avec Token Refresh

```yaml
paths:
  /auth/token/refresh:
    post:
      summary: Refresh access token
      requestBody:
        content:
          application/json:
            schema:
              properties:
                refresh_token: { type: string }
              required: [refresh_token]
      responses:
        200:
          content:
            application/json:
              schema:
                properties:
                  access_token: { type: string }
```

---

## FAQ

### Q: Et si je n'ai pas Gemini API key?
**A**: Aucun problème ! EKENGUE utilise un générateur par défaut qui crée des credentials valides.

### Q: Peut-on customizer les credentials de test?
**A**: Actuellement non. Mais des données aléatoires uniques sont générées à chaque run (via timestamp).

### Q: Ça marche avec tous les schémas d'auth?
**A**: Supporte Bearer tokens (JWT). OAuth2, SAML, et API Keys sont supportées par `auth_manager`.

### Q: Le token reste injecté entre deux runs?
**A**: Non. Chaque run crée une nouvelle instance TestExecutor avec un nouveau token.

### Q: Que faire si le JWT n'est pas trouvé?
**A**: EKENGUE affiche une erreur listant `clés disponibles` dans la réponse. Vérifiez le schéma OpenAPI.

### Q: Peut-on tester les routes **sans** authentification même si elle existe?
**A**: Oui, utilisez le mode `security` qui teste les 401.

---

## Évolutions Futures

- ✅ Détection automatique des routes d'auth
- ✅ Génération de credentials intelligents
- ✅ Injection transparente du JWT
- ⏳ Support OAuth2 + SAML
- ⏳ Refresh token automatique
- ⏳ Session management
- ⏳ 2FA/MFA support

---

## Conclusion

Le flux d'authentification automatique **élimine le travail manuel** et permet aux testeurs d'accéder immédiatement à l'API sécurisée. 🎯

Tout est **détecté, généré et injecté automatiquement** — focalisez-vous sur les tests, pas sur l'auth ! 🚀
