"""
conftest.py - Configuration pytest pour les tests OpenAPI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Configure les chemins d'import pour accéder aux modules du projet.
"""

import sys
from pathlib import Path

# Ajouter le répertoire parent (QATool) au chemin d'import
# pour pouvoir importer depuis core/, interfaces/, etc.
sys.path.insert(0, str(Path(__file__).parent.parent))
