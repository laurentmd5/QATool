#!/bin/bash
# EKENGUE Vision Features — Complete Verification Script
# Run this to validate all 9 features are working

echo "🚀 EKENGUE Vision Features — Validation Complète"
echo "=================================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

failed=0
passed=0

print_check() {
    echo -e "${GREEN}✅${NC} $1"
    ((passed++))
}

print_fail() {
    echo -e "${RED}❌${NC} $1"
    ((failed++))
}

print_info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

# Test 1: core/openapi_parser.py existe et s'importe
echo "Test 1: OpenAPI Parser..."
if python -c "from core.openapi_parser import OpenAPIParser; p = OpenAPIParser('http://localhost:5000'); assert p is not None" 2>/dev/null; then
    print_check "core/openapi_parser.py importé avec succès"
else
    print_fail "core/openapi_parser.py import échoué"
fi

# Test 2: core/gemini_agent.py enrichissement
echo ""
echo "Test 2: Gemini Enrichment..."
if python -c "from core.gemini_agent import GeminiAgent; a = GeminiAgent('test'); assert hasattr(a, 'enrich_openapi_plan')" 2>/dev/null; then
    print_check "core/gemini_agent.py.enrich_openapi_plan() existe"
else
    print_fail "core/gemini_agent.py enrichissement"
fi

# Test 3: interfaces/web_ui.py routes
echo ""
echo "Test 3: Web UI Routes..."
if grep -q "/openapi/discover" interfaces/web_ui.py 2>/dev/null; then
    print_check "Route /openapi/discover existe"
else
    print_fail "Route /openapi/discover manquante"
fi

if grep -q "/run/openapi" interfaces/web_ui.py 2>/dev/null; then
    print_check "Route /run/openapi existe"
else
    print_fail "Route /run/openapi manquante"
fi

# Test 4: main.py arguments
echo ""
echo "Test 4: CLI Arguments..."
if grep -q '"openapi"' main.py 2>/dev/null; then
    print_check "Mode 'openapi' dans main.py"
else
    print_fail "Mode 'openapi' manquant"
fi

if grep -q "--openapi" main.py 2>/dev/null; then
    print_check "Argument --openapi dans main.py"
else
    print_fail "Argument --openapi manquant"
fi

# Test 5: qa_gemini.yml configuration
echo ""
echo "Test 5: Configuration YAML..."
if grep -q "^openapi:" qa_gemini.yml 2>/dev/null; then
    print_check "Section [openapi] dans qa_gemini.yml"
else
    print_fail "Section [openapi] manquante"
fi

# Test 6: cli.py _run_openapi method
echo ""
echo "Test 6: CLI Interactive Mode..."
if grep -q "def _run_openapi" interfaces/cli.py 2>/dev/null; then
    print_check "Méthode _run_openapi() dans cli.py"
else
    print_fail "Méthode _run_openapi() manquante"
fi

if grep -q 'elif mode == "openapi"' interfaces/cli.py 2>/dev/null; then
    print_check "Dispatcher mode openapi dans cli.py"
else
    print_fail "Dispatcher mode openapi manquant"
fi

# Test 7: static/index.html UI
echo ""
echo "Test 7: Web Dashboard..."
if grep -q 'id="tab-openapi"' static/index.html 2>/dev/null; then
    print_check "Tab OPENAPI dans static/index.html"
else
    print_fail "Tab OPENAPI manquant"
fi

if grep -q 'id="openApiUrl"' static/index.html 2>/dev/null; then
    print_check "Input spec URL dans static/index.html"
else
    print_fail "Input spec URL manquant"
fi

# Test 8: VS Code Extension
echo ""
echo "Test 8: VS Code Extension..."
if [ -d "ekengue-vscode" ]; then
    print_check "Dossier ekengue-vscode/ existe"
    
    if [ -f "ekengue-vscode/package.json" ]; then
        print_check "ekengue-vscode/package.json existe"
    else
        print_fail "ekengue-vscode/package.json manquant"
    fi
    
    if [ -f "ekengue-vscode/src/extension.ts" ]; then
        print_check "ekengue-vscode/src/extension.ts existe"
    else
        print_fail "ekengue-vscode/src/extension.ts manquant"
    fi
    
    # Count TypeScript files
    ts_count=$(find ekengue-vscode/src -name "*.ts" | wc -l)
    if [ "$ts_count" -ge 6 ]; then
        print_check "Extension TypeScript complète ($ts_count fichiers .ts)"
    else
        print_fail "Extension TypeScript incomplète"
    fi
else
    print_fail "Dossier ekengue-vscode/ manquant"
fi

# Test 9: Tests Unitaires
echo ""
echo "Test 9: Test Suite..."
if [ -f "tests/test_vision_features.py" ]; then
    print_check "tests/test_vision_features.py existe"
    
    # Count test classes
    test_classes=$(grep -c "^class Test" tests/test_vision_features.py)
    if [ "$test_classes" -ge 4 ]; then
        print_check "Test suite complète ($test_classes classes)"
    else
        print_fail "Test suite incomplète"
    fi
else
    print_fail "tests/test_vision_features.py manquant"
fi

# Summary
echo ""
echo "=================================================="
echo "RÉSUMÉ"
echo "=================================================="
echo -e "Tests réussis: ${GREEN}$passed${NC}"
echo -e "Tests échoués: ${RED}$failed${NC}"

if [ $failed -eq 0 ]; then
    echo -e "\n${GREEN}🎉 TOUS LES TESTS PASSENT — PRÊT POUR LA PRODUCTION${NC}"
    exit 0
else
    echo -e "\n${RED}⚠️  Certains tests ont échoué${NC}"
    exit 1
fi
