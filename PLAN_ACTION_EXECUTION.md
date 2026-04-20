# 🛠️ PLAN D'ACTION EXÉCUTIF — EKENGUE HARDENING

## 📊 STATUS VISUEL

```
╔════════════════════════════════════════════════════════════════╗
║                 ROADMAP 3 SEMAINES → PRODUCTION                ║
╠════════════════════════════════════════════════════════════════╣
║                                                                ║
║  WEEK 1: CRITICAL FIXES (8h) ████████░░░░░░░░░░░░  40%       ║
║  ├─ 🔒 Validation inputs (SQL injection) ✓ 1h                ║
║  ├─ 🔒 Remove debug=True ✓ 0.5h                              ║
║  ├─ 🔒 SSL verify=True ✓ 1h                                   ║
║  ├─ 🔒 Secrets → POST body ✓ 2h                               ║
║  ├─ 🔒 SSRF whitelist ✓ 2h                                    ║
║  └─ 🧪 Security scan (OWASP ZAP) ✓ 1.5h                      ║
║                                                                ║
║  WEEK 2: ARCHITECTURE (16h) ████████████░░░░░░░░  60%        ║
║  ├─ 🏗️  Thread safety (locks) ✓ 2h                            ║
║  ├─ 🔄 Retry + circuit breaker ✓ 3h                           ║
║  ├─ 🆘 Gemini fallback mode ✓ 2h                              ║
║  ├─ 🧠 Bare exceptions → specific ✓ 2h                        ║
║  ├─ 🛡️  Token expiry check ✓ 1h                               ║
║  ├─ 📦 Dependency pinning ✓ 1h                                ║
║  └─ 🧪 Load testing ✓ 5h                                      ║
║                                                                ║
║  WEEK 3: SCALABILITY (16h) ████████████████░░░░░  80%        ║
║  ├─ 🔧 Refactor web_ui.py → services ✓ 6h                    ║
║  ├─ 📊 Centralized logging ✓ 2h                               ║
║  ├─ 🐳 Docker + multi-worker ✓ 3h                             ║
║  ├─ 💾 Redis session store ✓ 2h                               ║
║  ├─ 🏥 Health checks ✓ 1h                                     ║
║  └─ 🧪 Integration tests ✓ 5h                                 ║
║                                                                ║
║  FINAL: PENTEST + DEPLOYMENT ████████████████████ 100%       ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝

🎯 TOTAL: ~40 heures dev
📅 TIMELINE: 3-4 semaines réalistes
👥 RESSOURCES: 2 devs senior + 1 security engineer
```

---

## 🔴 CRITICAL FIXES — WEEK 1 CHECKLIST

### ✅ Tâche 1: Validation d'Input (Prev: SQL Injection)
**Fichier:** `core/test_executor.py#L146-240`
**Status:** 🔴 NOT STARTED
**Effort:** 1h

```python
# BEFORE: ❌ No validation
endpoint = f"/users/{context_store.resolve('{id}')}"
# If context_store has: "1; DROP TABLE users--"
# → endpoint = "/users/1; DROP TABLE users--"

# AFTER: ✅ Validated
import re

def validate_id(value: str) -> str:
    """Accept only alphanumeric, UUID, or slug."""
    s = str(value).strip()
    patterns = [
        (r'^[0-9]+$', 'integer ID'),
        (r'^[0-9a-f\-]{36}$', 'UUID'),
        (r'^[a-z0-9_\-]+$', 'slug'),
    ]
    for pattern, desc in patterns:
        if re.match(pattern, s, re.I):
            return s
    raise ValueError(f"Invalid parameter: {s}")

# Usage:
endpoint = f"/users/{validate_id(context_store.resolve('{id}'))}"
```

**Checklist:**
- [ ] Add `validate_id()` function
- [ ] Call in `resolve()` method
- [ ] Tests for valid/invalid IDs
- [ ] Run: `pytest tests/test_validation.py`

---

### ✅ Tâche 2: Remove debug=True
**Fichier:** `app.py#L7`
**Status:** 🔴 NOT STARTED  
**Effort:** 0.5h

```python
# BEFORE: ❌ Interactive shell on error
if __name__ == "__main__":
    app.run(debug=True)  # RCE vulnerability!

# AFTER: ✅ Debug only from env var
import os

if __name__ == "__main__":
    debug = os.environ.get("DEBUG", "false").lower() == "true"
    app.run(debug=debug, use_reloader=False)
    
# Use: DEBUG=true python app.py  (dev only!)
# Production: python app.py  (debug=false)
```

**Checklist:**
- [ ] Remove hardcoded debug=True
- [ ] Add env var check
- [ ] Test locally with DEBUG=false
- [ ] Verify no interactive shell on 500

---

### ✅ Tâche 3: Enable SSL/TLS Verification
**Fichier:** `core/auth_manager.py#L123`, `integrations/pre_commit_hook.py#L27`
**Status:** 🔴 NOT STARTED
**Effort:** 1h

```python
# BEFORE: ❌ MITM vulnerable
resp = requests.request(..., verify=False)

# AFTER: ✅ Strict TLS
resp = requests.request(..., verify=True)  # ✓ Default

# For self-signed certs (dev only):
resp = requests.request(..., verify='/path/to/ca-bundle.crt')

# For production: certificate pinning
import ssl
from requests.adapters import HTTPAdapter

class SSLAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        kwargs['ssl_context'] = context
        return super().init_poolmanager(*args, **kwargs)

session = requests.Session()
session.mount('https://', SSLAdapter())
resp = session.get(url)  # ✓ Strict TLS
```

**Checklist:**
- [ ] Search all `verify=False` → replace with `verify=True`
- [ ] Test with real HTTPS endpoint
- [ ] Add SSLAdapter for production
- [ ] CI/CD test: custom CA cert support

---

### ✅ Tâche 4: Secrets → POST Body
**Fichier:** `interfaces/web_ui.py#L160-200`, `interfaces/cli.py#L50`
**Status:** 🔴 NOT STARTED
**Effort:** 2h

```python
# BEFORE: ❌ Secrets in URL
GET /run/standard?url=http://api&key=sk-12345&auth={"token":"eyJ..."}

# AFTER: ✅ Secrets in POST body (encrypted in HTTPS)
@app.route("/run/standard", methods=["POST"])
def run_standard():
    data = request.get_json() or {}
    base_url = data.get("url", "").strip()
    api_key = data.get("key", "").strip() or os.environ.get("GEMINI_API_KEY", "")
    auth_config = data.get("auth")
    
    # ✓ Safe: secrets never logged or visible in URLs
    logger.info(f"Starting test for {base_url}")
    return generate(run_test(base_url, api_key, auth_config))
```

**Checklist:**
- [ ] Change method from GET to POST for `/run/*` endpoints
- [ ] Update CLI to use requests.post() with JSON body
- [ ] Update web UI JavaScript to POST data
- [ ] Remove all query params for secrets
- [ ] Test that logs don't contain sensitive data

---

### ✅ Tâche 5: SSRF Protection (URL Whitelist)
**Fichier:** `interfaces/web_ui.py#L160`, `interfaces/cli.py#L50`
**Status:** 🔴 NOT STARTED
**Effort:** 2h

```python
from urllib.parse import urlparse
import ipaddress

def is_safe_url(url: str) -> bool:
    """
    Whitelist check for base_url to prevent SSRF.
    Block:
      - Private IP ranges (RFC1918, AWS metadata, localhost)
      - Non-http(s) schemes (file://, gopher://)
      - Long URLs (potential redirect attacks)
    """
    try:
        if not url.strip() or len(url) > 2000:
            return False
        
        parsed = urlparse(url)
        
        # Only http/https allowed
        if parsed.scheme not in ('http', 'https'):
            return False
        
        # No credentials in URL
        if parsed.username or parsed.password:
            return False
        
        # Try to parse as IP
        hostname = parsed.hostname or ""
        if not hostname:
            return False
        
        # Check if private IP
        private_ranges = [
            '127.0.0.0/8',      # Loopback
            '10.0.0.0/8',       # RFC1918
            '172.16.0.0/12',    # RFC1918
            '192.168.0.0/16',   # RFC1918
            '169.254.0.0/16',   # Link-local
            'fc00::/7',         # IPv6 private
            '::1/128',          # IPv6 loopback
        ]
        
        try:
            ip = ipaddress.ip_address(hostname)
            for subnet in private_ranges:
                if ip in ipaddress.ip_network(subnet):
                    return False
        except ValueError:
            # hostname is not IP, probably domain
            # Block known private domains
            if hostname in ('localhost', 'metadata.google.internal'):
                return False
        
        return True
    except Exception:
        return False

# Usage in web_ui.py:
@app.route("/run/standard", methods=["POST"])
def run_standard():
    data = request.get_json() or {}
    base_url = data.get("url", "").strip()
    
    if not is_safe_url(base_url):
        yield sse_event({
            "type": "error",
            "message": f"Invalid URL: {base_url} (SSRF blocked)"
        })
        return
    
    # Proceed with test
    ...
```

**Checklist:**
- [ ] Add `is_safe_url()` validation function
- [ ] Call in web_ui.py and cli.py before using URL
- [ ] Test with:
  - Valid URLs: https://example.com ✓
  - Private IPs: http://127.0.0.1 ❌
  - AWS metadata: http://169.254.169.254 ❌
  - file:// scheme: file:///etc/passwd ❌
- [ ] Add unit tests for each case

---

## 🟡 HIGH PRIORITY FIXES — WEEK 2

### Thread-Safe Context Store
**Lines:** ~100
**Est.:** 2h

```python
import threading

class ContextStore:
    def __init__(self):
        self._store = {}
        self._lock = threading.RLock()  # ✓ NEW
    
    def capture_from_response(self, ...):
        with self._lock:  # ✓ Atomic
            ...
    
    def resolve(self, endpoint: str):
        with self._lock:  # ✓ Atomic
            ...
```

---

### Dependency Pinning
**Lines:** 10
**Est.:** 0.5h

```
# requirements.txt — Pin all versions
google-genai==0.3.0
requests==2.32.3
flask==3.0.7
pyyaml==6.0.1
reportlab==4.1.2

# Generate lock file:
pip-compile requirements.txt > requirements.lock
pip install -r requirements.lock
```

---

### Retry + Circuit Breaker
**Lines:** ~30
**Est.:** 3h

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def fetch_spec_with_retry(url: str):
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()
```

---

## 📊 SCORE IMPROVEMENT PROJECTION

```
WEEK 1 Complete (Critical Fixes):
  Security: 20% → 50% (SQL inj, SSRF, SSL, Secrets blocked)
  Overall: 25/100 → 45/100

WEEK 2 Complete (Architecture):
  Security: 50% → 70% (Race conditions, validation complete)
  Reliability: 20% → 60% (Retry logic, fallbacks)
  Overall: 45/100 → 65/100

WEEK 3 Complete (Scalability):
  All categories: 60%+ across board
  Overall: 65/100 → 80/100 ← PRODUCTION ACCEPTABLE

Post-Pentest:
  Overall: 80/100 → 90/100 (fine-tuning)
```

---

## 👥 RESPONSIBLE PARTIES

| Task | Owner | Review | ETA |
|------|-------|--------|-----|
| Input validation | Dev-1 | Security | -2 days |
| SSL/TLS hardening | Dev-2 | Security | -2 days |
| Thread safety | Dev-1 | Dev-2 | -3 days |
| Refactor web_ui | Dev-1+2 | Lead | -5 days |
| Pentest | External | Lead | -8 days |
| Deployment | DevOps | Lead | -10 days |

---

## ✅ SUCCESS CRITERIA

- [ ] **Security:** 0 CRITICAL vulns, <2 HIGH vulns
- [ ] **Performance:** 1000 req/s with 10 concurrent users
- [ ] **Reliability:** 99.5% uptime (monthly)
- [ ] **Code Quality:** 80% unit test coverage, 0 OWASP A-series
- [ ] **Observability:** All errors logged + alerting working
- [ ] **Documentation:** Deployment guide, API docs, troubleshooting

---

## 📞 ESCALATION MATRIX

**If issues on WEEK 1:**
- [ ] Inform stakeholders (3-day delay)
- [ ] Allocate extra resources
- [ ] Postpone Week 2 refactoring

**If security scan finds new vulns:**
- [ ] Pause other tasks
- [ ] Fix immediately
- [ ] Re-scan before proceeding

**If load test shows <500 req/s:**
- [ ] Architecture review needed
- [ ] Possible redesign of test execution
- [ ] Escalate to tech lead

