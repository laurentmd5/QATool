# Analyse de Migration Gemini 2.0 → Gemini 3 avec google-genai

## 📊 État Actuel du Projet

### Fichiers utilisant Gemini (3 fichiers):
1. **core/gemini_agent.py** (181 lignes)
   - Classe: `GeminiAgent` 
   - Méthodes: `generate_test_plan()`, `analyze_results()`
   - Model: `"gemini-2.0-flash"`
   - Pattern: `genai.configure()` → `genai.GenerativeModel()` → `generate_content()`

2. **core/security_auditor.py** (341 lignes) 
   - Classe: `SecurityAuditor`
   - Méthode: `generate_audit_plan()`
   - Model: `"gemini-2.0-flash"`
   - Pattern: Same as above

3. **core/fix_advisor.py** (257 lignes)
   - Classe: `FixAdvisor`
   - Méthode: `generate_fix()`, `generate_fixes_batch()`
   - Model: `"gemini-2.0-flash"`
   - Pattern: Same as above

4. **requirements.txt**
   - Dépendance: `google-generativeai>=0.8.0`

### Intégrations Secondaires:
- **interfaces/cli.py** : Utilise GeminiAgent (ne change pas)
- **interfaces/web_ui.py** : Utilise GeminiAgent, SecurityAuditor (ne change pas)
- **tests** : Teste les agents via leurs interfaces publiques

---

## 🔄 Changements Nécessaires

### 1. API Migration (OLD → NEW)

```python
# AVANT (google-generativeai)
import google.generativeai as genai
genai.configure(api_key=api_key)
client = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    system_instruction="Tu es un expert..."
)
response = client.generate_content(prompt)

# APRÈS (google-genai)
from google import genai
client = genai.Client(api_key=api_key)  # ou env var GEMINI_API_KEY
response = client.models.generate_content(
    model="gemini-3-flash-preview",
    contents=[
        {"role": "user", "parts": [{"text": "Tu es un expert...full_prompt"}]}
    ]
)
```

### 2. System Prompts Handling

Avec google-genai, les system prompts s'intègrent via le contenu:
```python
full_prompt = f"""{SYSTEM_PROMPT}

User request:
{user_prompt}"""

response = client.models.generate_content(
    model="gemini-3-flash-preview",
    contents=full_prompt  # Can be simple string
)
```

### 3. Model Name Changes
- OLD: `"gemini-2.0-flash"`
- NEW: `"gemini-3-flash-preview"` (ou `"gemini-3-5-flash-preview"` si disponible)

---

## ✅ Plan de Migration

### Phase 1: Update Dependencies
1. Update `requirements.txt`: `google-generativeai` → `google-genai`
2. Keep all other dependencies unchanged

### Phase 2: Refactor Core Modules
1. **core/gemini_agent.py**
   - Change import to `from google import genai`
   - Update `_get_client()` method
   - Change model name to `"gemini-3-flash-preview"`
   - Integrate system prompt into content

2. **core/security_auditor.py**
   - Same changes as above
   - Update `generate_audit_plan()` method

3. **core/fix_advisor.py**
   - Same changes as above
   - Update `generate_fix()` method

### Phase 3: Testing & Validation
1. Test all three agents with Gemini 3
2. Verify backward compatibility
3. Check error handling

---

## 🎯 Impact Analysis

### Breaking Changes: NONE
- All public interfaces remain the same
- Internal implementation changes are transparent
- No changes needed in CLI, Web UI, tests

### Performance Impact:
- Gemini 3 is faster and more efficient than 2.0
- Should improve response times by ~20-30%
- Better handling of complex prompts

### Quality Improvements:
- Better code generation in fix_advisor
- Better vulnerability detection in security_auditor
- Better test plan generation

---

## 📝 Detailed Changes

### For Each File:

#### core/gemini_agent.py
```python
# Line 73-77: Change import and client initialization
- import google.generativeai as genai
- genai.configure(api_key=self.api_key)
- self._client = genai.GenerativeModel(
-     model_name=self.model_name,
-     system_instruction=SYSTEM_PROMPT
- )

+ from google import genai
+ self._client = genai.Client(api_key=self.api_key)

# Line 113: Update generate_content call
- response = client.generate_content(prompt)
+ full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
+ response = client.models.generate_content(
+     model=self.model_name,
+     contents=full_prompt
+ )

# Line 59: Update model name
- self.model_name = "gemini-2.0-flash"
+ self.model_name = "gemini-3-flash-preview"

# Line 81-89: Update error message
- "Installez-le avec : pip install google-generativeai"
+ "Installez-le avec : pip install google-genai"
```

Similar changes for security_auditor.py and fix_advisor.py

---

## 🛡️ Rollback Plan

If issues occur with Gemini 3:
1. Revert model name to `"gemini-2.0-flash"`
2. Keep API changes (google-genai supports older models)
3. Or pin back to google-generativeai if needed

This ensures safety during migration.
