# ✅ Validation Checklist — OpenAPI V2 Autonomous Steps

## 🔧 Changes Applied

| File | Changes | Status |
|------|---------|---------|
| `core/gemini_agent.py` | Rewrote `enrich_openapi_plan()` prompt for autonomous steps | ✅ DONE |
| `core/openapi_parser.py` | Fused REQUEST + CHECK steps, added expected_status/type inline | ✅ DONE |
| `core/test_executor.py` | Refactored handlers, added _handle_request unified, PATCH support | ✅ DONE |

### Detailed Changes

#### core/gemini_agent.py
- ✅ Updated `enrich_openapi_plan()` prompt with strict rules
- ✅ Instructs Gemini to generate **autonomous** steps (no orphaned CHECK_STATUS)
- ✅ Shows examples of correct format: `expected_status`, `expected_type`, `expected_keys`
- ✅ Deprecates old CHECK_* actions

#### core/openapi_parser.py
- ✅ Modified `generate_test_plan()` to merge REQUEST + CHECK_STATUS
- ✅ Added `expected_status` directly to REQUEST step
- ✅ Added `expected_type` ("array", "object") to step
- ✅ Added `expected_keys` for object validation
- ✅ Removed orphaned CHECK_STATUS and CHECK_JSON_ARRAY generation
- ✅ Fixed security mode to use integrated checks instead of separate steps
- ✅ Fixed thorough mode same way

#### core/test_executor.py
- ✅ Created unified `_handle_request()` method
- ✅ Reads `expected_status` from step (not _last_response!)
- ✅ Reads `expected_type` from step
- ✅ Reads `expected_keys` from step
- ✅ Validates HTTP status inline
- ✅ Validates response type inline (array/object)
- ✅ Validates required keys inline
- ✅ Added `_handle_patch()` for PATCH_REQUEST
- ✅ Deprecated `_handle_check_status()` → returns SKIP
- ✅ Deprecated `_handle_check_json_array()` → returns SKIP
- ✅ Updated dispatcher to route via deprecated handlers

---

## 📋 Manual Testing Steps

### Step 1: Restart Flask
```bash
# Kill current flask instance if running
# Then restart
flask run
# Output: Running on http://127.0.0.1:5000
```

### Step 2: Test OpenAPI Upload (Same as Before)
1. Open http://localhost:5000
2. Upload `openapi (1).json` file
3. Select Mode: "Standard"
4. Click "▶ Générer et Tester"

### Step 3: Observe New Behavior

#### ✅ EXPECTED IMPROVEMENTS

**old behavior (broken):**
```
✗ [2/70] Vérifier HTTP 200 — Aucune requête précédente à vérifier
✗ [4/70] Vérifier HTTP 200 — Aucune requête précédente à vérifier
✗ [7/70] Vérifier que la réponse est un tableau — Action inconnue 'CHECK_JSON_ARRAY'
```

**new behavior (fixed with ~32-40 steps instead of 70):**
```
✓ [1/32] POST /api/v1/login → 404
✓ [2/32] GET /api/v1/me → 404
✓ [3/32] GET /api/v1/users → 404
✗ [4/32] POST /api/v1/users → 404 (expected 201)
...
```

#### ⚠️ Possible Notices

- **SKIP messages:** If plan still has old CHECK_STATUS/CHECK_JSON_ARRAY (unlikely), they'll show as SKIP with deprecation message
- **Fewer steps:** ~32-40 instead of 70 (because no separate CHECKs)
- **Better error messages:** Each step now shows what was expected vs actual

---

## 🔬 Advanced Testing (For Edge Cases)

### Test A: Verify PATCH Support
1. Upload a spec that has PATCH endpoints (e.g., `/api/users/{id}`)
2. Check that they generate PATCH_REQUEST steps
3. Confirm logs show `PATCH /api/...` not errors

### Test B: Verify Expected Type Validation
1. Upload spec with array endpoints (e.g., `GET /api/users` returns array)
2. Check that step shows: `expected_type: "array"`
3. Confirm validation message includes array info

### Test C: Verify Expected Keys Validation
1. Upload spec with object endpoints
2. Check that step shows: `expected_keys: [...]`
3. Confirm validation checks all required keys

### Test D: Test with Enrichment Disabled
1. Upload same spec
2. Toggle OFF "🧠 Enrichir avec Gemini"
3. Compare step count with enrichment ON

### Test E: Test in "Security" Mode
1. Upload spec
2. Change mode to "Security"
3. Should generate extra steps for auth testing (401 expected)
4. Confirm `skip_auth: true`, `expected_status: 401` in logs

---

## 📊 Success Metrics

### Metric 1: No "Aucune requête précédente"
```
Before: [2/70] Vérifier HTTP 200 — Aucune requête précédente ✗
After:  [2/32] GET /api/users → 200 ✓
```
✅ **PASS if:** No "Aucune requête précédente" errors

### Metric 2: No "Action inconnue"
```
Before: ✗ [7/70] ... — Action inconnue 'CHECK_JSON_ARRAY'
After:  (no such errors)
```
✅ **PASS if:** No "Action inconnue" messages

### Metric 3: Step Count Reduction
```
Before: 70-96 steps (REQUEST + 2-3 CHECKs per endpoint)
After:  32-40 steps (1 REQUEST per endpoint, with expected_* integrated)
```
✅ **PASS if:** Step count ≈ 30-50% of previous

### Metric 4: PATCH Support
```
If spec has PATCH endpoints:
  ✓ [N/total] PATCH /api/... → XXX ✓
```
✅ **PASS if:** PATCH endpoints execute successfully

---

## 🐛 Troubleshooting

### Issue: Still seeing "Aucune requête précédente"

**Cause:** Parser or Gemini still generating old format

**Fix:** 
```bash
# Clear Python cache
rm -rf core/__pycache__
# Restart Flask
flask run
```

### Issue: Still seeing CHECK_STATUS and CHECK_JSON_ARRAY as separate steps

**Cause:** Old plan was cached

**Fix:**
```bash
# Clear browser cache or use incognito
# Re-upload OpenAPI spec
```

### Issue: Expected behavior not showing

**Cause:** First test may not have expected_type set

**Fix:**
```bash
# Ensure both:
# 1. Parser generated with expected_type
# 2. TestExecutor validates it

# Check logs for "expected_type" in step definitions
```

---

## 📝 Validation Report Template

After testing, fill this:

```
Test Date: ____________________
Tester: _____________________
OpenAPI Spec Used: _________________________ (filename)

RESULTS:
--------
[✓/✗] No "Aucune requête précédente" errors
[✓/✗] No "Action inconnue" errors  
[✓/✗] Step count reduced (from 70+ to ~32-40)
[✓/✗] Expected status validation works
[✓/✗] Expected type (array/object) validation works
[✓/✗] PATCH requests work (if applicable)
[✓/✗] Enrichment mode produces autonomous steps

OBSERVATIONS:
------------- 
(any anomalies, debug info, etc.)

PASS/FAIL: ____________________
```

---

## 🚀 Next Steps After Validation

1. **If ALL PASS:**
   - Commit changes: `git commit -m "fix: OpenAPI V2 autonomous steps design"`
   - Document in release notes
   - Consider performance: fewer steps = faster execution ✨

2. **If any FAIL:**
   - Check logs in Flask terminal
   - Review generated plan (add debug output)
   - Verify a spec step has `expected_status`, `expected_type`
   - Re-run validation

---

## 📚 Reference Files

- `OPENAPI_MODE_EXPLAINED.md` — How OpenAPI mode works (general)
- `OPENAPI_V2_AUTONOMOUS_STEPS.md` — NEW design architecture
- `OPENAPI_DIAGNOSIS.md` — Problem analysis (old bug report)
- `core/openapi_parser.py#L407` — Step generation logic
- `core/gemini_agent.py#L197` — Enrichment prompt
- `core/test_executor.py#L206` — Request handlers

---

## ✨ Summary

The OpenAPI mode now generates **autonomous, self-contained test steps** instead of REQUEST + orphaned CHECKs.

Each step includes:
- The HTTP request (GET, POST, PATCH, DELETE, etc.)
- Expected HTTP status code
- Expected response type (array, object, etc.)
- Expected keys if object
- All validation happens inline, no dependency on previous step's `_last_response`

This fixes a design flaw introduced by separate step generation and makes test reports accurate and clear. 🎉

