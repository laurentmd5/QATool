# ⚡ EKENGUE — QUICK ACTIONS (Prêt à faire maintenant)

**Status**: Analysis complete. Ready for implementation.  
**Next step**: 1 decision, 3 reviews, then START SPRINT 1

---

## 🎯 IMMEDIATE (This week)

### [ ] Action 1: Executive Decision Gate (30 min)
- **Owner**: CTO / VP Engineering
- **Time**: 30 minutes
- **Process**:
  1. Read: **[EKENGUE_1PAGER.md](./EKENGUE_1PAGER.md)** (5 min)
  2. Review: Decision criteria in 1PAGER
  3. Yes/No → Approve or defer
- **Gate**: €90k budget + 1 engineer assigned
- **Output**: Green light to proceed

### [ ] Action 2: Architecture Review (1 hour)
- **Owner**: Technical Lead + 1-2 engineers
- **Time**: 1 hour
- **Process**:
  1. Review: **[TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md)** § 1-2 (Modes 1, 2)
  2. Review: **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** § Phase 1.1 (Framework detection)
  3. Q&A: Ask questions on implementation feasibility
- **Gate**: Sign off on architecture
- **Output**: List of concerns (if any) to address

### [ ] Action 3: Security Review (1 hour)
- **Owner**: Head of Security / Security Engineer
- **Time**: 1 hour
- **Process**:
  1. Review: **[STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md)** (full)
  2. Review: **[TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md)** § 2 (Security Audit modes)
  3. Assessment: OWASP/CVSS/CWE coverage vs. requirements
- **Gate**: Compliance with company security standards
- **Output**: Required checks list for roadmap

### [ ] Action 4: Finance Review (20 min)
- **Owner**: CFO / Finance Manager
- **Time**: 20 minutes
- **Process**:
  1. Review: **[EXECUTIVE_SUMMARY.md](./EXECUTIVE_SUMMARY.md)** § "Business Case"
  2. Validate: ROI calculation (€170k savings)
  3. Approve: Budget allocation
- **Gate**: €90k Y1 + €75k recurring approved
- **Output**: Purchase order / budget code

---

## 📅 WEEK 1-2: Setup (Parallel work)

### [ ] Task 1: Engineering Setup (2 hours)
- **Owner**: Backend Engineer (Primary) + 1 QA
- **Do**:
  1. Clone/fork EKENGUE repo
  2. Create branch: `feat/sprint1-framework-detection`
  3. Copy code templates from **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** § Phase 1.1
  4. Create:
     - `core/framework_detector.py` (285 lines provided)
     - `tests/test_framework_detector.py` (provided)
  5. Run: `pytest tests/test_framework_detector.py` (should pass without implementation)
- **Time**: 2 hours
- **Output**: Code skeleton with tests ready

### [ ] Task 2: Integration Planning (1 hour)
- **Owner**: Backend Engineer
- **Do**:
  1. Review: **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** § Phase 1.2
  2. Map changes to existing code:
     - `interfaces/web_ui.py` line ~295
     - `core/security_auditor.py` lines ~590-650
     - `core/fix_advisor.py` lines ~1-100
  3. Create integration checklist (copy from Phase 1.2)
- **Time**: 1 hour
- **Output**: Integration plan with file/line references

### [ ] Task 3: Test Plan (1.5 hours)
- **Owner**: QA Engineer
- **Do**:
  1. Review: **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** § Phase 1.4
  2. Set up 3 test APIs locally:
     - FastAPI: Run `python -m uvicorn tests/test_api_fastapi:app`
     - Flask: Run `python tests/test_api_flask.py`
     - Generic: Use public API (httpbin.org)
  3. Manual baseline tests (framework detection accuracy)
  4. Create test matrix from Phase 1.4
  5. Set up CI pipeline for test runs
- **Time**: 1.5 hours
- **Output**: Test environment + baseline metrics

### [ ] Task 4: Learning Session (1 hour)
- **Owner**: All team members
- **Do**:
  1. Watch/review existing test execution logic (**[TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md)** § 1)
  2. Understand ContextStore (path parameter resolution)
  3. Q&A with tech lead on architecture
- **Time**: 1 hour
- **Output**: Team alignment on codebase

---

## 🛠️ WEEK 3: Implementation (Sprint 1 Starts)

### [ ] Phase 1.1: Framework Detector (DAY 1-3)
- **Owner**: Backend Engineer (primary)
- **Deliverable**: `core/framework_detector.py` + tests passing
- **Checklist**:
  - [ ] Code written (copy from SPRINT1_ACTION_PLAN.md Phase 1.1)
  - [ ] Unit tests pass (5/5 test cases)
  - [ ] Code review passed
  - [ ] Docstrings complete
  - [ ] Error handling added
- **Time**: 3 days @ 6h/day = 18 hours

### [ ] Phase 1.2: Web UI Integration (DAY 4-5)
- **Owner**: Backend Engineer
- **Deliverable**: Framework detection in `/run/security` endpoint
- **Checklist**:
  - [ ] Detector called in web_ui.py
  - [ ] Framework passed to SecurityAuditor
  - [ ] SSE events emitting framework_detected
  - [ ] Fallback logic for low confidence
  - [ ] Tests passing (integration test)
- **Time**: 2 days @ 6h/day = 12 hours

### [ ] Phase 1.3: Security Auditor Update (DAY 6-7)
- **Owner**: Backend Engineer + QA
- **Deliverable**: Framework-aware check filtering + scoring
- **Checklist**:
  - [ ] `is_applicable_to_framework()` method added
  - [ ] FRAMEWORK_CHECKS dict populated
  - [ ] Unit tests for filtering logic
  - [ ] V2 real tests run with framework context
  - [ ] False positive rate validated (<15%)
- **Time**: 2 days @ 6h/day = 12 hours

### [ ] Phase 1.4: Testing & Validation (DAY 8)
- **Owner**: QA Engineer (primary), Backend Engineer (support)
- **Deliverable**: 5 test APIs validated, metrics reported
- **Checklist**:
  - [ ] Run on FastAPI (KoCo) → expect "fastapi", conf > 0.85
  - [ ] Run on Flask test API → expect "flask", conf > 0.8
  - [ ] Run on Django test API → expect "django", conf > 0.8
  - [ ] Run on generic node.js → expect "generic", conf < 0.5
  - [ ] Run on Starlette → expect framework detection
  - [ ] False positive rate measured (28% → 13%)
  - [ ] Score improved (Mode 2: 49 → 60)
  - [ ] Dashboard updated + validated
  - [ ] All metrics passed (Phase 1.7 criteria)
- **Time**: 1 day @ 8h = 8 hours

### [ ] Phase 1.5-1.6: Polish (DAY 9-10)
- **Owner**: Backend Engineer
- **Deliverable**: Dashboard + documentation
- **Checklist**:
  - [ ] Framework badge added to Vue component
  - [ ] Fixes now show framework label
  - [ ] README.md updated (Framework Detection section)
  - [ ] Team training session done (1 hour)
  - [ ] Code merged to main branch
- **Time**: 2 days @ 4h/day = 8 hours

### **Total Sprint 1**: 58 hours = 1.45 weeks (2 engineers)

---

## ✅ DEFINITION OF DONE (Sprint 1)

### Code Quality
- [ ] All unit tests passing (100% coverage for new code)
- [ ] Code review approved by tech lead
- [ ] No breaking changes to existing endpoints
- [ ] No new security vulnerabilities introduced
- [ ] Follows existing code style (PEP-8, docstring format)

### Functionality
- [ ] Framework detection works on ≥5 test APIs
- [ ] ≥95% accuracy (vs. manual inspection)
- [ ] False positive rate < 15% (down from 28%)
- [ ] Mode 2 score improved 49 → 60+
- [ ] Graceful fallback if detection fails

### Integration
- [ ] `/run/security` endpoint emits framework_detected event
- [ ] SecurityAuditor filters checks by framework
- [ ] FixAdvisor generates framework-specific fixes
- [ ] Dashboard displays framework badge + confidence
- [ ] All 4 modes still work (no regressions)

### Documentation
- [ ] README updated with "Framework Detection" section
- [ ] Code docstrings complete
- [ ] Team trained (1-hour session)
- [ ] Architecture diagram updated (if needed)

### Testing
- [ ] 5 test APIs pass validation matrix (Phase 1.4)
- [ ] CI/CD pipeline passes
- [ ] E2E test for full `/run/security` flow passes
- [ ] Dashboard loads without errors
- [ ] Metrics meet acceptance criteria

---

## 📊 Success Metrics (After Sprint 1)

### Metric 1: Framework Detection Accuracy
- **Baseline**: N/A (not implemented)
- **Target**: ≥95% accuracy vs. manual inspection
- **Measure**: Test 5 APIs, 100 decisions total
- **Success**: ≥95 correct detections

### Metric 2: False Positive Reduction
- **Baseline**: 28% (Flask session on FastAPI)
- **Target**: 13% (−15 points)
- **Measure**: Run Mode 2 on KoCo, count inapplicable checks
- **Success**: ≤13% false positives

### Metric 3: Score Improvement (Mode 2)
- **Baseline**: 49/100 (V1 Gemini + false positives)
- **Target**: 60/100+ (V2 framework-aware)
- **Measure**: Run `/run/security` on KoCo, compare scores
- **Success**: Score ≥60

### Metric 4: Dashboard UX
- **Target**: Framework badge displayed + fixes labeled
- **Measure**: Manual UI review
- **Success**: CTO/QA approves design

### Metric 5: No Regressions
- **Target**: All 4 modes still work
- **Measure**: Run `/run/standard`, `/run/openapi`, `/run/sentinel`
- **Success**: All pass their existing tests

---

## 🚀 NEXT STEPS AFTER SPRINT 1

Once Sprint 1 is DONE, immediate next steps:

### Week 4: Production Pilot
```
□ Deploy to staging environment
□ Run against 3 real APIs (not test).
□ Validate framework detection
□ Collect feedback from users
□ Fix any issues found
```

### Week 5-6: Production Rollout
```
□ Deploy to production
□ Integrate with CI/CD pipeline (GitHub/GitLab)
□ Configure Slack notifications
□ Monitor for issues
```

### Month 2: Sprint 2-3 Planning
```
□ Start CVSS v3.1 scoring (SPRINT2_ACTION_PLAN.md — not ready yet)
□ Expand V2 tests to 20 checks (A08-A10 OWASP)
□ CWE mapping
```

### Month 3: Compliance Prep
```
□ Start Sprint 4: Compliance bundles
□ PCI-DSS 4.0 report generation
□ HIPAA controls audit trail
```

---

## 🔗 Resource Links

### Implementation
- Code templates: **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** Phases 1.1-1.3
- Tests: **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** Phase 1.4
- Full roadmap: **[TECHNICAL_ANALYSIS.md](./TECHNICAL_ANALYSIS.md)** § 7-8

### Standards
- OWASP coverage gaps: **[STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md)** § 1
- CVSS roadmap: **[STANDARDS_VALIDATION.md](./STANDARDS_VALIDATION.md)** § 2 + **[SPRINT1_ACTION_PLAN.md](./SPRINT1_ACTION_PLAN.md)** (deferred to Sprint 2)

### Decision Making
- Executive brief: **[EKENGUE_1PAGER.md](./EKENGUE_1PAGER.md)**
- Business case: **[EXECUTIVE_SUMMARY.md](./EXECUTIVE_SUMMARY.md)**

---

## 📋 Decision Checklist — Before Starting

**Approval Required?**

- [ ] **CTO/VP Engineering**: Approve €90k + 1 engineer assignment
- [ ] **Tech Lead**: Sign off on architecture (framework_detector + integration points)
- [ ] **Security Lead**: Accept OWASP 70% + 6-month roadmap to 95%
- [ ] **Finance**: Budget approved

**Risks Accepted?**

- [ ] Framework detection may need tuning on your specific stack (mitigate: manual override option)
- [ ] False positive rate remains ≥13% until Sprint 2 (mitigate: framework context helps)
- [ ] Timeline 6 months to full compliance (mitigate: can deploy partial capabilities earlier)

**Team Ready?**

- [ ] 1 backend engineer assigned (10h/wk minimum)
- [ ] 1 QA engineer for testing (10h/wk)
- [ ] Tech lead available for architecture review (5h/wk)
- [ ] Staging environment available for pilot

**Dependencies Clear?**

- [ ] No other major projects scheduled for this engineer (Sprint 1 is 1.5 weeks, focused)
- [ ] Repo access + branch protection rules understood
- [ ] CI/CD pipeline accessible
- [ ] 3-5 test APIs available (for testing framework detection)

---

## 🎯 GO/NO-GO Decision Logic

### **DECISION TREE**

```
Q1: Is annual budget ≥€90k available?
  NO  → DEFER until next fiscal year
  YES → Q2

Q2: Do you release APIs 2+ times per month?
  NO  → LOWER PRIORITY (but still valuable)
  YES → Q3

Q3: Do you handle customer data (payments, PII, health)?
  NO  → LOWER PRIORITY
  YES → Q4

Q4: Is team available (2 engineers, 1.5 weeks)?
  NO  → DEFER 1-2 months
  YES → Q5

Q5: Does security team accept 70% OWASP + roadmap?
  NO  → NEGOTIATE roadmap scope
  YES → GO ✅
```

---

## ✨ Success Story (Illustrative)

**"After 10 days of Sprint 1:"**

> "We deployed framework detection, and suddenly our security audit shifted from 49 to 60 points. The false positives (Flask checks on FastAPI) disappeared. Our CTO saw that EKENGUE now gives framework-specific fixes in Python instead of generic advice. We've saved our QA team 40 hours per sprint, and compliance is ready for the SOC2 audit next month."

---

## 📞 Questions? Escalation Path

1. **Technical questions**: Tag tech lead (architecture review)
2. **Business questions**: Tag CFO (ROI, timeline)
3. **Security questions**: Tag Head of Security (standards, compliance)
4. **Go/no-go decision**: CTO (final approval)

---

**Ready to start?** → Confirm ✅ at decision gate → Begin Week 1 setup tasks immediately.

**Any blockers?** → Escalate using path above.

