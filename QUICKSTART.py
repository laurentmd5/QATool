#!/usr/bin/env python3
"""
Quick Start Guide - Gemini 3 Migration
Copie ces commandes dans PowerShell pour commencer immédiatement
"""

# ============================================================
# STEP 1: INSTALL NOUVELLE DÉPENDANCE (2 minutes)
# ============================================================

"""
# Windows PowerShell
pip install --upgrade --quiet google-genai

# Vérifier l'installation
python -c "from google import genai; print('✅ google-genai installé')"
"""

# ============================================================
# STEP 2: CONFIGURER L'API KEY (1 minute)
# ============================================================

"""
# Option A: Variable d'environnement (Recommandée)
$env:GEMINI_API_KEY = "AIzaSy..."  # Remplacer par votre vraie key

# Vérifier
echo $env:GEMINI_API_KEY

# Option B: Créer fichier .env à la racine (pour développement)
# Contenu:
# GEMINI_API_KEY=AIzaSy...
"""

# ============================================================
# STEP 3: VÉRIFIER LA MIGRATION (1 minute)
# ============================================================

"""
# Lancer le script de vérification automatique
python verify_migration.py

# Résultat attendu:
# ✅ MIGRATION VÉRIFIÉE AVEC SUCCÈS!
"""

# ============================================================
# STEP 4: TESTER AVEC CLI (5 minutes)
# ============================================================

"""
# Test simple (smoke test)
python main.py cli --preset smoke --url http://localhost:8000

# Audit complet de sécurité
python main.py cli --mode security --url http://localhost:8000

# Audit de performance
python main.py cli --mode performance --url http://localhost:8000

# Audit complet (tous les modes)
python main.py cli --mode comprehensive --url http://localhost:8000
"""

# ============================================================
# STEP 5: TESTER L'INTERFACE WEB (5 minutes)
# ============================================================

"""
# Lancer le serveur Web
python main.py web --port 7777

# Ouvrir le navigateur
# URL: http://localhost:7777

# Tester:
# 1. Générer un test plan
# 2. Lancer un audit de sécurité  
# 3. Demander un code fix (si une vulnérabilité est trouvée)
"""

# ============================================================
# STEP 6: VALIDER LES LOGS (2 minutes)
# ============================================================

"""
# Vérifier que les appels Gemini 3 réussissent
# Chercher dans les logs:
# - "Using model: gemini-3-flash-preview" ✅
# - Pas de "google.generativeai" ❌

# Exemple: Lancer avec logs verbeux
python -u main.py cli --preset smoke --url http://localhost:8000 2>&1 | findstr /C:"gemini" /C:"error"
"""

# ============================================================
# COMMANDS RAPIDES - COPIER/COLLER
# ============================================================

# Installation complète
#pip install --upgrade --quiet google-genai && python verify_migration.py

# Tester avec CLI
#$env:GEMINI_API_KEY = "YOUR_KEY_HERE"; python main.py cli --preset smoke --url http://localhost:8000

# Tester Web UI
#$env:GEMINI_API_KEY = "YOUR_KEY_HERE"; python main.py web --port 7777

# Tout vérifier
#python verify_migration.py && Write-Host "`n✅ Migration prête pour production!"

# ============================================================
# FICHIERS DE RÉFÉRENCE
# ============================================================

"""
CONSULTEZ CES FICHIERS POUR PLUS D'INFOS:

1. MIGRATION_COMPLETE.md
   - Checklist complète de migration
   - Détails techniques
   - Plan de test recommandé
   - Troubleshooting

2. GEMINI_3_MIGRATION.md  
   - Guide détaillé d'installation
   - Configuration de l'API key
   - Tests pas à pas
   - Rollback plan

3. MIGRATION_ANALYSIS.md
   - Analyse avant/après
   - Impact des changements
   - Architecture de la migration

4. verify_migration.py
   - Script de vérification automatique
   - Vérifie tous les fichiers
   - Confirme la migration réussie
"""

# ============================================================
# CHECKLIST
# ============================================================

"""
AVANT DE DÉPLOYER EN PRODUCTION:

✅ pip install google-genai réussi
✅ GEMINI_API_KEY configurée
✅ verify_migration.py: 13/13 checks passed
✅ CLI smoke test réussi
✅ Web UI fonctionne
✅ Audit de sécurité génère des résultats
✅ Logs montrent "gemini-3-flash-preview"
✅ Pas d'erreurs dans les logs
✅ Performance: ~30% plus rapide que Gemini 2.0
✅ Pas d'API errors liées au token/format
"""

# ============================================================
# HELP
# ============================================================

"""
ERREURS COURANTES?

1. "Module 'google' not found"
   → pip install -U google-genai

2. "API key not provided"
   → $env:GEMINI_API_KEY = "AIzaSy..."

3. "Model not found"
   → Vérifier que compte Google AI utilisé
   → Essayer "gemini-2.0-flash" temporairement

4. "Rate limit exceeded"
   → Réduire le nombre de requêtes
   → Attendre quelques minutes

Pour plus: Voir GEMINI_3_MIGRATION.md section Troubleshooting
"""

print(__doc__)
