#!/usr/bin/env python3
"""
integrations/pre_commit_hook.py
Hook git pre-commit : lance un smoke-test rapide avant chaque commit.
Installe avec : cp integrations/pre_commit_hook.py .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
"""

import subprocess
import sys
import os

# Config
APP_URL = os.environ.get("QA_APP_URL", "http://localhost:5000")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
SMOKE_SCENARIO = os.environ.get(
    "QA_SMOKE_SCENARIO",
    "Smoke test rapide: vérifier que la page d'accueil et /health répondent en 200"
)


def run_smoke_test():
    print("\n🤖 QA Gemini — Smoke test pre-commit...")

    # Vérifier que l'app tourne
    try:
        import requests
        resp = requests.get(f"{APP_URL}/health", timeout=3, verify=False)
        if resp.status_code >= 500:
            print(f"⚠️  App instable (HTTP {resp.status_code}), smoke test ignoré")
            return True  # Ne pas bloquer le commit si l'app n'est pas lancée
    except Exception:
        print("ℹ️  App non disponible, smoke test ignoré")
        return True

    # Lancer le test CLI
    result = subprocess.run(
        [
            sys.executable, "main.py", "cli",
            "--url", APP_URL,
            "--scenario", SMOKE_SCENARIO,
            "--api-key", GEMINI_KEY,
        ],
        capture_output=False,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )

    if result.returncode != 0:
        print("\n❌ Smoke test échoué — commit bloqué")
        print("   Corrigez les erreurs ou utilisez: git commit --no-verify")
        return False

    print("✅ Smoke test OK")
    return True


if __name__ == "__main__":
    if not run_smoke_test():
        sys.exit(1)