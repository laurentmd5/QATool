# EKENGUE — VS Code Extension

Extension VS Code pour intégrer **EKENGUE QA Tool** directement dans votre IDE.

## 🎯 Fonctionnalités

- **⚡ CodeLens** : Cliquez « Tester » directement sur vos routes Flask/Django
- **👁 Panneau Mission Control** : Interface intégrée pour lancer les tests
- **🔍 Auto-découverte** : Détecte automatiquement les specs OpenAPI
- **📊 Streaming en temps réel** : Voir les résultats au fur et à mesure
- **🔐 Tests de sécurité** : Intégration avec les audits OWASP

## 📦 Installation

```bash
cd ekengue-vscode
npm install
npm run build
```

### Installation dans VS Code

1. Lancez VS Code
2. Appuyez sur **Ctrl+Shift+D** (ou Cmd+Shift+D sur Mac)
3. Cliquez sur « Run Extension »

Ou :

```bash
npm run package
code --install-extension ekengue-vscode-1.0.0.vsix
```

## 🚀 Utilisation

### 1. Démarrer le serveur EKENGUE

```bash
python main.py web
```

Le serveur sera disponible sur `http://localhost:7777`

### 2. Ouvrir Mission Control

- Appuyez sur **Ctrl+Shift+E** (ou Cmd+Shift+E)
- Ou : Commande Palette (Ctrl+Shift+P) → « EKENGUE: Mission Control »

### 3. Tests rapides avec CodeLens

Ouvrez un fichier Python contenant des routes :

```python
from flask import Flask
app = Flask(__name__)

@app.route("/api/users", methods=["GET"])
def list_users():
    return {"users": []}
```

Vous verrez **▶ Tester cette route** au-dessus de la route. Cliquez pour lancer le test immédiatement dans Mission Control.

## ⚙️ Configuration

Prefs dans `.vscode/settings.json` :

```json
{
  "ekengue.serverUrl": "http://localhost:7777",
  "ekengue.autoStartServer": false,
  "ekengue.pythonPath": "python",
  "ekengue.codeLensEnabled": true
}
```

## 📋 Fichiers

```
ekengue-vscode/
├── src/
│   ├── extension.ts              # Point d'entrée
│   ├── panel/
│   │   └── EkenguePanel.ts      # Panneau Webview
│   ├── providers/
│   │   ├── CodeLensProvider.ts  # CodeLens intégration
│   │   └── RouteDetector.ts     # Détecteur de routes Flask/Django
│   ├── api/
│   │   └── EkengueClient.ts     # Client HTTP/SSE
│   └── utils/
│       ├── configLoader.ts      # Lecture qa_gemini.yml
│       └── helpers.ts           # Utilitaires
├── package.json
├── tsconfig.json
└── README.md
```

## 🔧 Développement

Watcher TypeScript :

```bash
npm run watch
```

Lancer les tests :

```bash
npm test
```

## 📝 Notes

- L'extension détecte automatiquement Flask (`@app.route`) et Django (`path()`)
- CodeLens s'affiche en mode Python uniquement
- SSE est utilisé pour le streaming en temps réel
- Auto-restart du serveur si `ekengue.autoStartServer = true`

## 📞 Support

Pour les problèmes :

1. Vérifiez que `python main.py web` tourne sur le port 7777
2. Consultez les logs de VS Code (Afficher → Sortie → EKENGUE)
3. Vérifiez la configuration dans `.vscode/settings.json`

---

**Version: 1.0.0 — 3 mars 2026**
