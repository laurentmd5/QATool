import * as vscode from 'vscode';
import { EkenguePanel } from './panel/EkenguePanel';
import { CodeLensProvider } from './providers/CodeLensProvider';
import { EkengueClient } from './api/EkengueClient';
import { RouteDetector } from './providers/RouteDetector';
import { ConfigLoader } from './utils/configLoader';

let ekenguePanel: EkenguePanel | undefined;
let ekengueClient: EkengueClient;
let configLoader: ConfigLoader;

export function activate(context: vscode.ExtensionContext) {
  console.log('🚀 EKENGUE Extension activée');

  // Initialiser le config loader
  configLoader = new ConfigLoader();
  
  // Initialiser le client EKENGUE
  const config = vscode.workspace.getConfiguration('ekengue');
  const serverUrl = config.get<string>('serverUrl') || 'http://localhost:7777';
  ekengueClient = new EkengueClient(serverUrl);

  // Commande: Afficher le panneau principal
  const showPanelCmd = vscode.commands.registerCommand('ekengue.showPanel', () => {
    if (!ekenguePanel) {
      ekenguePanel = new EkenguePanel(context.extensionUri, ekengueClient, configLoader);
    }
    ekenguePanel.reveal();
  });
  context.subscriptions.push(showPanelCmd);

  // Commande: Découvrir le serveur
  const discoverCmd = vscode.commands.registerCommand('ekengue.discoverServer', async () => {
    const found = await ekengueClient.discover();
    if (found) {
      vscode.window.showInformationMessage(`✅ Serveur EKENGUE trouvé: ${ekengueClient.baseUrl}`);
    } else {
      vscode.window.showWarningMessage('❌ Serveur EKENGUE non trouvé');
    }
  });
  context.subscriptions.push(discoverCmd);

  // Commande: Tester une route
  const testRouteCmd = vscode.commands.registerCommand(
    'ekengue.testRoute',
    async (route: string, method: string = 'GET') => {
      if (!ekenguePanel) {
        ekenguePanel = new EkenguePanel(context.extensionUri, ekengueClient, configLoader);
      }
      ekenguePanel.reveal();
      ekenguePanel.testRoute(route, method);
    }
  );
  context.subscriptions.push(testRouteCmd);

  // CodeLens Provider pour détecter les routes
  const codeLensEnabled = vscode.workspace.getConfiguration('ekengue').get<boolean>('codeLensEnabled', true);
  if (codeLensEnabled) {
    const routeDetector = new RouteDetector();
    const codeLensProvider = new CodeLensProvider(routeDetector);
    
    const codeLensDisposable = vscode.languages.registerCodeLensProvider(
      { language: 'python' },
      codeLensProvider
    );
    context.subscriptions.push(codeLensDisposable);
    console.log('✅ CodeLens Provider enregistré');
  }

  // Vérifier la connexion au serveur au démarrage
  ekengueClient.discover().then((found: boolean) => {
    if (found) {
      console.log(`✅ Serveur EKENGUE connecté: ${ekengueClient.baseUrl}`);
    } else {
      console.warn('⚠️  Serveur EKENGUE indisponible (lancez: python main.py web)');
    }
  });

  console.log('✅ EKENGUE Extension complètement activée');
}

export function deactivate() {
  if (ekenguePanel) {
    ekenguePanel.dispose();
  }
  console.log('👋 EKENGUE Extension désactivée');
}
