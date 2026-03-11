# 🔍 Mode OpenAPI — Fonctionnement Complet

## Vue d'Ensemble

Le **Mode OpenAPI** de EKENGUE génère et exécute des tests fonctionnels automatiquement à partir d'une spécification OpenAPI (Swagger).

```
Upload openapi.json/yaml
              ↓
        Parse endpoints
              ↓
    Generate test plan (Gemini)
              ↓
    Execute steps sequentially
              ↓
   Collect & analyze results
              ↓
      Save to history
```

---

## Étape 1: Upload du Fichier OpenAPI

### Détection du Fichier

```javascript
// static/js/app.js
window.openApiFileContent = <file text content>
window.openApiFileName = "openapi.json"
```

Quand tu glisses un fichier `.json`, `.yaml`, ou `.yml`:
- ✓ Stocké globalement en `window.openApiFileContent`
- ✓ Nom sauvegardé pour affichage UI
- ✓ JSON validé côté client (YAML validé serveur)

### Sélection de Fichier vs URL

Dans `static/js/handlers/executor.js`:
```javascript
export async function runOpenAPI() {
  // ...
  if (window.openApiFileContent) {
    await runOpenAPIWithFile(url, key, testMode, enrich);  // ← Fichier LOCAL
    return;
  }
  // ... sinon utilise la route /run/openapi avec EventSource (URL-based)
}
```

**Routing:**
- **Fichier chargé** → `POST /run/openapi/file` (FormData)
- **URL fournie** → `GET /run/openapi` (EventSource)

---

## Étape 2: Parsing de la Spec OpenAPI

### `core/openapi_parser.py`

```python
from core.openapi_parser import OpenAPIParser

parser = OpenAPIParser(base_url="http://localhost:5000")
parser.load_from_file(tmp_file_path)  # Charge le fichier temporaire

info = parser.get_info()
# Retourne: {"title": "...", "version": "1.0", "endpoints_count": 32, ...}

endpoints = parser.list_endpoints()
# Retourne: [
#   {
#     "path": "/api/users",
#     "method": "GET",
#     "summary": "List Users",
#     "required_params": [],
#     "security": False,
#     ...
#   },
#   ...
# ]
```

**OpenAPI 3.0 et Swagger 2.0 supportés**

---

## Étape 3: Génération du Plan de Test

### `core/openapi_parser.generate_test_plan(mode="standard")`

Pour **chaque endpoint** (ex: 32 endpoints), le plan génère ~3-5 étapes:

#### Endpoint GET /api/users

```
Step 1: GET_REQUEST /api/users
  → Exécute la requête
  → Sauvegarde la réponse dans executor._last_response

Step 2: CHECK_STATUS 200
  → Vérifie que le code HTTP est 200
  → Accède à executor._last_response (défini par Step 1)
  → ✗ FAIL si code ≠ 200

Step 3: CHECK_JSON_ARRAY
  → Vérifie que la réponse est un tableau valide
  → Accède à executor._last_json (défini par Step 1)
  → ✗ FAIL si ce n'est pas un tableau
```

### Modes Disponibles

| Mode | Comportement |
|------|-------------|
| **standard** | Happy path: GET, POST, PUT, DELETE + vérifications basiques |
| **thorough** | Standard + TEST avec ID invalide pour vérifier 404 |
| **security** | Thorough + Test sans auth (401), injections SQL |

**Exemple : 32 endpoints × 2-3 étapes/endpoint = ~70-96 étapes**

---

## Étape 4: Enrichissement Gemini (Optionnel)

Si `enrich=true` et clé Gemini fournie:

```python
from core.gemini_agent import GeminiAgent

agent = GeminiAgent(gemini_api_key)
test_plan = agent.enrich_openapi_plan(test_plan, base_url)
```

G emini améliore le plan:
- ✓ Ajoute des cas d'erreur réalistes
- ✓ Détecte les patterns d'authentification
- ✓ Génère des payloads de test intelligents

---

## Étape 5: Exécution Séquentielle

### `core/test_executor.py`

```python
executor = TestExecutor(base_url="http://localhost:5000")

for step_def in steps:
    result_obj = executor._execute_step(step_def)
    # → Appelle _dispatch_action
    # → Sélectionne le bon handler
    # → Maintient executor._last_response entre étapes
```

### État Partagé Entre Étapes

```
Step 1: GET /api/users
  executor._last_response = Response(status=200, body=[...])
  executor._last_json = [...]

Step 2: CHECK_STATUS 200
  → Accède à executor._last_response (du Step 1)
  → Comparaison: 200 == 200 ✓ PASS
```

**⚠️ Critique:** Chaque étape CHECK_* repose sur la réponse de l'étape précédente!

---

## Étape 6: Actions Supportées

| Action | Description | Require Prior Response |
|--------|--------|-------|
| `GET_REQUEST` | Exécute GET | Non |
| `POST_REQUEST` | Exécute POST avec body | Non |
| `PUT_REQUEST` | Exécute PUT | Non |
| `DELETE_REQUEST` | Exécute DELETE | Non |
| **CHECK_STATUS** | Vérifie code HTTP | **Oui** |
| **CHECK_CONTENT** | Cherche texte dans réponse | **Oui** |
| **CHECK_JSON_KEY** | Vérifie clé JSON | **Oui** |
| **CHECK_JSON_KEYS** | Vérifie clés requises | **Oui** |
| **CHECK_JSON_ARRAY** | Vérifie si tableau | **Oui** |
| **CHECK_CONTENT_TYPE** | Vérifie Content-Type header | **Oui** |
| **CHECK_HEADER** | Vérifie header spécifique | **Oui** |
| **CHECK_REDIRECT** | Vérifie redirection 301/302 | **Oui** |
| **ASSERT_NOT_CONTAINS** | Vérifie texte absent | **Oui** |
| **LOAD_TEST** | Test de charge (concurrent) | Non |

---

## Flux SSE (Server-Sent Events)

La backend envoie des événements au frontend:

```javascript
// Les événements reçus par executor.js

{type: "status", message: "Chargement du fichier..."}
{type: "spec_info", info: {title: "...", endpoints_count: 32}}
{type: "plan", total: 70}
{type: "step", result: {step: 1, status: "PASS", message: "GET /api/users → 200"}}
{type: "step", result: {step: 2, status: "FAIL", message: "Code HTTP 404 ≠ 200 attendu"}}
...
{type: "done", summary: {passed: 50, failed: 20, total: 70}}
```

---

## Format du Plan Généré

```json
{
  "scenario_title": "Tests API — Commercial Calls Manager v1.0.0 (32 endpoints)",
  "source": "openapi",
  "spec_info": {
    "title": "Commercial Calls Manager",
    "version": "1.0.0",
    "endpoints_count": 32,
    "spec_version": "3.0"
  },
  "mode": "standard",
  "steps": [
    {
      "step": 1,
      "action": "POST_REQUEST",
      "endpoint": "/api/v1/login",
      "description": "POST /api/v1/login — Login",
      "body": {
        "username": "test",
        "password": "password123"
      }
    },
    {
      "step": 2,
      "action": "CHECK_STATUS",
      "expected_status": 200,
      "description": "Vérifier HTTP 200"
    },
    {
      "step": 3,
      "action": "GET_REQUEST",
      "endpoint": "/api/v1/users",
      "description": "GET /api/v1/users — List Users"
    },
    ...
  ]
}
```

---

## Analyse des Résultats

```
✓ [1/70] POST /api/login → 404
  └─ Requête exécutée, code reçu

✗ [2/70] Vérifier HTTP 200 → Code HTTP 404 ≠ 200 attendu
  └─ Vérification échouée (CHECK_STATUS)

✗ [7/70] Vérifier que la réponse est un tableau → CHECK_JSON_ARRAY (avant fix)
  └─ Action non supportée

⚠️ [15/70] Aucune requête précédente à vérifier
  └─ executor._last_response est None (bug potentiel d'ordre)
```

---

## Problèmes Courants Après Upload

### 1. Erreurs 404 Partout

✓ **Ceci est NORMAL** si l'API cible n'existe pas ou n'a pas l'endpoint.

```log
POST /api/v1/login → 404        ← L'endpoint n'existe pas
CHECK_STATUS 200 → FAIL         ← Attendu 200, obtenu 404
```

**Solution:**
- S'assurer que l'API cible expose ces endpoints
- Utiliser une spec OpenAPI compatible avec l'API cible

---

### 2. "Aucune requête précédente à vérifier"

**Cause:** CHECK_* sans REQUEST avant, ou bug d'ordre des étapes.

**Vérification:**
- S'assurer que le plan a REQUEST → CHECK_* en séquence
- Vérifier que l'enrichissement Gemini ne désordonne pas les étapes

---

### 3. "Action inconnue 'CHECK_JSON_ARRAY'"

✓ **FIXÉ** dans cette session. Le TestExecutor supporte maintenant:
- CHECK_JSON_ARRAY
- CHECK_JSON_KEYS
- CHECK_CONTENT_TYPE

---

## Architecture Résumée

```
┌─────────────────────────────────────────────────────────┐
│ Frontend (JS)                                           │
│ ├─ Drop zone: Glisser fichier                          │
│ ├─ runOpenAPI(): Détecte window.openApiFileContent     │
│ └─ SSE handler: Affiche les étapes en temps réel       │
└─────────────────────────────────────────────────────────┘
                            │
                   POST /run/openapi/file
                            │
┌─────────────────────────────────────────────────────────┐
│ Backend (Flask) — interfaces/web_ui.py                  │
├─ Reçoit spec_file multipart/form-data                  │
├─ Crée tempfile                                          │
├─ Charge spec via OpenAPIParser                          │
├─ Génère plan via openapi_parser.generate_test_plan()   │
├─ Enrichit plan via GeminiAgent (optionnel)             │
└─ Envoie SSE stream                                      │
                            │
                       Exécution
                            │
┌─────────────────────────────────────────────────────────┐
│ TestExecutor (core/test_executor.py)                    │
├─ Boucle: for step in steps                             │
├─ Dispatch chaque action au handler                      │
├─ Maintient _last_response entre étapes                 │
├─ Envoie résultats SSE                                  │
└─ Sauvegarde en HistoryDB                               │
└─────────────────────────────────────────────────────────┘
```

---

## Tests Manuels Recommandés

1. **Upload spec JSON valide** → Vérifie parsing
2. **Upload spec YAML valide** → Vérifie multi-format
3. **Selectionner mode "security"** → Teste les cas d'erreur enrichis
4. **Désactiver enrich** vs **Activer enrich** → Compare les plans
5. **Tester contre une vraie API** → Vs localhost sans endpoints

