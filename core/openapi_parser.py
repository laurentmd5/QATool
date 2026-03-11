#!/usr/bin/env python3
"""
core/openapi_parser.py
═════════════════════════════════════════════════════════════════════════════════
Parse une spec OpenAPI 3.x ou Swagger 2.x et génère un plan de test EKENGUE
complet, couvrant tous les endpoints documentés.

Supports:
  - OpenAPI 3.0+, Swagger 2.0
  - Auto-découverte des specs aux URLs courantes
  - Chargement depuis URL JSON/YAML, fichier local, ou dict Python
  - Génération de données de test réalistes depuis JSON Schema
  - Résolution de $ref récursive
  - Génération de plans de test en 3 niveaux : standard, thorough, security

Exemple de spec OpenAPI minimaliste (pour contexte):
  {
    "openapi": "3.0.0",
    "info": {"title": "Mon API", "version": "1.0.0"},
    "paths": {
      "/users": {
        "get": {
          "operationId": "listUsers",
          "summary": "Lister les utilisateurs",
          "responses": {
            "200": {
              "description": "OK",
              "content": {"application/json": {
                "schema": {"type": "array", "items": {"$ref": "#/components/schemas/User"}}
              }}
            }
          }
        },
        "post": {
          "summary": "Créer un utilisateur",
          "requestBody": {"content": {"application/json": {
            "schema": {"$ref": "#/components/schemas/UserCreate"}
          }}},
          "responses": {"201": {"description": "Created"}}
        }
      },
      "/users/{id}": {
        "get": {
          "summary": "Récupérer un utilisateur",
          "parameters": [{"name": "id", "in": "path", "required": true,
                         "schema": {"type": "integer"}}],
          "responses": {"200": {"description": "OK"},
                        "404": {"description": "Not found"}}
        }
      }
    },
    "components": {
      "schemas": {
        "User": {
          "type": "object",
          "properties": {
            "id": {"type": "integer"},
            "email": {"type": "string", "format": "email"},
            "name": {"type": "string"}
          },
          "required": ["id", "email"]
        },
        "UserCreate": {
          "type": "object",
          "properties": {
            "email": {"type": "string", "format": "email"},
            "password": {"type": "string", "minLength": 8}
          },
          "required": ["email", "password"]
        }
      }
    }
  }
"""

import json
import yaml
import re
import requests
from typing import Optional, Dict, List, Any, Union
from urllib.parse import urljoin
from pathlib import Path


# URLs courantes où les specs OpenAPI sont auto-exposées
COMMON_SPEC_URLS = [
    "/openapi.json",
    "/swagger.json",
    "/api/openapi.json",
    "/api/swagger.json",
    "/docs/openapi.json",
    "/v1/openapi.json",
    "/api/v1/openapi.json",
    "/v2/openapi.json",
    "/api/v2/openapi.json",
]

COMMON_YAML_URLS = [
    "/openapi.yaml",
    "/openapi.yml",
    "/swagger.yaml",
    "/swagger.yml",
    "/api/openapi.yaml",
]


class OpenAPILoadError(Exception):
    """Erreur lors du chargement d'une spec OpenAPI."""
    pass


class OpenAPIParser:
    """
    Parse une spec OpenAPI 3.x / Swagger 2.x depuis :
    - Une URL (auto-découverte ou explicite)
    - Un fichier local (.json ou .yaml/.yml)
    - Un dict Python déjà chargé
    
    Génère un plan de test EKENGUE complet compatible avec TestExecutor.
    """
    
    def __init__(self, base_url: str):
        """
        Initialise le parser.
        
        Args:
            base_url: URL de base de l'API (ex: http://localhost:5000)
        """
        self.base_url = base_url.rstrip("/")
        self._spec: Optional[Dict[str, Any]] = None
        self._spec_version: str = "3.0"  # "2.0" ou "3.0"
    
    # ── Chargement ────────────────────────────────────────────────────────────
    
    def load(self, spec_url: str) -> Dict[str, Any]:
        """
        Charge une spec OpenAPI de manière intelligente.
        
        Gère 3 cas :
          1. URL absolue (http:// ou https://)
             → Télécharge directement depuis cette URL
          2. Chemin relatif (commence par / en l'absence de http)
             → Combine avec self.base_url pour former une URL complète
          3. Chemin fichier local
             → Charge depuis le disque si le fichier existe
        
        Args:
            spec_url: URL absolue, chemin relatif, ou chemin fichier local
            
        Returns:
            Dict de la spec chargée
            
        Raises:
            OpenAPILoadError si ne peut pas charger
            FileNotFoundError si chemin invalide
        """
        import os
        
        # CAS 1 — URL absolue (http:// ou https://)
        if spec_url.startswith(('http://', 'https://')):
            return self.load_from_url(spec_url)
        
        # CAS 2 — Chemin relatif (commence par /)
        # Combiner avec base_url pour former une URL complète
        if spec_url.startswith('/') and self.base_url:
            full_url = urljoin(self.base_url, spec_url)
            try:
                return self.load_from_url(full_url)
            except OpenAPILoadError as e:
                # Si le chargement HTTP échoue ET le fichier existe localement,
                # essayer comme fichier local
                if os.path.exists(spec_url):
                    return self.load_from_file(spec_url)
                raise e
        
        # CAS 3 — Chemin fichier local (doit exister sur le disque)
        if os.path.exists(spec_url):
            return self.load_from_file(spec_url)
        
        # Aucun cas ne correspond → erreur claire
        raise OpenAPILoadError(
            f"Spec introuvable: '{spec_url}'. "
            f"Fournissez :"
            f"\n  - Une URL absolue (http://...)"
            f"\n  - Un chemin relatif avec base_url configurée"
            f"\n  - Un chemin fichier local valide ({spec_url})"
        )
    
    def auto_discover(self) -> Optional[str]:
        """
        Tente de découvrir automatiquement la spec OpenAPI.
        Testas les URLs courantes dans l'ordre.
        
        Ordre de tentative:
        1. URLs JSON courantes
        2. URLs YAML courantes
        3. Scraping de /docs ou /swagger-ui HTML si disponible
        
        Returns:
            URL trouvée (relative ou absolue) ou None si aucune spec trouvée.
        """
        urls_to_try = COMMON_SPEC_URLS + COMMON_YAML_URLS
        
        for relative_url in urls_to_try:
            url = urljoin(self.base_url, relative_url)
            try:
                resp = requests.get(url, timeout=3)
                if resp.status_code == 200:
                    # Valider que c'est du JSON/YAML valide
                    if relative_url.endswith(('.json', '.JSON')):
                        try:
                            resp.json()
                            self.load_from_url(url)
                            return relative_url
                        except:
                            continue
                    elif relative_url.endswith(('.yaml', '.yml', '.YAML', '.YML')):
                        try:
                            yaml.safe_load(resp.text)
                            self.load_from_url(url)
                            return relative_url
                        except:
                            continue
            except requests.RequestException:
                continue
        
        return None
    
    def load_from_url(self, url: str) -> Dict[str, Any]:
        """
        Charge la spec depuis une URL.
        Supporte JSON et YAML.
        
        Args:
            url: URL complète vers openapi.json ou openapi.yaml
            
        Returns:
            Le dict de la spec chargée
            
        Raises:
            OpenAPILoadError si le chargement échoue
        """
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            
            if url.endswith(('.yaml', '.yml', '.YAML', '.YML')):
                self._spec = yaml.safe_load(resp.text)
            else:
                self._spec = resp.json()
            
            # Déterminer la version
            self._spec_version = "2.0" if "swagger" in self._spec else "3.0"
            return self._spec
            
        except requests.exceptions.ConnectionError as e:
            raise OpenAPILoadError(f"Impossible de joindre le serveur à {url}: {str(e)[:100]}")
        except requests.exceptions.Timeout:
            raise OpenAPILoadError(f"Timeout en tentant de charger {url} (> 10 secondes)")
        except requests.exceptions.HTTPError as e:
            if hasattr(e, 'response'):
                raise OpenAPILoadError(f"Erreur HTTP {e.response.status_code} de {url}")
            raise OpenAPILoadError(f"Erreur HTTP: {e}")
        except requests.RequestException as e:
            raise OpenAPILoadError(f"Erreur réseau: {e}")
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            raise OpenAPILoadError(f"Erreur parsing la réponse de {url}: {str(e)[:100]}")
    
    def load_from_file(self, filepath: str) -> Dict[str, Any]:
        """
        Charge la spec depuis un fichier local .json / .yaml / .yml.
        
        Args:
            filepath: Chemin du fichier
            
        Returns:
            Le dict de la spec chargée
            
        Raises:
            OpenAPILoadError si le fichier n'existe pas ou est invalide
        """
        path = Path(filepath)
        if not path.exists():
            raise OpenAPILoadError(f"Fichier non trouvé: {filepath}")
        
        try:
            content = path.read_text(encoding='utf-8')
            
            if filepath.endswith(('.yaml', '.yml', '.YAML', '.YML')):
                self._spec = yaml.safe_load(content)
            elif filepath.endswith(('.json', '.JSON')):
                self._spec = json.loads(content)
            else:
                raise OpenAPILoadError(f"Format non reconnu: {filepath} (doit être .json, .yaml ou .yml)")
            
            self._spec_version = "2.0" if "swagger" in self._spec else "3.0"
            return self._spec
            
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            raise OpenAPILoadError(f"Erreur parsing {filepath}: {e}")
    
    def load_from_dict(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """
        Charge directement depuis un dict Python.
        
        Args:
            spec: Dict OpenAPI/Swagger
            
        Returns:
            Le dict de la spec
        """
        self._spec = spec
        self._spec_version = "2.0" if "swagger" in spec else "3.0"
        return spec
    
    # ── Analyse ────────────────────────────────────────────────────────────────
    
    def get_info(self) -> Dict[str, Any]:
        """
        Retourne les métadonnées de la spec.
        
        Returns:
            {
                "title": "Mon API",
                "version": "1.0.0",
                "description": "...",
                "endpoints_count": 12,
                "servers": ["http://localhost:5000"],
                "spec_version": "3.0"
            }
        """
        if not self._spec:
            raise OpenAPILoadError("Aucune spec chargée. Utilisez load_from_*() d'abord.")
        
        info = self._spec.get("info", {})
        endpoints_count = len(self._get_all_endpoints())
        
        # Récupérer les serveurs
        servers = []
        if self._spec_version == "3.0":
            for server in self._spec.get("servers", []):
                servers.append(server.get("url", ""))
        
        return {
            "title": info.get("title", "Untitled API"),
            "version": info.get("version", "Unknown"),
            "description": info.get("description", ""),
            "endpoints_count": endpoints_count,
            "servers": servers or [self.base_url],
            "spec_version": self._spec_version,
        }
    
    def _get_all_endpoints(self) -> List[tuple]:
        """
        Retourne tous les endpoints sous forme de (method, path) tuples.
        
        Returns:
            List de tuples (method, path)
        """
        endpoints = []
        
        if self._spec_version == "3.0":
            paths = self._spec.get("paths", {})
        else:  # Swagger 2.0
            paths = self._spec.get("paths", {})
        
        for path, path_item in paths.items():
            for method in ["get", "post", "put", "delete", "patch", "head", "options"]:
                if method in path_item:
                    endpoints.append((method.upper(), path))
        
        return endpoints
    
    def list_endpoints(self) -> List[Dict[str, Any]]:
        """
        Retourne tous les endpoints documentés avec tous les détails.
        
        Returns:
            Liste de dicts endpoint:
            {
                "method": "GET",
                "path": "/api/users",
                "operation_id": "list_users",
                "summary": "Lister les utilisateurs",
                "description": "...",
                "tags": ["users"],
                "parameters": [{"name": "id", "in": "path", "required": true, ...}],
                "request_body": {...},
                "responses": {"200": {...}, "404": {...}},
                "security": ["bearerAuth"],  #Alist of security scheme names
                "required_params": ["id"],
                "optional_params": ["filter", "limit"],
            }
        """
        if not self._spec:
            raise OpenAPILoadError("Aucune spec chargée.")
        
        endpoints = []
        paths = self._spec.get("paths", {})
        
        for path, path_item in paths.items():
            for method_name in ["get", "post", "put", "delete", "patch", "head", "options"]:
                if method_name not in path_item:
                    continue
                
                operation = path_item[method_name]
                
                # Paramètres
                parameters = operation.get("parameters", [])
                # Swagger 2.0: les params de path peuvent être au niveau path_item
                if self._spec_version == "2.0":
                    parameters.extend(path_item.get("parameters", []))
                
                required_params = [p["name"] for p in parameters if p.get("required")]
                optional_params = [p["name"] for p in parameters if not p.get("required")]
                
                # Security
                security_schemes = []
                op_security = operation.get("security", []) or self._spec.get("security", [])
                for sec_req in op_security:
                    security_schemes.extend(sec_req.keys())
                
                # Request body
                request_body = None
                if self._spec_version == "3.0":
                    rb = operation.get("requestBody", {})
                    if rb:
                        content = rb.get("content", {})
                        for content_type, content_spec in content.items():
                            request_body = {
                                "content_type": content_type,
                                "required": rb.get("required", False),
                                "schema": content_spec.get("schema", {})
                            }
                            break
                else:  # Swagger 2.0
                    # Paramètres de type "body"
                    for param in parameters:
                        if param.get("in") == "body":
                            request_body = {
                                "content_type": "application/json",
                                "required": param.get("required", False),
                                "schema": param.get("schema", {})
                            }
                            break
                
                # Responses
                responses = operation.get("responses", {})
                
                endpoints.append({
                    "method": method_name.upper(),
                    "path": path,
                    "operation_id": operation.get("operationId", f"{method_name}_{path.replace('/', '_')}"),
                    "summary": operation.get("summary", ""),
                    "description": operation.get("description", ""),
                    "tags": operation.get("tags", []),
                    "parameters": parameters,
                    "request_body": request_body,
                    "responses": responses,
                    "security": security_schemes,
                    "required_params": required_params,
                    "optional_params": optional_params,
                })
        
        return endpoints
    
    # ── Génération du plan de test ────────────────────────────────────────────
    
    def generate_test_plan(self, mode: str = "standard") -> Dict[str, Any]:
        """
        Génère un plan de test EKENGUE complet depuis la spec OpenAPI.
        Compatible avec le format attendu par TestExecutor.
        
        Modes supported:
          "standard"  → Tests fonctionnels happy path + cas d'erreur simples
          "thorough"  → Standard + edge cases + limites de paramètres
          "security"  → Orienté sécurité : auth manquante, injections, IDOR
        
        Returns:
            {
                "scenario_title": "Tests API — Mon API v1.0.0 (12 endpoints)",
                "description": "Plan généré auto depuis OpenAPI",
                "source": "openapi",
                "spec_info": {...},
                "mode": "standard",
                "steps": [
                    {"step": 1, "action": "GET_REQUEST", "endpoint": "/api/users", ...},
                    {"step": 2, "action": "CHECK_STATUS", "expected_status": 200, ...},
                    ...
                ]
            }
        """
        if not self._spec:
            raise OpenAPILoadError("Aucune spec chargée.")
        
        if mode not in ("standard", "thorough", "security"):
            mode = "standard"
        
        info = self.get_info()
        endpoints = self.list_endpoints()
        steps = []
        step_num = 1
        
        # Pour chaque endpoint
        for ep in endpoints:
            path = ep["path"]
            method = ep["method"]
            summary = ep["summary"] or f"{method} {path}"
            
            # ─ 1. REQUEST STEP ──────────────────────────────────────────────
            
            # Injecter les valeurs de path params
            concrete_path = path
            if ep["required_params"]:
                for param_name in ep["required_params"]:
                    param_obj = next((p for p in ep["parameters"] 
                                     if p.get("name") == param_name), None)
                    if param_obj and param_obj.get("in") == "path":
                        # Utiliser 1 pour les entiers, "test-value" pour les strings
                        value = 1 if param_obj.get("schema", {}).get("type") == "integer" else "1"
                        concrete_path = concrete_path.replace(f"{{{param_name}}}", str(value))
            
            # Générer le body de requête si POST/PUT/PATCH
            request_body_data = None
            if method in ("POST", "PUT", "PATCH") and ep["request_body"]:
                schema = ep["request_body"].get("schema", {})
                request_body_data = self._generate_test_data(schema)
            
            # ─ Déterminer les étapes de vérification ──────────────────────
            expected_status = self._get_expected_status(ep)
            
            success_response = ep["responses"].get(str(expected_status), {})
            if self._spec_version == "3.0":
                content = success_response.get("content", {})
                response_schema = content.get("application/json", {}).get("schema", {})
            else:
                response_schema = success_response.get("schema", {})
            
            # Déterminer le type de réponse attendu
            expected_type = None
            expected_keys = []
            if response_schema:
                expected_type = response_schema.get("type")
                if expected_type == "object":
                    expected_keys = response_schema.get("required", [])
            
            # ─ GÉNÉRER UNE SEULE ÉTAPE AUTONOME (pas REQUEST + CHECK séparées) ──
            step_request = {
                "step": step_num,
                "action": f"{method}_REQUEST",
                "endpoint": concrete_path,
                "description": f"{method} {path} — {summary}",
                "expected_status": expected_status,
                "requires_auth": bool(ep["security"]),
            }
            
            # Ajouter expected_type si applicable
            if expected_type == "array":
                step_request["expected_type"] = "array"
                step_request["description"] += " → expect array"
            elif expected_type == "object" and expected_keys:
                step_request["expected_type"] = "object"
                step_request["expected_keys"] = expected_keys
                step_request["description"] += f" → expect object with keys: {', '.join(expected_keys)}"
            
            if request_body_data:
                step_request["body"] = request_body_data
            
            steps.append(step_request)
            step_num += 1
            
            # ─ 4. Si paramètres path: tester avec ID invalide (404) ─────────
            if mode in ("thorough", "security") and any(
                p for p in ep["parameters"] if p.get("in") == "path"
            ):
                path_with_invalid = path.replace("{", "").replace("}", "")
                parts = path_with_invalid.split("/")
                parts[-1] = "99999"
                invalid_path = "/".join(parts)
                
                steps.append({
                    "step": step_num,
                    "action": f"{method}_REQUEST",
                    "endpoint": invalid_path,
                    "description": f"{method} {invalid_path} — Test with invalid ID",
                    "expected_status": 404,
                })
                step_num += 1
            
            # ─ 5. Mode SECURITY: tests d'auth et injection ────────────────
            if mode == "security":
                
                # 5a. Si endpoint protégé: test sans auth (401)
                if ep["security"]:
                    steps.append({
                        "step": step_num,
                        "action": f"{method}_REQUEST",
                        "endpoint": concrete_path,
                        "description": f"{method} {path} — Without authentication",
                        "expected_status": 401,
                        "skip_auth": True,
                    })
                    step_num += 1
                
                # 5b. Pour POST/PUT: test avec injection SQL simple
                if method in ("POST", "PUT") and ep["request_body"]:
                    payload_injection = {
                        "test_param": "' OR '1'='1",
                        "query": "admin'; DROP TABLE users; --"
                    }
                    steps.append({
                        "step": step_num,
                        "action": f"{method}_REQUEST",
                        "endpoint": concrete_path,
                        "body": payload_injection,
                        "description": f"{method} {path} — SQL injection test",
                        "expected_status": 400,
                    })
                    step_num += 1
        
        # ── Résumé du plan ──────────────────────────────────────────────────
        
        return {
            "scenario_title": f"Tests API — {info['title']} v{info['version']} ({len(endpoints)} endpoints)",
            "description": f"Plan de test généré automatiquement depuis spec OpenAPI {info['spec_version']}",
            "source": "openapi",
            "spec_info": info,
            "mode": mode,
            "generated_steps": step_num - 1,
            "endpoints_tested": len(endpoints),
            "steps": steps,
        }
    
    def _get_expected_status(self, endpoint: Dict[str, Any]) -> int:
        """
        Détermine le code HTTP attendu pour succès.
        Priorité: 200 > 201 > 204 > 2xx
        """
        responses = endpoint["responses"]
        method = endpoint["method"]
        
        # Swagger/OpenAPI: clés sont des strings
        for code in ["201", "200", "204"]:
            if code in responses:
                return int(code)
        
        # Sinon, chercher le premier 2xx
        for code_str in responses.keys():
            try:
                code = int(code_str)
                if 200 <= code < 300:
                    return code
            except ValueError:
                continue
        
        # Par défaut
        return 201 if method in ("POST", "PUT") else 200
    
    def _generate_test_data(self, schema: Dict[str, Any], max_depth: int = 5) -> Any:
        """
        Génère des données de test réalistes depuis un schema JSON Schema.
        
        Règles:
        - string → "test_value" ou format-specific
        - integer → 1
        - number → 1.0
        - boolean → True
        - array → [premier élément]
        - object → {propriétés requises}
        - $ref → résoudre depuis components/schemas
        
        Args:
            schema: Le schema JSON à générer
            max_depth: Profondeur max de résolution (éviter les boucles infinies)
            
        Returns:
            Données de test générées
        """
        if max_depth <= 0:
            return None
        
        # Résoudre $ref
        if "$ref" in schema:
            ref_schema = self._resolve_ref(schema["$ref"])
            return self._generate_test_data(ref_schema, max_depth - 1)
        
        # allOf, oneOf, anyOf: prendre le premier
        for comb_key in ["allOf", "oneOf", "anyOf"]:
            if comb_key in schema:
                return self._generate_test_data(schema[comb_key][0], max_depth - 1)
        
        schema_type = schema.get("type")
        
        if schema_type == "object":
            result = {}
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            
            # Générer les propriétés requises + un optionnel pour l'exemple
            for prop_name in list(required) + list(properties.keys())[:2]:
                if prop_name in properties:
                    result[prop_name] = self._generate_test_data(
                        properties[prop_name], max_depth - 1
                    )
            return result
        
        elif schema_type == "array":
            items_schema = schema.get("items", {})
            return [self._generate_test_data(items_schema, max_depth - 1)]
        
        elif schema_type == "string":
            # Format-specific
            fmt = schema.get("format", "")
            if fmt == "email":
                return "test@example.com"
            elif fmt == "date":
                return "2026-03-03"
            elif fmt == "date-time":
                return "2026-03-03T12:00:00Z"
            elif fmt == "uri" or fmt == "url":
                return "https://example.com"
            elif fmt == "uuid":
                return "550e8400-e29b-41d4-a716-446655440000"
            else:
                # Respecter min/max length
                min_len = schema.get("minLength", 1)
                return "x" * max(3, min_len)
        
        elif schema_type == "integer":
            return schema.get("minimum", 1)
        
        elif schema_type == "number":
            return float(schema.get("minimum", 1.0))
        
        elif schema_type == "boolean":
            return True
        
        # Fallback
        return None
    
    def _resolve_ref(self, ref: str) -> Dict[str, Any]:
        """
        Résout un $ref JSON Schema depuis la spec courante.
        
        Ex: "#/components/schemas/User" 
            → self._spec["components"]["schemas"]["User"]
        
        Args:
            ref: La référence ($ref value)
            
        Returns:
            Le schema résolu
        """
        if not ref.startswith("#/"):
            # Référence externe (non supportée ici)
            return {}
        
        parts = ref[2:].split("/")  # Enlever "#/"
        obj = self._spec
        
        for part in parts:
            if isinstance(obj, dict):
                obj = obj.get(part, {})
            else:
                return {}
        
        return obj or {}
