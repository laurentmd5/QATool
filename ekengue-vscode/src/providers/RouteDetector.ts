export interface Route {
  path: string;
  method: string;
}

export class RouteDetector {
  private flaskRouteRegex = /@app\.(?:route|get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)['"]\s*(?:,\s*methods\s*=\s*\[([^\]]+)\])?\s*\)/g;
  private djangoPathRegex = /path\s*\(\s*['"]([^'"]+)['"]\s*,\s*([^,)]+)\s*\)/g;

  extractAll(content: string): Route[] {
    const routes: Route[] = [];

    // Flask routes
    let match;
    this.flaskRouteRegex.lastIndex = 0;
    while ((match = this.flaskRouteRegex.exec(content)) !== null) {
      const path = match[1];
      const methods = match[2];
      const methodList = methods
        ? methods
            .split(',')
            .map((m: string) => m.trim().replace(/['"]/g, '').toUpperCase())
            .filter((m: string) => ['GET', 'POST', 'PUT', 'DELETE', 'PATCH'].includes(m))
        : ['GET'];

      methodList.forEach((method: string) => {
        routes.push({ path, method });
      });
    }

    // Django paths (basic detection)
    this.djangoPathRegex.lastIndex = 0;
    while ((match = this.djangoPathRegex.exec(content)) !== null) {
      const path = match[1];
      routes.push({ path, method: 'GET' }); // Django is mostly GET-centric in URL patterns
    }

    return routes;
  }
}
