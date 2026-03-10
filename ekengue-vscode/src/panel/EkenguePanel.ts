import * as vscode from 'vscode';
import { EkengueClient } from '../api/EkengueClient';
import { ConfigLoader } from '../utils/configLoader';
import { getNonce } from '../utils/helpers';

export class EkenguePanel {
  public static readonly viewType = 'ekengue.panel';
  private readonly webview: vscode.Webview;
  private panel: vscode.WebviewPanel;
  private disposables: vscode.Disposable[] = [];

  constructor(
    extensionUri: vscode.Uri,
    private ekengueClient: EkengueClient,
    private configLoader: ConfigLoader
  ) {
    this.panel = vscode.window.createWebviewPanel(
      EkenguePanel.viewType,
      '⚡ EKENGUE — Mission Control',
      vscode.ViewColumn.Two,
      {
        enableScripts: true,
        localResourceRoots: [extensionUri],
        retainContextWhenHidden: true,
      }
    );

    this.webview = this.panel.webview;
    this.webview.html = this.getHtmlContent(extensionUri);

    // Gérer les messages du webview
    this.webview.onDidReceiveMessage(
      (message: any) => this.handleMessage(message),
      undefined,
      this.disposables
    );

    // Nettoyer à la fermeture
    this.panel.onDidDispose(() => this.dispose(), undefined, this.disposables);
  }

  private async handleMessage(message: any) {
    const { command, data } = message;

    switch (command) {
      case 'discover':
        const found = await this.ekengueClient.discover();
        this.webview.postMessage({
          type: 'discoverResult',
          success: found,
          serverUrl: this.ekengueClient.baseUrl
        });
        break;

      case 'runTest':
        await this.runTest(data);
        break;

      case 'openSettings':
        vscode.commands.executeCommand('workbench.action.openSettings', 'ekengue');
        break;
    }
  }

  private async runTest(data: any) {
    const { url, scenario, mode } = data;
    // Test exécutés via SSE depuis le backend
    this.webview.postMessage({
      type: 'testStarted',
      mode
    });
  }

  public testRoute(route: string, method: string = 'GET') {
    this.webview.postMessage({
      type: 'testRoute',
      route,
      method
    });
  }

  public reveal() {
    this.panel.reveal();
  }

  public dispose() {
    this.panel.dispose();
    this.disposables.forEach(d => d.dispose());
  }

  private getHtmlContent(extensionUri: vscode.Uri): string {
    const nonce = getNonce();

    return `<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>EKENGUE — Mission Control</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: #e0e0e0;
      background: #1e1e1e;
      padding: 16px;
    }
    .container { max-width: 800px; margin: 0 auto; }
    .header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 24px;
      padding-bottom: 16px;
      border-bottom: 1px solid #333;
    }
    .logo { font-size: 28px; }
    .title {
      font-size: 18px;
      font-weight: 600;
      color: #fff;
    }
    .status {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #999;
      margin-left: auto;
    }
    .status.connected { background: #4ade80; animation: pulse 2s infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
    
    .section {
      margin-bottom: 20px;
      padding: 16px;
      background: #252526;
      border-radius: 8px;
      border: 1px solid #333;
    }
    .section-title {
      font-size: 14px;
      font-weight: 600;
      color: #fff;
      margin-bottom: 12px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    
    input, select, textarea {
      width: 100%;
      padding: 8px;
      margin: 8px 0;
      background: #1e1e1e;
      border: 1px solid #444;
      color: #e0e0e0;
      border-radius: 4px;
      font-size: 12px;
    }
    input:focus, select:focus, textarea:focus {
      outline: none;
      border-color: #007acc;
      box-shadow: 0 0 0 2px rgba(0, 122, 204, 0.1);
    }
    
    button {
      padding: 8px 16px;
      background: #0e639c;
      color: white;
      border: none;
      border-radius: 4px;
      cursor: pointer;
      font-size: 12px;
      font-weight: 600;
      transition: background 0.2s;
    }
    button:hover { background: #1177bb; }
    button:disabled { background: #555; cursor: not-allowed; opacity: 0.6; }
    
    .button-group {
      display: flex;
      gap: 8px;
      margin-top: 12px;
    }
    
    .messages {
      max-height: 200px;
      overflow-y: auto;
      background: #0d0d0d;
      border: 1px solid #333;
      border-radius: 4px;
      padding: 8px;
      font-family: "Monaco", "Menlo", monospace;
      font-size: 11px;
    }
    .message { margin: 4px 0; padding: 4px; }
    .message.error { color: #f48771; }
    .message.success { color: #4ade80; }
    .message.info { color: #60a5fa; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div class="logo">⚡</div>
      <div>
        <div class="title">EKENGUE — Mission Control</div>
        <div style="font-size: 11px; color: #999;">Contrôle des tests et de la sécurité</div>
      </div>
      <div class="status" id="serverStatus"></div>
    </div>

    <div class="section">
      <div class="section-title">Serveur</div>
      <div id="serverInfo" style="font-size: 12px; color: #999; margin-bottom: 12px;">
        Vérification de la connexion au serveur...
      </div>
      <button onclick="discoverServer()">🔍 Découvrir le serveur</button>
    </div>

    <div class="section">
      <div class="section-title">Tests rapides</div>
      <input type="text" id="routeInput" placeholder="/api/users" value="/api/health" />
      <select id="methodSelect">
        <option value="GET">GET</option>
        <option value="POST">POST</option>
        <option value="PUT">PUT</option>
        <option value="DELETE">DELETE</option>
      </select>
      <div class="button-group">
        <button onclick="testRoute()" style="flex: 1">▶ Test cette route</button>
        <button onclick="testAll()" style="flex: 1">▶▶ Test complet</button>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Logs</div>
      <div class="messages" id="logMessages">
        <div class="message info">Prêt à fonctionner</div>
      </div>
    </div>
  </div>

  <script nonce="${nonce}">
    const vscode = acquireVsCodeApi();

    function log(msg, type = 'info') {
      const el = document.getElementById('logMessages');
      const msgEl = document.createElement('div');
      msgEl.className = 'message ' + type;
      msgEl.textContent = new Date().toLocaleTimeString() + ' ' + msg;
      el.appendChild(msgEl);
      el.scrollTop = el.scrollHeight;
    }

    function updateServerStatus(connected) {
      const statusEl = document.getElementById('serverStatus');
      const infoEl = document.getElementById('serverInfo');
      if (connected) {
        statusEl.classList.add('connected');
        infoEl.innerHTML = '✅ Connecté au serveur EKENGUE';
        infoEl.style.color = '#4ade80';
        log('Serveur EKENGUE trouvé', 'success');
      } else {
        statusEl.classList.remove('connected');
        infoEl.innerHTML = '❌ Serveur EKENGUE indisponible';
        infoEl.style.color = '#f48771';
        log('Serveur EKENGUE indisponible', 'error');
      }
    }

    function discoverServer() {
      log('Recherche du serveur EKENGUE...', 'info');
      vscode.postMessage({ command: 'discover', data: {} });
    }

    function testRoute() {
      const route = document.getElementById('routeInput').value;
      const method = document.getElementById('methodSelect').value;
      log(\`Test \${method} \${route}\`, 'info');
      vscode.postMessage({ command: 'runTest', data: { route, method, mode: 'test' } });
    }

    function testAll() {
      log('Lancement du test complet via EKENGUE...', 'info');
      vscode.postMessage({ command: 'runTest', data: { mode: 'full' } });
    }

    // Écouter les messages du backend
    window.addEventListener('message', event => {
      const { type, data } = event.data;
      if (type === 'discoverResult') {
        updateServerStatus(data.success);
      } else if (type === 'testStarted') {
        log(\`Test \${data.mode} lancé...\`, 'info');
      }
    });

    // Vérifier le serveur au démarrage
    setTimeout(() => discoverServer(), 500);
  </script>
</body>
</html>`;
  }
}
