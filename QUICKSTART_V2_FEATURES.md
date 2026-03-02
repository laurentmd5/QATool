# Quick Start — 3 New Features

## 1. Authentication Support

### Setup JWT Authentication

**1. Configure `qa_gemini.yml`:**
```yaml
auth:
  type: jwt
  login_endpoint: "/api/auth/login"
  method: "POST"
  credentials:
    email: "test@example.com"
    password: "your_password"
  token_path: "token"                    # If nested: "data.tokens.access"
  header_name: "Authorization"
  header_prefix: "Bearer"
```

**2. Run tests (auto-authenticates):**
```bash
python main.py cli --url http://localhost:5000 --mode standard
# Auto-detects config and authenticates before running tests
```

**3. Web UI (interactive):**
- Open dashboard at http://localhost:7777
- Click "🔐 Authentification" in sidebar
- Select "JWT" from dropdown
- Fill in login endpoint, email, password
- Click "Sauvegarder Auth"
- Run tests normally

### Token Extraction from Nested JSON

If your API returns tokens in nested structure:
```json
{
  "data": {
    "access_token": "eyJabc..."
  }
}
```

Use dotted notation in `token_path`: `"data.access_token"`

### Environment Variables

Use env vars instead of config file:
```bash
export AUTH_USERNAME=test@example.com
export AUTH_PASSWORD=mypassword
export AUTH_API_KEY=sk-12345...
export AUTH_EMAIL=test@example.com

python main.py cli --url http://localhost:5000
```

---

## 2. History & Trends Dashboard

### View Historical Data

**CLI:**
```bash
# Show last 30 days of TESTS runs
python main.py history --url http://localhost:5000 --mode TESTS

# Show SECURITY audit history
python main.py history --url http://localhost:5000 --mode SECURITY --days 60

# Export to JSON
python main.py history --url http://localhost:5000 --export history.json
```

**Web UI:**
1. Click **"📈 Tendances"** tab in dashboard
2. Select:
   - **Mode**: TESTS, SECURITY, or SENTINELLE
   - **Metric**: Success Rate %, Passed Tests, or Failed Tests
3. Click **"Charger"** button
4. View:
   - **Canvas Line Chart**: Trend over last 30 days
   - **Mini Stats**: Total runs, avg score, best score
   - **History Table**: Last 20 runs with dates, counts, rates

### What Gets Saved Automatically

After every test run:
- Mode (TESTS / SECURITY / SENTINEL)
- Target URL
- Scenario name
- Duration
- Test counts (passed, failed, errors)
- Success rate %
- Security score (for SECURITY mode)
- Regressions (for SENTINEL mode)

### Database Location

Historical data stored in: `.qa_history.db` (SQLite 3 file, auto-created)

Cleanup older than 90 days is automatic. To retain longer:
```python
# In Python REPL
from core.history_db import HistoryDB
db = HistoryDB()
db.cleanup_old_runs(keep_days=180)  # Keep 180 days
db.close()
```

---

## 3. Load Testing (Lightweight)

### Manual Test Plan

Add LOAD_TEST step to your test scenario:

```json
{
  "step": 5,
  "action": "LOAD_TEST",
  "endpoint": "/api/users",
  "method": "GET",
  "concurrent_users": 20,
  "total_requests": 100,
  "description": "Load test GET /api/users",
  "thresholds": {
    "max_error_rate": 5.0,
    "max_p95_ms": 500
  }
}
```

**Parameters:**
- `endpoint`: Target path (e.g., `/api/users`)
- `method`: HTTP verb (GET, POST, PUT, DELETE)
- `concurrent_users`: 1-100 parallel threads
- `total_requests`: Total requests to send
- `data`: Optional JSON body (for POST/PUT)
- `thresholds.max_error_rate`: % errors allowed (default 5%)
- `thresholds.max_p95_ms`: P95 latency threshold in ms (default 1000ms)

### Ask Gemini to Generate Load Tests

**Prompt Gemini:**
```
"Generate tests for our API with a load test:
 - Test GET /api/users with 50 concurrent users, 200 requests total
 - Verify success rate >= 98% and P95 latency <= 100ms"
```

Gemini will generate LOAD_TEST steps automatically.

### Results Display

In **Étapes** tab, load test results show inline:
```
⏳ Load Test API Performance
Load: 200 reqs, 50 users
Success: 99.0% | P95: 87ms
```

Detailed metrics in full report:
```
{
  "total_requests": 200,
  "concurrent_users": 50,
  "successes": 198,
  "errors": 2,
  "success_rate": 99.0,
  "error_rate": 1.0,
  "total_duration_ms": 4250,
  "latencies": {
    "min_ms": 32,
    "p50_ms": 68,
    "p95_ms": 87,
    "p99_ms": 120,
    "max_ms": 250
  }
}
```

### Performance Tips

- Start with 10 concurrent users
- Increase gradually (10 → 20 → 50 → 100)
- Watch P95/P99 latencies (indicates tail performance)
- Set realistic thresholds based on your SLA

**Example thresholds:**
- API endpoint: `max_error_rate: 1.0, max_p95_ms: 200`
- Batch job: `max_error_rate: 5.0, max_p95_ms: 5000`
- Real-time dashboard: `max_error_rate: 0.5, max_p95_ms: 100`

---

## Combined Example

Run authenticated load test with history tracking:

```bash
# Set auth credentials
export AUTH_USERNAME=admin
export AUTH_PASSWORD=admin123

# Run load test in standard mode
python main.py cli \
  --url http://localhost:5000 \
  --mode standard \
  --scenario "Test API performance: authenticated GET /api/data with load test"

# View trends
python main.py history --url http://localhost:5000 --mode TESTS
```

The system will:
1. ✅ Authenticate using USERNAME/PASSWORD from env
2. ✅ Run standard tests + load test step
3. ✅ Save results to history database
4. ✅ Display trend data in next `history` command

---

## Troubleshooting

### Authentication Not Working
- [ ] Verify credentials in `qa_gemini.yml` are correct
- [ ] Check `login_endpoint` matches your API path
- [ ] Confirm `token_path` matches response structure (use `"token"` if response is `{"token": "..."}`
- [ ] Use env vars instead: `export AUTH_USERNAME=...`

### Load Test Failing
- [ ] Reduce `concurrent_users` (try 5, then 10)
- [ ] Check endpoint is healthy: `curl http://localhost:5000/api/endpoint`
- [ ] Increase timeout: modify `timeout` parameter in TestExecutor
- [ ] Reduce `total_requests` for initial test

### Trends Not Showing Data
- [ ] Run a test to create initial history: `python main.py cli --url ... --mode standard --scenario "test"`
- [ ] Wait a few seconds, then check trends tab
- [ ] Verify URL in history matches running URL exactly

### "History database not available" error
- [ ] Database auto-created on first run
- [ ] Check write permissions in project directory
- [ ] Verify `.qa_history.db` file exists (created automatically)

---

## CLI Commands Reference

```bash
# Run tests with authentication
python main.py cli --url http://... --mode standard

# View history
python main.py history --url http://... --mode TESTS --days 30

# Export history
python main.py history --url http://... --export report.json

# Dashboard (web UI)
python main.py web --port 7777
python main.py web --no-browser  # Don't auto-open browser
```

---

## What's New in Files

| Component | New | Modified |
|-----------|-----|----------|
| Authentication | `core/auth_manager.py` | `core/test_executor.py` |
| History | `core/history_db.py` | `interfaces/web_ui.py`, `interfaces/cli.py`, `main.py` |
| Load Testing | — | `core/test_executor.py`, `core/gemini_agent.py` |
| UI | — | `static/index.html`, `static/js/app.js`, `static/js/handlers/executor.js` |
| Config | — | `qa_gemini.yml` |

All components are **optional** and gracefully degrade if not configured.

---

## Next Steps

1. **Configure Auth**: Set `qa_gemini.yml` or env vars (optional)
2. **Run a Test**: `python main.py cli --url http://localhost:5000 --mode standard`
3. **View Trends**: `python main.py history --url http://localhost:5000`
4. **Ask Gemini for Load Tests**: Include load test request in scenario

Done! 🚀
