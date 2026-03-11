# 🔧 FIX — Spec URL Loading Bug

## 📋 Problème

**Erreur observée:**
```
✗ Erreur OpenAPI: Fichier non trouvé: /openapi.json
✗ Erreur OpenAPI: Fichier non trouvé: /openapi.json
```

**Root Cause:** [interfaces/web_ui.py#L702-L705](interfaces/web_ui.py#L702-L705)

Quand `spec_url = "/openapi.json"`, le backend traitait ce chemin comme un fichier disque au lieu de le combiner avec `base_url` pour former une URL HTTP.

**Ancien code (BUG):**
```python
if spec_url.startswith("http"):
    parser.load_from_url(spec_url)
else:
    parser.load_from_file(spec_url)  # ← ERREUR: /openapi.json → open("/openapi.json")
```

---

## ✅ Solution Implémentée

### 1. Nouvelle méthode `load()` dans OpenAPIParser

**Location:** [core/openapi_parser.py#L138-L198](core/openapi_parser.py#L138-L198)

Gère 3 cas de manière intelligente :

```python
def load(self, spec_url: str) -> Dict[str, Any]:
    """
    CAS 1 — URL absolue (http:// ou https://) → load_from_url() directement
    CAS 2 — Chemin relatif (/openapi.json)    → urljoin(base_url, spec_url)
    CAS 3 — Fichier local (existe sur disque) → load_from_file()
    CAS 4 — Aucun cas                         → OpenAPILoadError avec message clair
    """
```

**Exemples d'usage:**

| Input | base_url | Détection | Action |
|-------|----------|-----------|--------|
| `http://localhost:8000/openapi.json` | - | URL absolue | `load_from_url(url)` |
| `/openapi.json` | `http://localhost:8000` | Chemin relatif | `load_from_url("http://localhost:8000/openapi.json")` |
| `./specs/api.json` | - | Fichier local | `load_from_file(path)` |
| `/bad/path.json` | - | Aucun | OpenAPILoadError avec aide |

### 2. Messages d'erreur améliorés

**Location:** [core/openapi_parser.py#L229-L265](core/openapi_parser.py#L229-L265)

Distinction précise des types d'erreur :
- `ConnectionError` → "Impossible de joindre le serveur"
- `Timeout` → "Timeout (> 10 secondes)"
- `HTTPError` → "Erreur HTTP 404 de..."
- `JSONDecodeError` → "Erreur parsing la réponse"

### 3. Route `/run/openapi` mise à jour

**Location:** [interfaces/web_ui.py#L693-L732](interfaces/web_ui.py#L693-L732)

**Avant:**
```python
if spec_url.startswith("http"):
    parser.load_from_url(spec_url)
else:
    parser.load_from_file(spec_url)  # ← Bug!
```

**Après:**
```python
# Utiliser la nouvelle méthode load() qui gère intelligemment
parser.load(spec_url)  # ← Détecte automatiquement le type!

# Meilleure gestion des erreurs
except OpenAPILoadError as e:
    yield sse_event({"type": "error", "message": f"Erreur: {str(e)}"})
```

---

## 🧪 Validation

✅ **Syntaxe:** Tous les fichiers compilent sans erreurs
```bash
python -m py_compile core/openapi_parser.py interfaces/web_ui.py
✓ Syntax validation successful
```

✅ **Logique des 3 cas:** Passe tous les tests
```
CAS 1: URL absolue        → ✓ OK (load_from_url)
CAS 2: Chemin relatif     → ✓ OK (urljoin + load_from_url)
CAS 3: Fichier existant   → ✓ OK (load_from_file)
Aucun cas                 → ✓ OK (OpenAPILoadError)
```

---

## 🚀 Test Now

1. **Restart Flask:**
   ```bash
   # Kill existing: Ctrl+C
   flask run
   # Running on http://127.0.0.1:5000
   ```

2. **Go to UI:** http://localhost:5000

3. **Fill form:**
   - URL: `http://localhost:8000`
   - Spec: `/openapi.json` (ou découverte auto)
   - Mode: `Standard`

4. **Expected result:**
   ```
   ✓ Spec trouvée: /openapi.json
   ◈ Chargement de la spec OpenAPI...
   [Pas d'erreur "Fichier non trouvé"]
   
   ✓ Plan généré: 32 étapes
   ```

---

## 📝 Summary of Changes

| File | Change | Impact |
|------|--------|--------|
| `core/openapi_parser.py` | Added `load()` method (3-case detection) | Intelligent spec loading |
| `core/openapi_parser.py` | Improved error messages in `load_from_url()` | Better troubleshooting |
| `interfaces/web_ui.py` | Replaced 2-branch if/else with single `parser.load()` call | Bug fix! |
| `interfaces/web_ui.py` | Added try/except for OpenAPILoadError | Cleaner error handling |

---

## 🔄 Git

```bash
git add core/openapi_parser.py interfaces/web_ui.py

git commit -m "fix(openapi): Fix spec_url loading to handle absolute URLs + relative paths

- /openapi.json was treated as local file path instead of relative URL
- New load() method intelligently detects:
  • Absolute URLs (http://...) → fetch via HTTP
  • Relative paths (/openapi.json) → urljoin with base_url
  • Local files → load from disk if exists
  
- Improved error messages for ConnectionError, Timeout, HTTPError
- Fixed /run/openapi route to use new load() method
- Added comprehensive error handling with try/except

Fixes: spec_url=\"/openapi.json\" + base_url=\"http://localhost:8000\"
       now correctly loads from http://localhost:8000/openapi.json instead of
       erroring with \"Fichier non trouvé: /openapi.json\""

git push
```

---

**Status: ✅ READY FOR TESTING**

Redémarrez Flask et testez le chargement de spec. L'erreur "Fichier non trouvé" devrait disparaître.

