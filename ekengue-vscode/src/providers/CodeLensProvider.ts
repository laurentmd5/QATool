import * as vscode from 'vscode';
import { RouteDetector } from './RouteDetector';

export class CodeLensProvider implements vscode.CodeLensProvider {
  constructor(private routeDetector: RouteDetector) {}

  provideCodeLenses(document: vscode.TextDocument): vscode.CodeLens[] {
    const lenses: vscode.CodeLens[] = [];
    const routes = this.routeDetector.extractAll(document.getText());

    routes.forEach(route => {
      // Trouver la ligne contenant la route
      for (let i = 0; i < document.lineCount; i++) {
        const line = document.lineAt(i);
        if (
          line.text.includes(`@app.route`) ||
          line.text.includes(`path(`) ||
          line.text.includes(route.path)
        ) {
          const range = new vscode.Range(i, 0, i, 0);
          const cmd: vscode.Command = {
            title: `▶ Tester avec EKENGUE — ${route.method} ${route.path}`,
            command: 'ekengue.testRoute',
            arguments: [route.path, route.method]
          };
          lenses.push(new vscode.CodeLens(range, cmd));
          break;
        }
      }
    });

    return lenses;
  }
}
