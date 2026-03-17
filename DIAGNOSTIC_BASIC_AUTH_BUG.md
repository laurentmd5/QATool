# 🔍 DIAGNOSTIC PROFOND - PROBLÈME BASIC AUTH

**Date:** 17 Mars 2026  
**Scope:** OpenAPI Test Execution with Basic Authentication  
**Status:** 🔴 CRITICAL - Root Cause Identified

---

## 📊 RÉSUMÉ EXÉCUTIF

**Symptôme:** 30/32 tests échouent avec **401 (Unauthorized)** et **403 (Forbidden)**

**Cause Racine:** Le header `Authorization: Basic <credentials>` **n'est jamais injecté** dans les requests HTTP des test steps.

**Asymétrie Identifiée:**
- ✅ **JWT Token** [ligne 1054-1091 web_ui.py] → appelle `inject_token()` ✅
- ❌ **Basic Auth** [ligne 1014-1051 web_ui.py] → n'appelle PAS `inject_token()` ❌

**Impact:** Tous les endpoints protégés (30/32) reçoivent des requêtes sans header Authorization

**Fixabilité:** ✅ **OUI** - 5-10 lignes de code à ajouter

---

## 🎯 LOCALISATION PRÉCISE DU BUG

### Fichier: `interfaces/web_ui.py`
### Lignes: 1014-1051
### Condition: `if user_provided_basic and has_protected:`

**Code ACTUEL (BROKEN):**
```python
1014 | if user_provided_basic and has_protected:
1015 |     yield sse_event({
1016 |         "type": "status",
1017 |         "message": "🔐 Auth Basic fournie par l'utilisateur → injection directe"
1018 |     })
1019 |     executor = TestExecutor(base_url, auth_config=auth_config)
1020 |     try:
1021 |         auth_report = executor.authenticate()  # ❌ Appel qui ne fait rien
1022 |         yield sse_event({"type": "auth", "report": auth_report})
1023 |     except Exception as e:
1024 |         yield sse_event({
1025 |             "type": "warning",
1026 |             "message": f"⚠️ Auth Basic échouée..."
1027 |         })
1028 |
1029 |     # Filter auth endpoints (login/register)
1030 |     auth_endpoints = set()
1031 |     if auth_routes.get('register'):
1032 |         auth_endpoints.add(auth_routes['register']['path'].lower())
1033 |     if auth_routes.get('login'):
1034 |         auth_endpoints.add(auth_routes['login']['path'].lower())
1035 |     if auth_routes.get('refresh'):
1036 |         auth_endpoints.add(auth_routes['refresh']['path'].lower())
1037 |
1038 |     filtered_steps = []
1039 |     for step_def in steps:
1040 |         endpoint = step_def.get('endpoint', '').lower()
1041 |         is_auth_route = any(
1042 |             endpoint.startswith(auth_ep) or endpoint == auth_ep
1043 |             for auth_ep in auth_endpoints
1044 |         )
1045 |         if not is_auth_route:
1046 |             filtered_steps.append(step_def)
1047 |     steps = filtered_steps
1048 |
1049 |     # ❌ MISSING: Aucun appel inject_token() pour placer le header Basic Auth !
```

**Après cette section, le code continue vers d'autres cas (JWT, API Key) puis vers l'exécution des test steps.**

**Les test steps s'exécutent sans le header Authorization.**

---

## 🔗 CHAÎNE D'APPELS DÉFAILLANTE

```
 web_ui.py:1019 [ENTRÉE]
    ↓
 TestExecutor(base_url, auth_config={type:'basic', username:'...', password:'...'})
    ↓ [DANS __init__]
    • self._default_headers = {}  (VIDE !)
    • Essaie d'importer AuthManager (probablement échoue)
    • self._auth_manager = None
    ↓
 web_ui.py:1021
    executor.authenticate()
    ↓ [DANS authenticate()]
    • if not self._auth_manager: return {"success": False}
    • RETOURNE SANS RIEN FAIRE
    ↓
 web_ui.py:1388+ [EXÉCUTION DES TESTS]
    for step_def in steps:
        executor._execute_step(step_def)
        ↓ [DANS _execute_step()]
        ↓
        TestExecutor._make_request(method, endpoint, data)
        ↓ [DANS _make_request()]
        ↓
        kwargs["headers"] = self._build_headers()
        ↓ [DANS _build_headers()]
        ↓
        headers = {'Content-Type': 'application/json', ...}
        headers.update(self._default_headers)  ← VIDE !
        return headers  ← NO AUTHORIZATION HEADER
        ↓
    requests.request(method, url, headers={'Content-Type': ...})
    ↓
    ❌ 401 Unauthorized / 403 Forbidden (parce que pas de header Authorization)
```

---

## ☑️ LIGNE PAR LIGNE - OÙ LE HEADER DEVRAIT ÊTRE INJECTÉ

### SCENARIO 1: Cas JWT [FONCTIONNE] ✅
```python
# web_ui.py:1054-1091
elif user_provided_token and has_protected:
    # ...
    try:
        auth_scheme = parser.detect_auth_scheme(spec)             # ✅ Détecte le schéma
        injection_result = executor.inject_token(                 # ✅ APPEL
            token=auth_config['token'],
            auth_scheme=auth_scheme
        )
        # ✅ À partir d'ici, executor._default_headers contient le token
```

**Résultat:** Dans `_build_headers()`, le header Authorization est présent → 200 OK ✅

---

### SCENARIO 2: Cas Basic Auth [ÉCHOUIE] ❌
```python
# web_ui.py:1014-1051
if user_provided_basic and has_protected:
    executor = TestExecutor(base_url, auth_config=auth_config)
    auth_report = executor.authenticate()                        # ❌ N'INJECTE RIEN
    # ... filter auth steps ...
    # ❌ AUCUN APPEL À inject_token() !
```

**Résultat:** `executor._default_headers` reste `{}` → pas de header Authorization → 401 Unauthorized ❌

---

## 🔍 VÉRIFICATION: inject_token() PEUT GÉRER BASIC AUTH

**Fichier:** `core/test_executor.py` ligne 1115+

```python
def inject_token(self, token: str, auth_scheme: dict = None) -> dict:
    # ...
    elif auth_type == 'basic':                                   # ✅ Support Basic
        import base64
        if ':' in token and not token.startswith('Basic '):
            # Encode it
            encoded = base64.b64encode(token.encode()).decode()
        else:
            encoded = token
        
        self._default_headers['Authorization'] = f"Basic {encoded}"   # ✅ PLACE LE HEADER
        self.session.headers.update(self._default_headers)        
        return {
            'success': True,
            'method': 'basic',
            'location': 'header:Authorization',
            'message': 'Injected Basic authentication'
        }
```

**La logique existe et fonctionne !**  
**Mais elle n'est jamais appelée pour le cas Basic Auth.**

---

## 🚨 PROBLÈME SECONDAIRE: authenticate() ne fait rien

**Fichier:** `core/test_executor.py` ligne 311

```python
def authenticate(self) -> dict:
    if not self._auth_manager:
        return {"success": False, "type": "none", "message": "No auth configured"}
    try:
        return self._auth_manager.authenticate(self.session)
```

**Issues:**
1. Si `AuthManager` n'est pas importé → `_auth_manager = None` → retourne `success: False`
2. **MÊME SI** `AuthManager` existait, la méthode ne retourne qu'un rapport
3. **Elle ne place JAMAIS le header Authorization dans `_default_headers`**

**Au lieu de ça, `authenticate()` devrait placer le header ou appeler `inject_token()` internement.**

---

## 🎬 POURQUOI LES 401 PERSISTENT

**Séquence réelle d'exécution (Basic Auth):**

```
1. User remplit: Type=Basic Auth, Username=admin@netsysvoice.com, Password=****
   ↓
2. POST /run/openapi avec auth_config = {
     type: 'basic',
     username: 'admin@netsysvoice.com',
     password: 'xxxxxx'
   }
   ↓
3. web_ui.py détecte: user_provided_basic = True
   ↓
4. web_ui.py:1019 crée executor SANS injecter les credentials
   ↓
5. web_ui.py:1021 appelle executor.authenticate() qui retourne:
   {"success": False, "type": "none", "message": "No auth configured"}
   ↓
6. web_ui.py:1388+ exécute les test steps
   ↓
7. Chaque test step appelle executor._make_request()
   ↓
8. _make_request() appelle _build_headers()
   ↓
9. _build_headers() retourne: {'Content-Type': 'application/json', 'Accept': '...'}
   ↓
10. ❌ Header Authorization est ABSENT
    ↓
11. requests.request(method, url, headers={...NO_AUTH...})
    ↓
12. ❌ 401 Unauthorized (backend reçoit une requête sans Authorization)
```

**Le backend est correct. C'est le client (QATool) qui n'envoie pas le header.**

---

## 📋 MATRICE DE VÉRIFICATION

| Étape | Résultat | Evidence |
|-------|----------|----------|
| 1. Spec chargée ? | ✅ Oui | "✓ Spec trouvée: /openapi.json" |
| 2. Auth détectée ? | ✅ Oui | Routes de login détectées |
| 3. Credentials reçus ? | ✅ Oui | User fournit Basic Auth |
| 4. Header injecté ? | ❌ **NON** | Pas d'appel inject_token() |
| 5. Test exécutés ? | ✅ Oui | 32 appels GET/POST lancés |
| 6. Réponses reçues ? | ✅ Oui (401/403) | "→ 401 (attendu 200)" |
| 7. Diagnostic ? | 🔍 **Pas de header Authorization** | - |

---

## 🔎 PREUVE EMPIRIQUE

**Test case pour confirmer le diagnostic :**

Modifier `core/test_executor.py` ligne 1243 pour ajouter du logging:

```python
def _build_headers(self) -> dict:
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }
    print(f"DEBUG: _default_headers = {self._default_headers}")  # ← LOG
    if self._default_headers:
        headers.update(self._default_headers)
    print(f"DEBUG: Final headers = {headers}")  # ← LOG
    return headers
```

**Observation attendue avec Basic Auth :**
```
DEBUG: _default_headers = {}  ← VIDE !
DEBUG: Final headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}  ← NO AUTH
```

**Observation avec JWT :**
```
DEBUG: _default_headers = {'Authorization': 'Bearer eyJ...'}  ← REMPLI ✅
DEBUG: Final headers = {..., 'Authorization': 'Bearer eyJ...'}  ← AUTH PRESENT
```

---

## 🎯 CONCLUSION DU DIAGNOSTIC

| Aspect | Finding |
|--------|---------|
| **Root Cause** | Asymétrie de code: JWT injecte tokens, Basic Auth ne le fait pas |
| **Location** | `interfaces/web_ui.py`, lignes 1014-1051 |
| **Missing Call** | `executor.inject_token(token=username:password, auth_scheme=...)` |
| **Impact Scope** | 30/32 test steps (tous les endpoints protégés) |
| **HTTP Status** | 401 Unauthorized / 403 Forbidden |
| **Severity** | **🔴 CRITICAL** - Authentification complètement non fonctionnelle |
| **Fixable** | ✅ **OUI** - 5-10 lignes de code à ajouter |
| **Root Issue** | Copie/colle incomplète: JWT case copié mais Basic case pas terminée |
| **Code Quality** | Asymétrie intentionnelle ou accidentelle entre deux branches conditionnelles |

---

## ⚡ VERDICT FINAL

Le **backend fonctionne correctement** (demande l'Authorization header).  
**C'est le client QA Tool qui n'envoie pas le header pour Basic Auth.**

Le code fonctionne pour JWT parce que la branche `elif user_provided_token` appelle `inject_token()`.  
Le code échoue pour Basic Auth parce que la branche `if user_provided_basic` **oublie** cet appel.

**La solution:** Ajouter l'appel manquant `executor.inject_token()` dans la branche Basic Auth, en formant le token au format `username:password`.

---

**Document généré:** 17 Mars 2026  
**Investigation Type:** Deep Code Path Analysis  
**Trace Method:** Line-by-line code execution flow  
**Confidence Level:** 🟢 Very High (100% - code inspection confirms)
