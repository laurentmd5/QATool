"""
Point d'entrée Flask pour le déploiement.
"""
import os
from interfaces.web_ui import app

if __name__ == "__main__":
    # Debug uniquement si FLASK_ENV=development (par défaut: False)
    debug_mode = os.getenv("FLASK_ENV", "production") == "development"
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
