import * as vscode from 'vscode';
import * as fs from 'fs';
import * as path from 'path';

export interface QAConfig {
  app?: {
    url?: string;
    name?: string;
  };
  gemini?: {
    api_key?: string;
  };
  openapi?: {
    spec_url?: string;
    test_mode?: 'standard' | 'thorough' | 'security';
    enrich_with_gemini?: boolean;
  };
  auth?: {
    type?: string;
  };
}

export class ConfigLoader {
  private config: QAConfig | null = null;

  async loadConfig(): Promise<QAConfig> {
    const workspace = vscode.workspace.workspaceFolders?.[0];
    if (!workspace) return {};

    const configPath = path.join(workspace.uri.fsPath, 'qa_gemini.yml');
    
    try {
      if (fs.existsSync(configPath)) {
        const content = fs.readFileSync(configPath, 'utf-8');
        // Simple YAML parsing (in production, use a YAML library)
        this.config = this.parseYaml(content);
      }
    } catch (e) {
      console.warn('Error loading config:', e);
    }

    return this.config || {};
  }

  private parseYaml(content: string): QAConfig {
    // Très basique, just extract certains paramètres clés
    const config: QAConfig = {};

    const appMatch = content.match(/^app:\s*\n([\s\S]*?)(?=\n\w|$)/m);
    if (appMatch) {
      config.app = {
        url: (appMatch[1].match(/url:\s*(.+)/)?.[1] || '').trim(),
        name: (appMatch[1].match(/name:\s*(.+)/)?.[1] || '').trim(),
      };
    }

    const geminMatch = content.match(/^gemini:\s*\n([\s\S]*?)(?=\n\w|$)/m);
    if (geminMatch) {
      config.gemini = {
        api_key: (geminMatch[1].match(/api_key:\s*(.+)/)?.[1] || '').trim(),
      };
    }

    config.openapi = {
      spec_url: (content.match(/spec_url:\s*(.+)/)?.[1] || '').trim() || undefined,
      test_mode: (content.match(/test_mode:\s*(\w+)/)?.[1] as any) || 'standard',
      enrich_with_gemini: content.includes('enrich_with_gemini: true'),
    };

    return config;
  }

  getAppUrl(): string | undefined {
    return this.config?.app?.url;
  }

  getOpenAPiConfig() {
    return this.config?.openapi;
  }
}
