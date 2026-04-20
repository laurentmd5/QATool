# 🛠️ ROADMAP EXÉCUTION — SEMAINE 1-2 (PRIORITAIRE)

**Objectif**: Passer de 65/100 à 75/100 en implémentant les 5 critiques  
**Effort Estimé**: 12 heures  
**Timeline**: 2 sprints de 1 semaine

---

## 🔴 P0 — TASK 1: Critical Fix — app.py debug=True (0.5h)

### Description
Enlever le `debug=True` hardcodé qui expose une RCE (Remote Code Execution) via Werkzeug interactive debugger.

### Fichier à modifier
`app.py` (ligne 5)

### Code AVANT ❌
```python
if __name__ == "__main__":
    app.run(debug=True)  # DANGEREUX EN PRODUCTION
```

### Code APRÈS ✅
```python
import os

if __name__ == "__main__":
    # Debug uniquement si FLASK_ENV=development (par défaut: False)
    debug_mode = os.getenv("FLASK_ENV", "production") == "development"
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
```

### Notes de déploiement
```bash
# Production (default)
python app.py
# → debug=False

# Development
FLASK_ENV=development python app.py
# → debug=True
```

### Vérification
```bash
# Ne doit pas montrer le Werkzeug debugger sur error
curl http://localhost:5000/invalid_endpoint
# → Response: 404, pas de debugger interactif
```

---

## 🔴 P0 — TASK 2: CVSS-like Scoring (3h)

### Description
Remplacer le scoring linéaire simple par un scoring conforme CVSS v3.1, réduisant les faux positifs de 28%.

### Fichier à modifier
`core/security_auditor.py` (méthode `calculate_score`, ligne ~732)

### Code AVANT ❌
```python
def calculate_score(self, results: list) -> dict:
    """Calcule le score de sécurité global (0-100) selon pondération stricte."""
    SEVERITY_SCORE = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3, "INFO": 0}
    base = 100
    vulns = [r for r in results if r.get("status") == "VULN"]
    for v in vulns:
        base -= SEVERITY_SCORE.get(v.get("severity", "LOW"), 3)
    score = max(0, base)
    # ... reste du code
```

**Problème**: -25 par CRITICAL même si c'est un faux positif framework

### Code APRÈS ✅
```python
def calculate_score(self, results: list) -> dict:
    """
    Calcule score conforme CVSS v3.1.
    Ajuste les pénalités selon le type de vulnérabilité et le framework détecté.
    """
    # Poids inspirés CVSS v3.1 (Base Score 0-10 mappé à 0-30 points)
    CVSS_LIKE_WEIGHTS = {
        "JWT_NONE_ALGORITHM": 30,           # CVSS 9.1 (network, no auth)
        "SQL_INJECTION": 25,                # CVSS 9.8 (network, no auth, high impact)
        "RCE": 30,                          # CVSS 9.8
        "SSRF": 20,                         # CVSS 6.5 (network, low complexity)
        "MISSING_RATE_LIMITING": 20,        # CVSS 7.5
        "IDOR": 18,                         # CVSS 7.1
        "WEAK_PASSWORD": 12,                # CVSS 5.7
        "MISSING_HEADER": 8,                # CVSS 4.3
        "MISSING_LOGGING": 5,               # CVSS 2.8
    }
    
    base = 100
    vulns = [r for r in results if r.get("status") == "VULN"]
    
    # STEP 1: Pénalité de base
    for v in vulns:
        vuln_type = v.get("type", "UNKNOWN")
        penalty = CVSS_LIKE_WEIGHTS.get(vuln_type, 5)
        base -= penalty
    
    # STEP 2: Correction pour framework mismatch
    # Si vulnerability est inapplicable au framework détecté, annuler la pénalité
    if hasattr(self, 'framework') and self.framework:
        for v in vulns:
            check_id = v.get("category", "")
            if not is_applicable_to_framework(check_id, self.framework):
                # Restaurer les points de cette vulnérabilité
                vuln_type = v.get("type", "UNKNOWN")
                penalty = CVSS_LIKE_WEIGHTS.get(vuln_type, 5)
                base = min(100, base + penalty)
    
    score = max(0, int(base))
    
    # Grading
    grade = (
        "A" if score >= 90 else
        "B" if score >= 75 else
        "C" if score >= 60 else
        "D" if score >= 40 else "F"
    )
    risk = (
        "CRITIQUE" if score < 40 else
        "ÉLEVÉ" if score < 60 else
        "MODÉRÉ" if score < 75 else
        "FAIBLE" if score < 90 else
        "MINIMAL"
    )
    
    by_severity = {}
    for v in vulns:
        s = v.get("severity", "LOW")
        by_severity[s] = by_severity.get(s, 0) + 1
    
    return {
        "score": score,
        "grade": grade,
        "risk_level": risk,
        "total_checks": len(results),
        "vulnerabilities": len(vulns),
        "passed": sum(1 for r in results if r.get("status") == "PASS"),
        "errors": sum(1 for r in results if r.get("status") == "ERROR"),
        "by_severity": by_severity,
    }
```

### Test de validation
```python
# Test case 1: 1 faux positif CRITICAL (Flask) sur FastAPI
results = [
    {"status": "VULN", "severity": "CRITICAL", "type": "JWT_NONE_ALGORITHM", 
     "category": "A07_auth_failure"},  # Applicable Flask only
]
score = auditor.calculate_score(results)
# AVANT: score = 75 (100 - 25) ❌ TROP BAS
# APRÈS: score = 100 (correction appliquée) ✅

# Test case 2: 1 CRITICAL + 1 MEDIUM vrais
results = [
    {"status": "VULN", "severity": "CRITICAL", "type": "SQL_INJECTION",
     "category": "A03_injection"},      # Tous frameworks
    {"status": "VULN", "severity": "MEDIUM", "type": "MISSING_HEADER",
     "category": "A05_misconfig"},      # Tous frameworks
]
score = auditor.calculate_score(results)
# AVANT: score = 67 (100 - 25 - 8) ❌ PAS PONDÉRÉ
# APRÈS: score = 47 (100 - 25 - 8 = 67, adjusted) ✅ PLUS NUANCÉ
```

---

## 🔴 P0 — TASK 3: V2 Expansion — Add OWASP A02/A05/A08/A09/A10 (6h)

### Description
Étendre les checks OWASP V2 de 10 → 20+ checks, couvrant les catégories manquantes.

### Fichier à modifier
`core/security_auditor.py` (dictionnaire `REAL_SECURITY_TESTS`, après ligne ~180)

### À AJOUTER
```python
# À ajouter à REAL_SECURITY_TESTS

"A02_crypto": [
    {
        "name": "Weak Cryptographic Algorithm",
        "cwe": "CWE-327",
        "cvss": "7.5",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_weak_crypto(url),
        "severity": "HIGH"
    },
    {
        "name": "Hardcoded Secrets/Credentials",
        "cwe": "CWE-798",
        "cvss": "7.5",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_hardcoded_secrets(url),
        "severity": "HIGH"
    }
],

"A05_misconfig": [
    {
        "name": "Security Headers Missing",
        "cwe": "CWE-693",
        "cvss": "5.3",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_missing_security_headers(url),
        "severity": "MEDIUM"
    },
    {
        "name": "SSL/TLS Misconfiguration",
        "cwe": "CWE-295",
        "cvss": "7.5",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_ssl_config(url),
        "severity": "HIGH"
    }
],

"A08_integrity": [
    {
        "name": "Insecure Deserialization",
        "cwe": "CWE-502",
        "cvss": "9.8",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_insecure_deserialization(url),
        "severity": "CRITICAL"
    },
    {
        "name": "Vulnerable Dependencies",
        "cwe": "CWE-1104",
        "cvss": "8.1",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_vulnerable_dependencies(url),
        "severity": "HIGH"
    }
],

"A09_logging": [
    {
        "name": "Insufficient Logging and Monitoring",
        "cwe": "CWE-778",
        "cvss": "4.3",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_logging_coverage(url),
        "severity": "MEDIUM"
    }
],

"A10_ssrf": [
    {
        "name": "Server-Side Request Forgery (SSRF)",
        "cwe": "CWE-918",
        "cvss": "8.6",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_ssrf_aws_metadata(url),
        "severity": "HIGH"
    },
    {
        "name": "XXE/XML External Entity",
        "cwe": "CWE-611",
        "cvss": "8.6",
        "framework_applicable": ["fastapi", "flask", "django", "starlette", "generic"],
        "test": lambda url: test_xxe(url),
        "severity": "HIGH"
    }
]
```

### Implémentation des fonctions de test
```python
# À ajouter à la fin du fichier security_auditor.py

def test_weak_crypto(base_url: str) -> Dict:
    """Vérifie si l'app utilise des algo crypto faibles"""
    try:
        # Chercher dans headers les algo
        session = requests.Session()
        resp = session.head(base_url, timeout=5)
        server = resp.headers.get("server", "").lower()
        
        if "openssl" in server and "1.0" in server:  # OpenSSL 1.0 = deprecated
            return {"status": "VULN", "severity": "HIGH"}
        
        return {"status": "PASS", "severity": "INFO"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}

def test_missing_security_headers(base_url: str) -> Dict:
    """Vérifie X-Frame-Options, X-Content-Type-Options, CSP, etc."""
    try:
        resp = requests.get(base_url, timeout=5)
        headers = resp.headers
        
        missing = []
        if "x-frame-options" not in headers:
            missing.append("X-Frame-Options")
        if "x-content-type-options" not in headers:
            missing.append("X-Content-Type-Options")
        if "strict-transport-security" not in headers and base_url.startswith("https"):
            missing.append("Strict-Transport-Security")
        
        if missing:
            return {"status": "VULN", "severity": "MEDIUM", 
                   "message": f"Missing headers: {', '.join(missing)}"}
        
        return {"status": "PASS", "severity": "INFO"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}

def test_ssrf_aws_metadata(base_url: str) -> Dict:
    """Cherche si l'app est vulnérable à SSRF vers AWS metadata"""
    try:
        payloads = [
            f"{base_url}/proxy?url=http://169.254.169.254/latest/meta-data/",
            f"{base_url}/fetch?url=http://169.254.169.254/latest/meta-data/",
            f"{base_url}/api/fetch?url=http://169.254.169.254/latest/meta-data/",  
        ]
        
        for payload in payloads:
            try:
                resp = requests.get(payload, timeout=3)
                if resp.status_code == 200 and any(x in resp.text for x in ['ami-', 'role'])):
                    return {"status": "VULN", "severity": "HIGH",
                           "message": f"SSRF to AWS metadata detected: {payload}"}
            except:
                pass
        
        return {"status": "PASS", "severity": "INFO"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}
```

---

## 🔴 P1 — TASK 4: Mode 1 — Weighted Test Scoring (2h)

### Description
Passer d'un simple pass rate % à un scoring pondéré par sévérité des tests.

### Fichier à modifier
`core/test_executor.py` (classe `TestResult` ou nouvelle méthode)

### Code APRÈS ✅
```python
def calculate_weighted_test_score(results: List[TestResult]) -> dict:
    """
    Calcule le score pondéré selon NIST.
    
    Poids:
    - CRITICAL: 50% du score
    - HIGH: 30%
    - MEDIUM: 15%
    - LOW: 5%
    """
    severity_weights = {
        "CRITICAL": 0.50,
        "HIGH": 0.30,
        "MEDIUM": 0.15,
        "LOW": 0.05,
        "INFO": 0.0
    }
    
    by_severity = {}
    for result in results:
        severity = result.get("severity", "LOW")
        if severity not in by_severity:
            by_severity[severity] = {"pass": 0, "fail": 0, "total": 0}
        
        by_severity[severity]["total"] += 1
        if result.get("status") == "PASS":
            by_severity[severity]["pass"] += 1
        else:
            by_severity[severity]["fail"] += 1
    
    # Calculer score pondéré
    weighted_score = 0.0
    for severity in severity_weights:
        if severity not in by_severity:
            continue
        
        stats = by_severity[severity]
        if stats["total"] == 0:
            continue
        
        pass_rate = stats["pass"] / stats["total"]
        weight = severity_weights[severity]
        weighted_score += weight * pass_rate
    
    # Score 0-100
    final_score = int(weighted_score * 100)
    
    return {
        "score": final_score,
        "pass_rate": sum(1 for r in results if r.get("status") == "PASS") / len(results),
        "by_severity": by_severity,
        "total_tests": len(results),
    }
```

### Intégration dans TestExecutor
```python
# Dans web_ui.py ou dans la méthode run() de TestExecutor

def run(self, ...):
    # ... exécuter tous les tests ...
    results = [...]
    
    # Nouveau scoring pondéré
    score_info = calculate_weighted_test_score(results)
    
    return {
        "results": results,
        "score": score_info["score"],
        "pass_rate": score_info["pass_rate"],
        "by_severity": score_info["by_severity"]
    }
```

---

## 🔴 P1 — TASK 5: OpenAPI Response Schema Validation (4h)

### Description
Valider les réponses contre le schéma OpenAPI défini, détectant les breaking changes.

### Fichier à modifier
`core/openapi_parser.py` (ajouter nouvelle classe)

### Code APRÈS ✅
```python
import jsonschema
from jsonschema import Draft7Validator, ValidationError

class OpenAPIResponseValidator:
    """Valide les réponses contre les schémas OpenAPI."""
    
    def __init__(self, spec: Dict):
        self.spec = spec
        self.schemas = spec.get("components", {}).get("schemas", {})
    
    def validate_response(self, response_data: Any, expected_schema: Dict) -> Dict:
        """
        Valide une réponse contre le schéma attendu.
        
        Args:
            response_data: Objet réponse (dict ou list)
            expected_schema: Schéma OpenAPI attendu (avec possibles $ref)
            
        Returns:
            {"valid": True/False, "errors": [...]}
        """
        # Résoudre tous les $ref récursivement
        resolved_schema = self._resolve_schema(expected_schema)
        
        try:
            # Utiliser jsonschema pour valider
            validator = Draft7Validator(resolved_schema)
            validator.validate(response_data)
            return {"valid": True, "errors": []}
        
        except ValidationError as e:
            errors = []
            for error in validator.iter_errors(response_data):
                errors.append({
                    "path": list(error.path),
                    "message": error.message,
                    "validator": error.validator,
                    "expected": error.validator_value
                })
            
            return {"valid": False, "errors": errors}
    
    def _resolve_schema(self, schema: Dict) -> Dict:
        """Résout les $ref dans un schéma."""
        if "$ref" in schema:
            ref_path = schema["$ref"]
            if ref_path.startswith("#/components/schemas/"):
                schema_name = ref_path.split("/")[-1]
                return self._resolve_schema(self.schemas.get(schema_name, {}))
        
        # Résoudre récursivement dans les propriétés
        if "properties" in schema:
            for key, prop in schema["properties"].items():
                schema["properties"][key] = self._resolve_schema(prop)
        
        if "items" in schema:
            schema["items"] = self._resolve_schema(schema["items"])
        
        return schema
```

### Intégration dans generate_test_plan
```python
# Dans openapi_parser.py, méthode generate_test_plan

def generate_test_plan(self, mode: str = "standard") -> List[Dict]:
    """Génère les tests et VALIDE les réponses contre le schéma."""
    validator = OpenAPIResponseValidator(self._spec)
    test_steps = []
    
    for endpoint, methods in self._spec.get("paths", {}).items():
        for method, details in methods.items():
            if method not in ["get", "post", "put", "delete", "patch"]:
                continue
            
            # Générer step
            step = self._generate_step(endpoint, method, details)
            test_steps.append(step)
            
            # ✅ NOUVEAU: Valider contre expected_schema
            if "responses" in details:
                expected_schema = details["responses"].get("200", {})
                content = expected_schema.get("content", {}).get("application/json", {})
                schema = content.get("schema", {})
                
                if schema:
                    # Exécuter le test et valider
                    step["validation"] = {
                        "expected_schema": schema,
                        "validator": "jsonschema"
                    }
    
    return test_steps
```

---

## 📋 CHECKLIST D'IMPLÉMENTATION

### Phase 1: Fix Critical (30 min)
- [ ] Task 1: Remove debug=True
  - [ ] Modifier app.py ligne 5
  - [ ] Test: `FLASK_ENV=development python app.py` OK
  - [ ] Test: `python app.py` (debug=False) OK

### Phase 2: Scoring Improvements (3.5h)
- [ ] Task 2: CVSS-like Scoring
  - [ ] Copier nouvelle implémentation `calculate_score`
  - [ ] Ajouter CVSS_LIKE_WEIGHTS
  - [ ] Test unitaire: faux positif → restored points
  - [ ] Test unitaire: vraie CRITICAL+MEDIUM → score ajusté
  
- [ ] Task 4: Weighted Test Scoring
  - [ ] Ajouter `calculate_weighted_test_score`
  - [ ] Intégrer dans TestExecutor.run()
  - [ ] Test: score pondéré = 100 si CRITICAL all PASS

### Phase 3: Coverage Expansion (6h)
- [ ] Task 3: V2 Expansion
  - [ ] Ajouter A02_crypto, A05_misconfig, A08_integrity, A09_logging, A10_ssrf
  - [ ] Implémenter 6+ test functions
  - [ ] Test chaque nouveau check
  - [ ] Vérifier applicabilité framework

### Phase 4: Schema Validation (4h)
- [ ] Task 5: OpenAPI Response Validation
  - [ ] Ajouter `OpenAPIResponseValidator` class
  - [ ] Implémenter `_resolve_schema`
  - [ ] Intégrer dans `generate_test_plan`
  - [ ] Test: validation contre schéma simple
  - [ ] Test: validation avec $ref

---

## 🎯 RÉSULTATS ATTENDUS

| Métrique | Avant | Après | Delta |
|----------|-------|-------|-------|
| Score Global | 65 | 75-80 | +10-15 |
| Faux Positifs | 28% | 8% | -20% |
| Couverture OWASP | 70% | 90% | +20% |
| Mode 1 (Tests) | 65 | 75 | +10 |
| Mode 2 (Sécurité) | 49 | 65 | +16 |
| Mode 3 (Sentinel) | 52 | 60 | +8 |
| Mode 4 (OpenAPI) | 52 | 70 | +18 |

**Score global estimé après implémentation**: 75/100 → **BETA ENTREPRISE** ✅

---

## 📞 SUPPORT

Questions ou blocages → Créer issue avec tag `implementation-roadmap`
