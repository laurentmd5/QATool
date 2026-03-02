"""
Point d'entrée Flask pour le déploiement.
"""
from interfaces.web_ui import app

if __name__ == "__main__":
    app.run(debug=True)
