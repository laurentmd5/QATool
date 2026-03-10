#!/bin/bash
# Security verification script for ekengue-vscode extension

echo "🔒 VÉRIFICATION DE SÉCURITÉ EKENGUE-VSCODE"
echo "=================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

errors=0

# Check 1: TypeScript syntax
echo "✓ Vérification 1: Syntaxe TypeScript..."
if ! npx tsc --noEmit 2>/dev/null; then
    echo -e "${RED}✗ Erreurs TypeScript détectées${NC}"
    errors=$((errors + 1))
else
    echo -e "${GREEN}✓ TypeScript OK${NC}"
fi
echo ""

# Check 2: package.json validity
echo "✓ Vérification 2: Validité JSON..."
if ! node -e "JSON.parse(require('fs').readFileSync('package.json', 'utf8'))" 2>/dev/null; then
    echo -e "${RED}✗ package.json invalide${NC}"
    errors=$((errors + 1))
else
    echo -e "${GREEN}✓ package.json valide${NC}"
fi
echo ""

# Check 3: Audit npm (report only, don't fail)
echo "✓ Vérification 3: Audit npm..."
npm audit --audit-level=moderate 2>&1 | tee audit.log
echo ""

# Check 4: File integrity
echo "✓ Vérification 4: Vérification des fichiers..."
required_files=(
    "src/extension.ts"
    "src/api/EkengueClient.ts"
    "src/panel/EkenguePanel.ts"
    "src/utils/configLoader.ts"
    "src/utils/helpers.ts"
    "src/providers/CodeLensProvider.ts"
    "src/providers/RouteDetector.ts"
    "tsconfig.json"
    "package.json"
)

for file in "${required_files[@]}"; do
    if [ ! -f "$file" ]; then
        echo -e "${RED}✗ Fichier manquant: $file${NC}"
        errors=$((errors + 1))
    fi
done

if [ $errors -eq 0 ]; then
    echo -e "${GREEN}✓ Tous les fichiers présents${NC}"
fi
echo ""

# Summary
echo "=================================="
if [ $errors -eq 0 ]; then
    echo -e "${GREEN}✅ VÉRIFICATION OK - PRÊT POUR BUILD${NC}"
    exit 0
else
    echo -e "${RED}❌ $errors ERREURS TROUVÉES${NC}"
    exit 1
fi
