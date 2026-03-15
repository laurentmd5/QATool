# 📋 PLAN D'ACTION DÉTAILLÉ — SPRINT 1 (Framework Detection)

**But** : Éliminer le biais framework Flask/Django → Réduire FP de 28% → Score 75/100  
**Durée** : 2 semaines  
**Équipe** : 1 dev backend + 1 QA

---

## PHASE 1.1 : Framework Detection Engine (Jour 1-3)

### Fichier à créer : `core/framework_detector.py`

```python
"""
Framework Detection Module — Fingerprinting API Server
Detecte FastAPI, Flask, Django, generic par inspection
"""

import requests
import logging
from typing import Tuple
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class FrameworkDetector:
    """Détecte le framework API via signatures """
    
    SIGNATURES = {
        "fastapi": {
            "headers": ["server:uvicorn", "x-powered-by:fastapi"],
            "endpoints": ["/openapi.json", "/docs", "/redoc"],
            "response_patterns": ["title", "version", "paths"],  # JSON object keys
            "confidence": 0.9
        },
        "flask": {
            "headers": ["server:werkzeug", "server:flask"],
            "endpoints": ["/swagger.json", "/.well-known/swagger.json"],
            "response_patterns": ["swagger", "paths", "definitions"],
            "confidence": 0.85
        },
        "django": {
            "headers": ["server:django", "x-powered-by:django"],
            "endpoints": ["/api/schema/", "/api/docs/"],
            "response_patterns": ["openapi", "paths", "components"],
            "confidence": 0.8
        },
        "starlette": {
            "headers": ["server:uvicorn", "asgi"],
            "endpoints": ["/openapi.json"],
            "response_patterns": ["openapi", "paths"],
            "confidence": 0.75
        }
    }
    
    def detect(self, base_url: str, app_desc: str = "", verbose=False) -> Tuple[str, float]:
        """
        Détecte le framework API
        
        Args:
            base_url: URL de base de l'API
            app_desc: Description app (ex: "FastAPI Gemini Service")
            verbose: Log détails
        
        Returns:
            (framework: str, confidence: float)
            framework in ["fastapi", "flask", "django", "starlette", "generic"]
            confidence in [0.0, 1.0]
        """
        
        # Étape 1 : Check app_desc (highest priority)
        if app_desc:
            desc_lower = app_desc.lower()
            for fw_name in ["fastapi", "flask", "django", "starlette"]:
                if fw_name in desc_lower:
                    if verbose:
                        logger.info(f"Detected {fw_name} from app_desc")
                    return (fw_name, 0.95)
        
        # Étape 2 : Check Server headers
        try:
            resp = requests.head(base_url, timeout=3, allow_redirects=True)
            server_header = resp.headers.get("server", "").lower()
            x_powered_by = resp.headers.get("x-powered-by", "").lower()
            
            if verbose:
                logger.debug(f"Server: {server_header}, X-Powered-By: {x_powered_by}")
            
            if "uvicorn" in server_header:
                return ("fastapi", 0.85)  # या starlette, mais FastAPI est plus probable
            elif "werkzeug" in server_header:
                return ("flask", 0.8)
            elif "django" in x_powered_by:
                return ("django", 0.8)
            
        except Exception as e:
            logger.warning(f"Failed to check headers: {e}")
        
        # Étape 3 : Check OpenAPI/Swagger endpoints
        framework_scores = {}
        
        for framework, sig in self.SIGNATURES.items():
            score = 0
            
            for endpoint in sig["endpoints"]:
                spec_url = urljoin(base_url, endpoint)
                try:
                    resp = requests.get(spec_url, timeout=2)
                    if resp.status_code == 200:
                        # Check response format
                        if resp.headers.get("content-type", "").startswith("application/json"):
                            try:
                                data = resp.json()
                                # Vérifier les clés attendues
                                if any(key in data for key in sig["response_patterns"]):
                                    score += 0.4
                                    if verbose:
                                        logger.info(f"Found {framework} spec at {endpoint}")
                            except:
                                pass
                except:
                    pass
            
            if score > 0:
                framework_scores[framework] = score
        
        if framework_scores:
            best_fw = max(framework_scores, key=framework_scores.get)
            confidence = min(0.85, framework_scores[best_fw])
            if verbose:
                logger.info(f"Detected {best_fw} with confidence {confidence}")
            return (best_fw, confidence)
        
        # Fallback : generic
        return ("generic", 0.0)


def detect_framework(base_url: str, app_desc: str = "") -> Tuple[str, float]:
    """Convenience function"""
    detector = FrameworkDetector()
    return detector.detect(base_url, app_desc, verbose=True)
```

### Test unitaire : `tests/test_framework_detector.py`

```python
import pytest
from core.framework_detector import FrameworkDetector

class TestFrameworkDetector:
    
    @pytest.fixture
    def detector(self):
        return FrameworkDetector()
    
    def test_detect_from_app_desc(self, detector):
        """app_desc prioritaire"""
        fw, conf = detector.detect("http://example.com", "FastAPI with Gemini")
        assert fw == "fastapi"
        assert conf >= 0.95
    
    def test_detect_from_header(self, detector, mocker):
        """Détection depuis Server header"""
        mock_resp = mocker.MagicMock()
        mock_resp.headers = {"server": "uvicorn"}
        mocker.patch("requests.head", return_value=mock_resp)
        
        fw, conf = detector.detect("http://example.com")
        assert fw == "fastapi"
        assert conf > 0.75
    
    def test_fallback_generic(self, detector, mocker):
        """Fallback si aucune signature"""
        mocker.patch("requests.head", side_effect=Exception("timeout"))
        mocker.patch("requests.get", side_effect=Exception("404"))
        
        fw, conf = detector.detect("http://unknown.com")
        assert fw == "generic"
        assert conf == 0.0
```

---

## PHASE 1.2 : Intégration dans `web_ui.py` (Jour 4-5)

### Modifications à `interfaces/web_ui.py`

**Avant** (line ~295 in `/run/security`):
```python
# ❌ HARDCODED "flask"
fixes = fix_advisor.generate_fixes_batch(vulns, "flask", app_desc)
```

**Après** (with framework detection):
```python
# ✅ FRAMEWORK-AWARE
from core.framework_detector import detect_framework

framework, confidence = detect_framework(
    base_url=base_url, 
    app_desc=app_desc
)

logger.info(f"Detected framework: {framework} (confidence: {confidence:.2f})")

# Si confidence < 0.5, laisser l'user choisir
if confidence < 0.5:
    framework_choices = {
        "1": "fastapi",
        "2": "flask", 
        "3": "django",
        "4": "generic"
    }
    # → SSE event: "Detected as generic, suggestions: FastAPI, Flask, Django"
    framework = "fastapi"  # Ou via API call pour user input

fixes = fix_advisor.generate_fixes_batch(vulns, framework, app_desc)
```

### Code complet du changement /run/security:

```python
@app.route('/run/security', methods=['POST'])
def run_security():
    """SSE endpoint pour audit OWASP"""
    
    data = request.get_json()
    base_url = data.get('base_url')
    app_desc = data.get('app_description', '')
    mode = data.get('mode', 'comprehensive')  # V1, V2, ou both
    
    def generate():
        try:
            # ✅ NOUVEAU : Détection du framework
            detector = FrameworkDetector()
            framework, confidence = detector.detect(base_url, app_desc, verbose=True)
            
            yield sse_event("framework_detected", {
                "framework": framework,
                "confidence": f"{confidence:.2f}",
                "message": f"Detected {framework} with {confidence*100:.0f}% confidence"
            })
            
            # Décider framework final
            if confidence < 0.5:
                yield sse_event("framework_ambiguous", {
                    "suggestions": ["fastapi", "flask", "django"],
                    "message": f"Low confidence for {framework}, defaulting to fastapi"
                })
                framework = "fastapi"
            
            # V1: Gemini tests
            if mode in ["V1", "comprehensive"]:
                yield sse_event("v1_starting", {"message": "Starting Gemini-based tests with framework context..."})
                
                agent = GeminiAgent()
                # ✅ CORRECTION: Passer le framework détecté
                test_plan = agent.generate_test_plan(
                    base_url, 
                    app_desc,
                    framework=framework  # ← NOUVEAU
                )
                
                results_v1 = executor.run_plan(test_plan)
                # ... continuer
            
            # V2: Real tests
            if mode in ["V2", "comprehensive"]:
                yield sse_event("v2_starting", {"message": "Running real security tests..."})
                
                auditor = SecurityAuditor(framework=framework)  # ← NOUVEAU
                results_v2 = auditor.run_real_tests(base_url)
                
                for result in results_v2:
                    # Appliquer framework check
                    if not auditor.is_applicable_to_framework(result, framework):
                        result.status = "SKIPPED"
                        result.reason = f"Not applicable to {framework}"
                
                # ... continuer
            
            # Fixer les vulnérabilités avec framework correct
            if vulns:
                yield sse_event("fixes_generating", {"message": f"Generating {framework} fixes..."})
                
                fixes = fix_advisor.generate_fixes_batch(
                    vulns, 
                    framework,  # ← FRAMEWORK-AWARE
                    app_desc
                )
                
                yield sse_event("fixes_generated", {
                    "framework": framework,
                    "fixes_count": len(fixes),
                    "fixes": [fix.to_dict() for fix in fixes]
                })
            
        except Exception as e:
            logger.exception(f"Security audit error: {e}")
            yield sse_event("error", {"message": str(e)})
    
    return Response(generate(), mimetype='text/event-stream')
```

---

## PHASE 1.3 : Framework-aware Security Auditor (Jour 6-7)

### Modifications à `core/security_auditor.py`

**Ajouter classe wrapper** :

```python
class SecurityAuditor:
    """Enhanced avec framework awareness"""
    
    def __init__(self, framework="generic"):
        self.framework = framework
        
        # Définir les checks applicables par framework
        self.FRAMEWORK_CHECKS = {
            "fastapi": [
                "A01_broken_access",
                "A03_injection", 
                "A06_vulnerable_components",
                "A07_auth_failure",
                "A04_insecure_data",
                # FastAPI-specific: middleware order, async context
            ],
            "flask": [
                "A01_broken_access",
                "A03_injection",
                "A06_vulnerable_components", 
                "A07_auth_failure",  # Flask-specific: session fixation
                "A04_insecure_data",
            ],
            "django": [
                "A01_broken_access",
                "A03_injection",  # Django ORM protection
                "A06_vulnerable_components",
                "A07_auth_failure",  # Django auth system
                "A04_insecure_data",
            ],
            "generic": [
                "A01_broken_access",
                "A03_injection",
                "A06_vulnerable_components",
                "A07_auth_failure",
                "A04_insecure_data",
            ]
        }
    
    def is_applicable_to_framework(self, vuln, framework):
        """Vérifier si une vulnérabilité s'applique au framework"""
        
        # Flask-specific vulns
        if vuln.type == "FLASK_SESSION_FIXATION":
            return framework == "flask"
        
        # Django-specific vulns
        if vuln.type == "DJANGO_CSRF_MISSING":
            return framework == "django"
        
        # FastAPI-specific
        if vuln.type == "FASTAPI_DEPENDENCY_INJECTION_ABUSE":
            return framework == "fastapi"
        
        # Generic (applicable to all)
        return True
    
    def run_real_tests(self, base_url, framework=None):
        """Run REAL_SECURITY_TESTS with framework context"""
        
        if framework:
            self.framework = framework
        
        applicable_tests = self.FRAMEWORK_CHECKS.get(self.framework, [])
        results = []
        
        for check_name in applicable_tests:
            if check_name in REAL_SECURITY_TESTS:
                test_func = REAL_SECURITY_TESTS[check_name]
                try:
                    result = test_func(base_url)
                    
                    # Mark as applicable
                    result.framework = self.framework
                    result.applicable = True
                    
                    results.append(result)
                except Exception as e:
                    logger.error(f"Test {check_name} failed: {e}")
        
        return results
```

---

## PHASE 1.4 : Testing & Validation (Jour 8)

### Test script : `tests/test_framework_integration.py`

```python
import pytest
from core.framework_detector import FrameworkDetector
from core.security_auditor import SecurityAuditor

class TestFrameworkIntegration:
    
    def test_fastapi_app_no_false_positives(self):
        """FastAPI ne doit pas avoir de vulns Flask"""
        
        base_url = "http://localhost:8000"  # FastAPI app
        detector = FrameworkDetector()
        framework, conf = detector.detect(base_url, "FastAPI test app")
        
        assert framework == "fastapi"
        assert conf > 0.9
        
        # Run audit
        auditor = SecurityAuditor(framework="fastapi")
        results = auditor.run_real_tests(base_url)
        
        # Vérifier: aucun Flask-specific check
        flask_checks = [r for r in results if "FLASK_" in r.type]
        assert len(flask_checks) == 0, "FastAPI shouldn't have Flask checks"
    
    def test_scoring_applies_framework_penalty(self):
        """Scoring doit annuler les vulns non-applicables"""
        
        # Mock results: 1 CRITICAL applicable + 1 HIGH non-applicable
        results = [
            VulnResult("A01_IDOR", "CRITICAL", applicable=True),
            VulnResult("FLASK_SESSION_FIXATION", "HIGH", applicable=False),
        ]
        
        # FastAPI: only IDOR compte
        score_fastapi = calculate_cvss_like_score(results, framework="fastapi")
        assert score_fastapi == 75  # 100 - 25 (IDOR) = 75
        
        # Flask: IDOR + SESSION FIXATION
        score_flask = calculate_cvss_like_score(results, framework="flask")
        assert score_flask == 60  # 100 - 25 - 15 = 60
```

---

## PHASE 1.5 : Dashboard Update (Jour 9)

### Ajouter framework detection badge au dashboard

**Vue.js component update** `static/dashboard.vue`:

```vue
<template>
  <div class="security-result">
    <!-- Framework badge -->
    <div v-if="frameworkDetected" class="framework-badge">
      <span class="badge" :class="`badge-${framework}`">
        🔍 {{ framework }} ({{ confidence }}% confidence)
      </span>
      <span v-if="confidence < 50" class="badge badge-warning">
        ⚠️ Low confidence — Fixes may be incorrect
      </span>
    </div>
    
    <!-- Score avec framework context -->
    <div class="score-card">
      <h2>Score: {{ score }}/100</h2>
      <p>{{ vulnCount }} vulns detected ({{ applicableCount }} applicable to {{ framework }})</p>
    </div>
    
    <!-- Fixes avec badge framework -->
    <div class="fixes-section">
      <div v-for="fix in fixes" :key="fix.id" class="fix-card">
        <span class="badge" :class="`badge-${fix.framework}`">{{ fix.framework }}</span>
        <code>{{ fix.code }}</code>
      </div>
    </div>
  </div>
</template>

<style>
.framework-badge {
  padding: 10px;
  background: #f0f0f0;
  border-radius: 5px;
  margin-bottom: 15px;
}

.badge-fastapi { background: #009485; color: white; }
.badge-flask { background: #000; color: #fff; }
.badge-django { background: #092e20; color: #fff; }
.badge-generic { background: #999; color: white; }
</style>
```

---

## PHASE 1.6 : Documentation & Training (Jour 10)

### Mise à jour `README.md`

Ajouter section:
```markdown
## Framework Detection

EKENGUE automatically detects your API framework (FastAPI, Flask, Django) 
and provides framework-specific security checks and fixes.

### How it works
1. Checks `app_description` parameter
2. Inspects HTTP Server header
3. Probes `/openapi.json`, `/swagger.json` endpoints
4. Returns (framework, confidence)

### Example
```bash
POST /run/security
{
  "base_url": "http://api.example.com",
  "app_description": "FastAPI service",
  "mode": "comprehensive"
}

Response:
{
  "event": "framework_detected",
  "framework": "fastapi",
  "confidence": 0.95
}
```

### Improving detection
- Set `app_description` explicitly to avoid false positives
- Ensure Server headers are not obscured by reverse proxy
- Use standard OpenAPI endpoints (/openapi.json or /swagger.json)
```

---

## PHASE 1.7 : Validation Metrics (Jour 11-14)

### Critères de succès

| Métrique | Target | Acceptance |
|----------|--------|-----------|
| Framework detection accuracy | 95% | vs. manual inspection |
| False positive reduction | -28% | 19% → 13% FP rate |
| Score improvement | Mode2: 49 → 60 | +11 points |
| Test coverage | 32 tests | Same, but better accuracy |
| Dashboard latency | <500ms | Framework detect + score |

### Test sur 5 API différentes

```
1. FastAPI (KoCo)
   - Expected: fastapi, 0.9+ confidence
   - Validate: No Flask checks run
   
2. Flask (SampleFlask)
   - Expected: flask, 0.8+ confidence
   - Validate: Flask-specific checks included
   
3. Django (SampleDjango)
   - Expected: django, 0.8+ confidence
   - Validate: Django auth system tested
   
4. Unknown (Generic Node.js API)
   - Expected: generic, 0.0 confidence
   - Validate: Safe defaults applied
   
5. Custom Python (Starlette)
   - Expected: fastapi or starlette, 0.75+ confidence
   - Validate: ASGI-specific checks applied
```

---

## Summary: Impact after Sprint 1

```
┌────────────────────────────────────────┐
│ BEFORE Sprint 1                        │
├────────────────────────────────────────┤
│ Mode 2 Score: 49/100                   │
│ Flask false positives: 28%             │
│ Framework detection: None              │
│ Fixes: Flask-only                      │
└────────────────────────────────────────┘

┌────────────────────────────────────────┐
│ AFTER Sprint 1                         │
├────────────────────────────────────────┤
│ Mode 2 Score: 60/100 (+11)             │
│ False positives: 13% (-15)             │
│ Framework detection: ✅                │
│ Fixes: Framework-aware                 │
│ FP reduction: 28% → 13%               │
└────────────────────────────────────────┘
```

