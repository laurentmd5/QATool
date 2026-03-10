export class EkengueClient {
  baseUrl: string;

  constructor(baseUrl: string = 'http://localhost:7777') {
    this.baseUrl = baseUrl;
  }

  async discover(): Promise<boolean> {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 3000);
      const resp = await fetch(`${this.baseUrl}/health`, { signal: controller.signal });
      clearTimeout(timeoutId);
      return resp.ok;
    } catch (e) {
      return false;
    }
  }

  async discoverOpenAPI(url: string): Promise<any> {
    try {
      const resp = await fetch(
        `${this.baseUrl}/openapi/discover?url=${encodeURIComponent(url)}`
      );
      return resp.json();
    } catch (e) {
      return { found: false };
    }
  }

  async runTest(params: {
    url: string;
    mode: 'standard' | 'security' | 'sentinel' | 'openapi';
    scenario?: string;
    spec_url?: string;
    test_mode?: string;
    key?: string;
  }): Promise<EventSource> {
    const query = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== null) {
        query.set(k, String(v));
      }
    }

    const endpoint =
      params.mode === 'openapi' ? '/run/openapi' : `/run/${params.mode}`;
    const url = `${this.baseUrl}${endpoint}?${query}`;
    
    return new EventSource(url);
  }

  async getHistory(baseUrl: string, mode: string): Promise<any[]> {
    try {
      const resp = await fetch(
        `${this.baseUrl}/history?url=${encodeURIComponent(baseUrl)}&mode=${mode}`
      );
      return resp.json();
    } catch (e) {
      return [];
    }
  }
}
