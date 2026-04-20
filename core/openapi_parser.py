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

# Schema validation imports
from jsonschema import Draft7Validator, ValidationError


# URLs courantes où les specs OpenAPI sont auto-exposées
# PRIORITÉ: drf_yasg (Django REST Framework) patterns en PREMIER
COMMON_SPEC_URLS = [
    # drf_yasg (Django REST Framework with Swagger/OpenAPI) — TESTED FIRST
    "/api/docs/?format=openapi",
    "/docs/?format=openapi",
    "/api/redoc/?format=openapi",
    "/swagger-ui/?format=openapi",
    # Standard OpenAPI patterns
    "/openapi.json",
    "/swagger.json",
    "/api/openapi.json",
    "/api/swagger.json",
    "/docs/openapi.json",
    "/v1/openapi.json",
    "/api/v1/openapi.json",
    "/v2/openapi.json",
    "/api/v2/openapi.json",
    "/api/schema/",
    "/api/schema.json",
    "/schema/",
    "/schema.json",
    "/swagger/?format=openapi",
    "/api-docs/",
    "/api/docs/openapi.json",
    "/api/v1/schema/",
    "/api/v2/schema/",
    "/docs/schema/",
    # FastAPI
    "/openapi.json.json",
    # Additional common patterns
    "/api/?format=openapi",
]

COMMON_YAML_URLS = [
    "/openapi.yaml",
    "/openapi.yml",
    "/swagger.yaml",
    "/swagger.yml",
    "/api/openapi.yaml",
    "/api/schema.yaml",
    "/schema.yaml",
    "/api/v1/schema.yaml",
    "/api/v2/schema.yaml",
    "/docs/schema.yaml",
    "/api/docs/openapi.yaml",
    "/api/v1/openapi.yaml",
    "/api/v2/openapi.yaml",
]


class OpenAPILoadError(Exception):
    """Erreur lors du chargement d'une spec OpenAPI."""
    pass


# ═══════════════════════════════════════════════════════════════════════
#        OPENAPI RESPONSE SCHEMA VALIDATOR - TASK 5
# ═══════════════════════════════════════════════════════════════════════

class OpenAPIResponseValidator:
    """
    Valide les réponses HTTP contre les schémas OpenAPI définis.
    Détecte les breaking changes et divergences de réponse.
    """
    
    def __init__(self, spec: Dict[str, Any]):
        """
        Initialise le validateur avec une spec OpenAPI.
        
        Args:
            spec: Spec OpenAPI complète (dict)
        """
        self.spec = spec
        self.schemas = spec.get("components", {}).get("schemas", {})
    
    def validate_response(self, response_data: Any, expected_schema: Dict) -> Dict[str, Any]:
        """
        Valide une réponse contre le schéma attendu.
        
        Args:
            response_data: Objet réponse (dict ou list)
            expected_schema: Schéma OpenAPI attendu (avec possibles $ref)
            
        Returns:
            {
                "valid": True/False,
                "errors": [
                    {
                        "path": ["field", "subfield"],
                        "message": "Error description",
                        "validator": "type",
                        "expected": "string"
                    }
                ]
            }
        """
        # Résoudre tous les $ref récursivement
        resolved_schema = self._resolve_schema(expected_schema.copy())
        
        try:
            # Utiliser jsonschema pour valider
            validator = Draft7Validator(resolved_schema)
            validator.validate(response_data)
            return {"valid": True, "errors": []}
        
        except ValidationError:
            errors = []
            for error in validator.iter_errors(response_data):
                errors.append({
                    "path": list(error.path),
                    "message": error.message,
                    "validator": error.validator,
                    "expected": error.validator_value
                })
            
            return {"valid": False, "errors": errors}
    
    def _resolve_schema(self, schema: Dict) -> Dict:
        """
        Résout les $ref dans un schéma de manière récursive.
        
        Args:
            schema: Schéma potentiellement contenant des $ref
            
        Returns:
            Schéma avec tous les $ref résolus
        """
        if not isinstance(schema, dict):
            return schema
        
        # Gérer les $ref au niveau root
        if "$ref" in schema:
            ref_path = schema.get("$ref", "")
            if ref_path.startswith("#/components/schemas/"):
                schema_name = ref_path.split("/")[-1]
                ref_schema = self.schemas.get(schema_name, {})
                return self._resolve_schema(ref_schema.copy())
        
        # Résoudre récursivement dans les propriétés
        if "properties" in schema and isinstance(schema["properties"], dict):
            schema["properties"] = {
                key: self._resolve_schema(prop.copy())
                for key, prop in schema["properties"].items()
            }
        
        # Résoudre dans les items (pour arrays)
        if "items" in schema:
            schema["items"] = self._resolve_schema(schema["items"].copy())
        
        # Résoudre dans anyOf, oneOf, allOf
        for keyword in ["anyOf", "oneOf", "allOf"]:
            if keyword in schema and isinstance(schema[keyword], list):
                schema[keyword] = [self._resolve_schema(s.copy()) for s in schema[keyword]]
        
        return schema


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
            base_url: URL de base de l'API (ex: http://localhost:8000)
        """
        self.base_url = base_url.rstrip("/")
        self._spec: Optional[Dict[str, Any]] = None
        self._spec_version: str = "3.0"  # "2.0" ou "3.0"
    
    def _get_base_path(self) -> str:
        """
        Retourne le basePath Swagger 2.0 normalisé.
        
        Swagger 2.0 sépare basePath + paths :
          basePath = "/api"
          paths = {"/calendar/events/": ...}
          → URL réelle = /api/calendar/events/
        
        OpenAPI 3.0 n'a pas de basePath (utilise servers[].url).
        """
        if self._spec_version == "2.0":
            base = self._spec.get("basePath", "") if self._spec else ""
            if base and base != "/":
                return base.rstrip("/")
        return ""
    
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
        
        Timeout: 3 secondes par tentative
        Une seule tentative par URL
        Temps total max: ~105 secondes (35 URLs × 3s)
        
        Ordre de tentative:
        1. URLs JSON courantes
        2. URLs YAML courantes
        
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
                    else:
                        # Certains endpoints OpenAPI ne terminent pas par .json/.yaml
                        try:
                            resp.json()
                            self.load_from_url(url)
                            return relative_url
                        except Exception:
                            try:
                                yaml.safe_load(resp.text)
                                self.load_from_url(url)
                                return relative_url
                            except Exception:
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
        base_path = self._get_base_path()
        
        for path, path_item in paths.items():
            for method_name in ["get", "post", "put", "delete", "patch", "head", "options"]:
                if method_name not in path_item:
                    continue
                
                operation = path_item[method_name]
                
                # Fix Blocage 3: Create a COPY of parameters to avoid mutation
                parameters = list(operation.get("parameters", []))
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
                
                # Request body (support both OpenAPI 3.0 and Swagger 2.0)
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
                            schema = param.get("schema", {})
                            # Résoudre $ref si nécessaire
                            if "$ref" in schema:
                                schema = self._resolve_ref(schema["$ref"])
                            request_body = {
                                "content_type": "application/json",
                                "required": param.get("required", False),
                                "schema": schema
                            }
                            break
                
                # Responses
                responses = operation.get("responses", {})
                
                # Apply basePath to the path
                full_path = base_path + path if base_path else path
                
                endpoints.append({
                    "method": method_name.upper(),
                    "path": full_path,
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
    
    def _deduplicate_endpoints(self, endpoints: list) -> list:
        """
        Supprime les endpoints dupliqués dans une spec DRF.
        
        Stratégie corrigée (deux passages):
          1. Premier passage: collecter tous les paths /api/... (versions canoniques)
          2. Deuxième passage: itérer tous les endpoints, préférer /api/ si elle existe
        
        Exemple DRF dupliqué :
          /api/calendar/events/   ← TOUJOURS GARDER (plus spécifique)
          /calendar/events/       ← IGNORER (doublon sans préfixe)
        
        Args:
            endpoints: Liste des endpoints extraits de la spec
            
        Returns:
            list: Endpoints dédupliqués (sans doublons)
        """
        # PASSAGE 1: Collecter tous les chemins /api/... en clés normalisées
        api_paths = {}  # key (normalized) → endpoint avec /api/
        for ep in endpoints:
            if '/api/' in ep['path']:
                normalized = ep['path']
                # Normaliser : retirer les préfixes /api/vX pour comparaison
                for prefix in ['/api/v1', '/api/v2', '/api']:
                    if ep['path'].startswith(prefix + '/'):
                        normalized = ep['path'][len(prefix):]
                        break
                
                key = f"{ep['method']}:{normalized}"
                api_paths[key] = ep  # Mémoriser cette version /api/
        
        # PASSAGE 2: Itérer tous les endpoints, préférer /api/ quand disponible
        result = []
        seen = set()  # Track normalized keys déjà traités
        
        for ep in endpoints:
            path = ep['path']
            method = ep['method']
            
            # Normaliser pour comparaison
            normalized = path
            for prefix in ['/api/v1', '/api/v2', '/api', '/v1', '/v2']:
                if path.startswith(prefix + '/'):
                    normalized = path[len(prefix):]
                    break
            
            key = f"{method}:{normalized}"
            
            # Skip si déjà vu cette clé normalisée
            if key in seen:
                continue
            
            seen.add(key)
            
            # Préférer la version /api/ si elle existe
            if key in api_paths:
                result.append(api_paths[key])
            else:
                # Pas de version /api/, utiliser celle-ci
                result.append(ep)
        
        return result
    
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
        
        # Déduplication (specs DRF qui exposent /api/... ET /...)
        original_count = len(endpoints)
        endpoints = self._deduplicate_endpoints(endpoints)
        if len(endpoints) < original_count:
            deduplicated = original_count - len(endpoints)
            # Log optionnel pour diagnostic
            print(f"[OpenAPIParser] Déduplication: {original_count} → {len(endpoints)} endpoints ({deduplicated} doublons supprimés)")
        
        steps = []
        step_num = 1
        
        # Pour chaque endpoint
        for ep in endpoints:
            path = ep["path"]
            method = ep["method"]
            summary = ep["summary"] or f"{method} {path}"
            
            # ─ 1. REQUEST STEP ──────────────────────────────────────────────
            
            # Définir l'endpoint avec les path params inchangés
            # pour permettre le context carry dynamique via TestExecutor
            endpoint = path

            # NOTE: Les path params restent sous forme '{id}' et sont résolus
            # au runtime par ContextStore dans TestExecutor._handle_request.
            
            # Détecter les endpoints multipart (upload de fichier)
            is_multipart = False
            if ep["request_body"]:
                ct = ep["request_body"].get("content_type", "")
                if "multipart" in ct or "octet-stream" in ct:
                    is_multipart = True
            
            # Générer le body de requête si POST/PUT/PATCH (sauf multipart)
            request_body_data = None
            if method in ("POST", "PUT", "PATCH") and ep["request_body"] and not is_multipart:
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
            
            # ─ FIX: Endpoints singleton (/me/, /profile/, /self/, /current/) ────
            # retournent un objet unique, pas une liste paginée
            # Ne pas attendre les clés de pagination (count, results)
            is_singleton_endpoint = any(
                seg in path.lower()
                for seg in ['/me', '/profile', '/self', '/current']
            )
            if is_singleton_endpoint and expected_type == "object":
                # Endpoints singleton retournent un objet, pas un array
                # et n'ont pas count/results
                expected_keys = []
                expected_type = "object"  # Garder l'objet, mais pas de keys requises
            
            # ─ GÉNÉRER UNE SEULE ÉTAPE AUTONOME (pas REQUEST + CHECK séparées) ──
            step_request = {
                "step": step_num,
                "action": f"{method}_REQUEST",
                "endpoint": endpoint,
                "description": f"{method} {path} — {summary}",
                "expected_status": expected_status,
                "requires_auth": bool(ep["security"]),
            }
            
            # Si endpoint multipart : marquer pour SKIP propre
            if is_multipart:
                step_request["skip_reason"] = "multipart_file_upload"
                step_request["expected_status"] = 422  # On ne peut pas fournir un fichier
                step_request["description"] += " [SKIP: file upload]"
            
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
                        "endpoint": endpoint,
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
                        "endpoint": endpoint,
                        "body": payload_injection,
                        "description": f"{method} {path} — SQL injection test",
                        "expected_status": 400,
                    })
                    step_num += 1
        
        # ── Résumé du plan ──────────────────────────────────────────────────
        
        # Propager le skip pour les dépendants de resources multipart skippées
        skipped_resources = set()
        for step in steps:
            if step.get('skip_reason') == 'multipart_file_upload':
                endpoint = step.get('endpoint', '')
                segments = [s for s in endpoint.split('/') if s and not s.startswith('{')]
                if segments:
                    resource = segments[-1].rstrip('s')
                    if resource:
                        skipped_resources.add(resource)

        for step in steps:
            endpoint = step.get('endpoint', '')
            for resource in skipped_resources:
                if f'{{{resource}_id}}' in endpoint or f'{{{resource}}}' in endpoint:
                    if not step.get('skip_reason'):
                        step['skip_reason'] = 'dependency_not_created'
                        step['description'] = step.get('description', '') + f' [SKIP: {resource} jamais créé]'

        # Réordonner les steps pour assurer l'ordonnancement correct
        steps = self._sort_steps(steps)
        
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
    
    def _sort_steps(self, steps: list) -> list:
        """
        Réordonne les steps en respectant les dépendances de ressources.
        
        Règles :
        1. Au sein d'une même ressource (même préfixe de path),
           toujours dans cet ordre :
             - GET sans path param  (lecture liste)
             - POST sans path param (création — génère un ID)
             - GET avec path param  (lecture d'un item créé)
             - PUT/PATCH avec path param (modification)
        
        2. Entre ressources : conserver l'ordre de la spec
        
        3. **CRITIQUE** : Tous les DELETE à la FIN ABSOLUE du plan
           car les DELETEs supprimaient des ressources dont dépendaient
           les CREATEs suivants (ex: DELETE /calendars/ avant POST /events/)
        
        Args:
            steps: Liste des steps générées
            
        Returns:
            Liste des steps réordonnée
        """
        METHOD_PRIORITY = {
            'GET_REQUEST': 0,
            'POST_REQUEST': 1,
            'PUT_REQUEST': 2,
            'PATCH_REQUEST': 2,
            'DELETE_REQUEST': 10,  # Sera ignoré ici, géré séparément
        }

        def resource_base(endpoint: str) -> str:
            """Extrait le préfixe de ressource d'un endpoint.
            /api/v1/users/{user_id} → /api/v1/users
            /api/v1/users/commercials → /api/v1/users
            /api/v1/users → /api/v1/users
            /api/calendar/events/range/ → /api/calendar/events/range (preserve path for grouping)
            """
            parts = endpoint.rstrip('/').split('/')
            base_parts = []
            for part in parts:
                if part.startswith('{') and part.endswith('}'):
                    break  # Arrêter au premier path param
                base_parts.append(part)
            return '/'.join(base_parts)

        def step_sort_key(indexed_step):
            original_index, step = indexed_step
            action = step.get('action', '')
            endpoint = step.get('endpoint', '')
            has_path_param = '{' in endpoint
            method_order = METHOD_PRIORITY.get(action, 5)
            # Pénalité pour les path params (item spécifique après liste)
            param_penalty = 1 if has_path_param else 0
            # Clé : (ordre méthode + pénalité param, index original)
            return (method_order + param_penalty, original_index)

        # Grouper par ressource de base
        from collections import defaultdict
        resource_groups = defaultdict(list)
        resource_order = []  # Préserver l'ordre des groupes

        for i, step in enumerate(steps):
            endpoint = step.get('endpoint', '')
            base = resource_base(endpoint)
            if base not in resource_groups:
                resource_order.append(base)
            resource_groups[base].append((i, step))

        # Trier chaque groupe indépendamment, EXCLUANT les DELETE
        sorted_steps = []
        delete_steps = []  # Stocker tous les DELETE pour la fin
        
        for base in resource_order:
            group = resource_groups[base]
            
            # Séparer les DELETE des autres dans ce groupe
            non_delete_group = []
            group_delete_steps = []
            
            for orig_idx, step in group:
                if step.get('action') == 'DELETE_REQUEST':
                    group_delete_steps.append((orig_idx, step))
                else:
                    non_delete_group.append((orig_idx, step))
            
            # Trier le groupe sans les DELETE
            non_delete_group.sort(key=step_sort_key)
            sorted_steps.extend([step for _, step in non_delete_group])
            
            # Ajouter les DELETE du groupe à la liste globale des DELETE
            delete_steps.extend(group_delete_steps)
        
        # Ajouter TOUS les DELETE à la fin (dans l'ordre original)
        delete_steps.sort(key=step_sort_key)
        sorted_steps.extend([step for _, step in delete_steps])
        
        # ─ Renuméroter les steps après tri ─────────────────────────────
        for i, step in enumerate(sorted_steps, 1):
            step['step'] = i
        
        return sorted_steps
    
    def _generate_test_data(self, schema: Dict[str, Any], max_depth: int = 5, visited_refs: set = None) -> Any:
        """
        Génère des données de test réalistes depuis un schema JSON Schema.
        
        Règles:
        - string → "test_value" ou format-specific
        - integer → 1
        - number → 1.0
        - boolean → True
        - array → [premier élément]
        - object → {propriétés requises}
        - $ref → résoudre depuis components/schemas (avec détection des cycles)
        
        Args:
            schema: Le schema JSON à générer
            max_depth: Profondeur max de résolution (éviter les boucles infinies)
            visited_refs: Set des $refs déjà visités pour détecter les cycles
            
        Returns:
            Données de test générées
        """
        if visited_refs is None:
            visited_refs = set()
        
        if max_depth <= 0:
            return None
        
        # Résoudre $ref
        if "$ref" in schema:
            ref_key = schema["$ref"]
            # Détection du cycle : si on a déjà visité cette ref, la passer
            if ref_key in visited_refs:
                return None  # Cycle détecté, retourner None
            
            visited_refs.add(ref_key)
            ref_schema = self._resolve_ref(ref_key)
            result = self._generate_test_data(ref_schema, max_depth - 1, visited_refs)
            visited_refs.discard(ref_key)  # Autoriser la ref dans d'autres branches
            return result
        
        # allOf: FUSIONNER les propriétés et required de tous les éléments
        if "allOf" in schema:
            merged = {}
            merged_required = set()
            merged_properties = {}
            
            for sub_schema in schema.get("allOf", []):
                if "$ref" in sub_schema:
                    sub_schema = self._resolve_ref(sub_schema["$ref"])
                
                # Fusionner les propriétés
                if "properties" in sub_schema:
                    merged_properties.update(sub_schema["properties"])
                
                # Fusionner les required
                if "required" in sub_schema:
                    merged_required.update(sub_schema["required"])
            
            # Construire un schéma merged pour traitement normal
            if merged_properties:
                merged["type"] = "object"
                merged["properties"] = merged_properties
                merged["required"] = list(merged_required)
                return self._generate_test_data(merged, max_depth - 1, visited_refs)
            
            # Si pas de properties, traiter le premier schéma (fallback)
            if schema["allOf"]:
                return self._generate_test_data(schema["allOf"][0], max_depth - 1, visited_refs)
            return None
        
        # oneOf, anyOf: prendre le premier (autres pattern plus complexe, à améliorer)
        for comb_key in ["oneOf", "anyOf"]:
            if comb_key in schema:
                return self._generate_test_data(schema[comb_key][0], max_depth - 1, visited_refs)
        
        schema_type = schema.get("type")
        
        if schema_type == "object":
            result = {}
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            
            # Fix Blocage 1: Exclude read-only fields from generated test data
            READ_ONLY_PROPS = {'id', 'uuid', 'pk', 'created_at', 'updated_at', 
                               'created_by', 'created_by_id', 'modified_at', 'modified_by'}
            
            # Générer les propriétés requises + un optionnel pour l'exemple
            for prop_name in list(required) + list(properties.keys())[:2]:
                if prop_name in properties and prop_name.lower() not in READ_ONLY_PROPS:
                    result[prop_name] = self._generate_test_data(
                        properties[prop_name], max_depth - 1, visited_refs
                    )
            return result
        
        elif schema_type == "array":
            items_schema = schema.get("items", {})
            return [self._generate_test_data(items_schema, max_depth - 1, visited_refs)]
        
        elif schema_type == "string":
            # Enum : prendre la première valeur valide
            enum_values = schema.get("enum")
            if enum_values and len(enum_values) > 0:
                return enum_values[0]
            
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
            # FK awareness généraliste : retourner minimum ou 1
            # La vraie résolution se fait au runtime via ContextStore.resolve()
            # et _resolve_body_fk() dans TestExecutor
            minimum = schema.get("minimum", 1)
            return minimum if minimum and minimum > 0 else 1
        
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
    
    # ── Analyse profonde du modèle de données de l'API ───────────────────────
    
    def analyze_api_model(self, spec: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Analyse profonde de la spec pour comprendre le modèle de données
        de l'API : identifiant utilisé (email, phone, username),
        champs obligatoires, contraintes, enums, patterns.

        Retourne un dict complet utilisable par Gemini pour générer
        des données parfaitement adaptées.
        
        Args:
            spec: Optional spec dict. If None, uses self._spec
            
        Returns:
            {
                'identifier_type': 'email' | 'phone' | 'username' | 'unknown',
                'identifier_field': 'email',  # nom exact du champ
                'password_field': 'password',
                'register_fields': {field_name: {type, required, pattern, enum, ...}},
                'login_fields': {...},
                'auth_response': {token_field, token_type_field, refresh_field},
                'roles': ['admin', 'user', ...],
                'components': {...}
            }
        """
        spec = spec or self._spec
        if not spec:
            return {
                'identifier_type': None,
                'identifier_field': None,
                'password_field': None,
                'register_fields': {},
                'login_fields': {},
                'auth_response': {},
                'roles': [],
                'components': {}
            }
        
        model = {
            'identifier_type': None,
            'identifier_field': None,
            'password_field': None,
            'register_fields': {},
            'login_fields': {},
            'auth_response': {},
            'roles': [],
            'components': {}
        }
        
        paths = spec.get('paths', {})
        components = spec.get('components', {}).get('schemas', {})
        
        # Résoudre tous les $ref récursivement
        def resolve_ref(schema, depth=0):
            if depth > 5:
                return schema
            if '$ref' in schema:
                ref_path = schema['$ref'].lstrip('#/').split('/')
                resolved = spec
                for part in ref_path:
                    resolved = resolved.get(part, {})
                return resolve_ref(resolved, depth + 1)
            if 'allOf' in schema:
                merged = {}
                for s in schema['allOf']:
                    merged.update(resolve_ref(s, depth + 1))
                return merged
            return schema
        
        # Analyser les routes register et login
        auth_routes = self.detect_auth_routes(spec)
        base_path = self._get_base_path()
        
        # Helper to get operation from full path (including basePath)
        def get_op_from_path(full_path: str, method: str) -> dict:
            """Résout un path complet (avec basePath) vers l'opération dans la spec."""
            # Essayer d'abord le path complet
            op = paths.get(full_path, {}).get(method, {})
            if op:
                return op
            # Essayer sans basePath
            if base_path and full_path.startswith(base_path):
                raw_path = full_path[len(base_path):]
                op = paths.get(raw_path, {}).get(method, {})
                return op
            return {}
        
        for route_type in ('register', 'login'):
            route = auth_routes.get(route_type)
            if not route:
                continue
            
            path = route['path']
            method = route['method'].lower()
            op = get_op_from_path(path, method)
            
            try:
                # Support both OpenAPI 3.0 and Swagger 2.0
                if 'requestBody' in op:
                    body_schema = (op.get('requestBody', {})
                                     .get('content', {})
                                     .get('application/json', {})
                                     .get('schema', {}))
                else:
                    # Swagger 2.0 — paramètre in:body
                    body_schema = {}
                    for param in op.get('parameters', []):
                        if param.get('in') == 'body':
                            body_schema = param.get('schema', {})
                            break
                
                resolved = resolve_ref(body_schema)
                properties = resolved.get('properties', {})
                required = resolved.get('required', [])
            except Exception:
                properties = {}
                required = []
            
            fields = {}
            for fname, fschema in properties.items():
                resolved_field = resolve_ref(fschema)
                fields[fname] = {
                    'type': resolved_field.get('type', 'string'),
                    'required': fname in required,
                    'enum': resolved_field.get('enum', []),
                    'pattern': resolved_field.get('pattern', ''),
                    'minLength': resolved_field.get('minLength', 0),
                    'maxLength': resolved_field.get('maxLength', 9999),
                    'example': resolved_field.get('example', ''),
                    'format': resolved_field.get('format', ''),
                    'description': resolved_field.get('description', '')
                }
            
            if route_type == 'register':
                model['register_fields'] = fields
                model['roles'] = fields.get('role', {}).get('enum', [])
            elif route_type == 'login':
                model['login_fields'] = fields
            
            # Détecter le type d'identifiant (phone priorité > email > username)
            for fname in fields:
                fl = fname.lower()
                if 'phone' in fl or 'tel' in fl or 'mobile' in fl:
                    model['identifier_type'] = 'phone'
                    model['identifier_field'] = fname
                elif 'email' in fl or 'mail' in fl:
                    if model['identifier_type'] != 'phone':
                        model['identifier_type'] = 'email'
                        model['identifier_field'] = fname
                elif 'username' in fl or 'login' in fl or 'user_name' in fl:
                    if model['identifier_type'] not in ('phone', 'email'):
                        model['identifier_type'] = 'username'
                        model['identifier_field'] = fname
                
                if 'password' in fl or 'passwd' in fl or 'pwd' in fl:
                    model['password_field'] = fname
        
        # ── SOURCE DE VÉRITÉ : login_fields définit l'identifiant réel ──────────
        # Register peut avoir email + username + phone → trop d'info
        # Login n'a QUE l'identifiant utilisé → priorité absolue
        login_fields = model.get('login_fields', {})
        if login_fields:
            # Priorité : phone > username > email (dans les champs login)
            # Exclure les champs password de la détection
            PASSWORD_PATTERNS = ['password', 'passwd', 'pwd', 'pass']
            
            detected_from_login = None
            
            for fname in login_fields:
                fl = fname.lower()
                # Ignorer les champs password
                if any(p in fl for p in PASSWORD_PATTERNS):
                    continue
                
                if any(p in fl for p in ['phone', 'tel', 'mobile']):
                    model['identifier_type'] = 'phone'
                    model['identifier_field'] = fname
                    detected_from_login = fname
                    break
                elif any(p in fl for p in ['username', 'user_name', 'login']):
                    model['identifier_type'] = 'username'
                    model['identifier_field'] = fname
                    detected_from_login = fname
                    break
                elif any(p in fl for p in ['email', 'mail']):
                    model['identifier_type'] = 'email'
                    model['identifier_field'] = fname
                    detected_from_login = fname
                    # Ne pas break → username peut venir après email
                elif detected_from_login is None:
                    # Champ inconnu non-password → c'est probablement l'identifiant
                    model['identifier_field'] = fname
                    model['identifier_type'] = 'unknown'
                    detected_from_login = fname
        
        # Analyser la réponse de login pour trouver le token
        login_route = auth_routes.get('login')
        if login_route:
            path = login_route['path']
            method = login_route['method'].lower()
            op = get_op_from_path(path, method)
            responses = op.get('responses', {})
            
            for status_code in ('200', '201'):
                resp_schema = (responses.get(status_code, {})
                                        .get('content', {})
                                        .get('application/json', {})
                                        .get('schema', {}))
                resolved = resolve_ref(resp_schema)
                resp_props = resolved.get('properties', {})
                
                for fname in resp_props:
                    fl = fname.lower()
                    if 'access_token' in fl or fl == 'token' or 'jwt' in fl:
                        model['auth_response']['token_field'] = fname
                    elif 'refresh' in fl:
                        model['auth_response']['refresh_field'] = fname
                    elif 'token_type' in fl:
                        model['auth_response']['token_type_field'] = fname
        
        return model
    
    # ── Détection automatique des routes d'authentification ──────────────────
    
    def detect_auth_routes(self, spec: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Analyse la spec OpenAPI et détecte automatiquement les routes
        d'enregistrement et de connexion en cherchant des patterns
        dans les paths, tags, operationId et descriptions.

        Retourne un dict avec les routes trouvées et leurs schémas.
        
        Args:
            spec: Optional spec dict. If None, uses self._spec
            
        Returns:
            {
                'register': {'path': '/api/v1/auth/register', 'method': 'POST', 'schema': {...}},
                'login':    {'path': '/api/v1/auth/login', 'method': 'POST', 'schema': {...}},
                'refresh':  {'path': '/api/v1/auth/refresh', 'method': 'POST', 'schema': {...}},
            }
        """
        spec = spec or self._spec
        if not spec:
            return {'register': None, 'login': None, 'refresh': None}
        
        auth_routes = {
            'register': None,   # Route pour créer un compte
            'login':    None,   # Route pour se connecter
            'refresh':  None,   # Route pour rafraîchir le token (optionnel)
        }

        # Patterns de détection pour chaque type de route
        register_patterns = [
            'register', 'signup', 'sign-up', 'sign_up',
            'create_account', 'createaccount', 'inscription'
        ]
        login_patterns = [
            'login', 'signin', 'sign-in', 'sign_in',
            'token', 'authenticate', 'connexion', 'auth',
            'obtain',         # simplejwt: obtain_pair
            'token/obtain',   # variante explicite
            'jwt/create',     # djoser variant
        ]
        refresh_patterns = [
            'refresh', 'refresh_token', 'refreshtoken',
            'token/refresh', 'token/refresh/',  # avec trailing slash
            'jwt/refresh',    # djoser variant
        ]

        paths = spec.get('paths', {})
        base_path = self._get_base_path()

        for path, methods in paths.items():
            path_lower = path.lower()

            for method, operation in methods.items():
                if method.upper() not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                    continue

                # Concaténer tous les identifiants de l'opération pour la recherche
                op_id   = operation.get('operationId', '').lower()
                summary = operation.get('summary', '').lower()
                tags    = ' '.join(operation.get('tags', [])).lower()
                search_text = f"{path_lower} {op_id} {summary} {tags}"

                # Détecter register (POST uniquement)
                if method.upper() == 'POST' and auth_routes['register'] is None:
                    if any(p in search_text for p in register_patterns):
                        full_path = base_path + path if base_path else path
                        auth_routes['register'] = {
                            'path':   full_path,
                            'method': method.upper(),
                            'schema': self._extract_request_schema(operation, spec)
                        }

                # ÉTAPE 1 : Détecter refresh AVANT login (priorité haute)
                # Stratégie smarte: check le PATH en priorité pour éviter confusion
                # /auth/token/refresh/ → refresh
                # /auth/token/          → login (même si 'refresh' dans summary)
                if method.upper() == 'POST' and auth_routes['refresh'] is None:
                    # Vérifier le PATH en priorité (plus fiable)
                    is_refresh_path = any(
                        p in path_lower for p in ['token/refresh', 'refresh_token', 'jwt/refresh']
                    )
                    # Si pas dans le path, vérifier dans search_text pour autres patterns
                    if not is_refresh_path:
                        is_refresh_path = any(p in search_text for p in ['refresh_token', 'refreshtoken'])
                    
                    if is_refresh_path:
                        full_path = base_path + path if base_path else path
                        auth_routes['refresh'] = {
                            'path':   full_path,
                            'method': method.upper(),
                            'schema': self._extract_request_schema(operation, spec)
                        }
                        continue  # Ne pas évaluer comme login

                # ÉTAPE 2 : Détecter login (seulement si pas refresh)
                if method.upper() == 'POST' and auth_routes['login'] is None:
                    # Vérifier d'abord que ce n'est pas refresh
                    is_refresh_path = any(
                        p in path_lower for p in ['token/refresh', 'refresh_token', 'jwt/refresh']
                    )
                    
                    # Éviter de confondre avec register ET vérifier que ce n'est pas refresh
                    if (any(p in search_text for p in login_patterns) and
                        not any(p in search_text for p in register_patterns) and
                        not is_refresh_path):
                        full_path = base_path + path if base_path else path
                        auth_routes['login'] = {
                            'path':   full_path,
                            'method': method.upper(),
                            'schema': self._extract_request_schema(operation, spec)
                        }

        return auth_routes

    def _extract_request_schema(self, operation: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extrait le schéma du body de requête depuis une opération OpenAPI.
        Supporte OpenAPI 3.0 (requestBody) et Swagger 2.0 (parameters body).
        Résout les $ref si nécessaire.
        Retourne un dict {field_name: field_type} ou {} si absent.
        """
        try:
            schema_ref = {}
            
            # OpenAPI 3.0
            if "requestBody" in operation:
                request_body = operation.get("requestBody", {})
                content = request_body.get("content", {})
                json_content = content.get("application/json", {})
                schema_ref = json_content.get("schema", {})
            else:
                # Swagger 2.0 — paramètre in:body
                for param in operation.get("parameters", []):
                    if param.get("in") == "body":
                        schema_ref = param.get("schema", {})
                        break
            
            # Résoudre $ref
            if "$ref" in schema_ref:
                ref_path = schema_ref["$ref"].lstrip("#/").split("/")
                schema = spec
                for part in ref_path:
                    schema = schema.get(part, {})
            else:
                schema = schema_ref
            
            # Résoudre allOf si présent
            if "allOf" in schema:
                merged_props = {}
                merged_req = []
                for sub in schema["allOf"]:
                    if "$ref" in sub:
                        ref_path = sub["$ref"].lstrip("#/").split("/")
                        resolved = spec
                        for part in ref_path:
                            resolved = resolved.get(part, {})
                        sub = resolved
                    merged_props.update(sub.get("properties", {}))
                    merged_req.extend(sub.get("required", []))
                schema = {"properties": merged_props, "required": merged_req}
            
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            
            return {
                "properties": {k: v.get("type", "string") for k, v in properties.items()},
                "required": required
            }
        except Exception:
            return {"properties": {}, "required": []}

    def detect_protected_routes(self, spec: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Retourne la liste des paths qui nécessitent une authentification.

        Couvre 4 patterns (généraliste, ordre de priorité) :
        1. security explicite non vide sur l'opération
        2. security global non vide à la racine de la spec
        3. securitySchemes définis dans components (API déclarée sécurisée)
        4. Paramètre token en query param sur l'opération (pattern custom courant)
           → Exclure les endpoints d'auth (/login, /register, /token…)
        """
        spec = spec or self._spec
        if not spec:
            return []

        protected = []
        global_security = spec.get('security')  # None si absent, [] si vide explicite

        # Pattern 3 : securitySchemes définis → API a un mécanisme d'auth
        security_schemes = (
            spec.get('components', {}).get('securitySchemes', {})
            or spec.get('securityDefinitions', {})  # Swagger 2.0
        )
        has_security_schemes = bool(security_schemes)

        # Patterns de noms de paramètre token (query param auth custom)
        TOKEN_PARAM_NAMES = ('token', 'access_token', 'api_token',
                             'auth_token', 'jwt', 'bearer')

        # Patterns d'endpoints d'auth à exclure du Pattern 4
        AUTH_PATH_KEYWORDS = ('login', 'signin', 'sign-in', 'logout',
                              'register', 'signup', 'sign-up', 'token',
                              'refresh', 'auth', 'oauth')

        for path, methods in spec.get('paths', {}).items():
            path_lower = path.lower()

            for method, operation in methods.items():
                if method.upper() not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                    continue

                op_security_raw = operation.get('security')  # None = non défini localement

                if op_security_raw is not None:
                    # security défini explicitement : [] = opt-out, [{...}] = protégé
                    is_protected = bool(op_security_raw) and op_security_raw != [{}]

                elif global_security is not None:
                    # Hériter du security global
                    is_protected = bool(global_security) and global_security != [{}]

                elif has_security_schemes:
                    # securitySchemes déclarés mais pas appliqués explicitement
                    # → supposer protégé (opt-in implicite)
                    is_protected = True

                else:
                    # Pattern 4 : chercher un paramètre token en query
                    # Exclure les endpoints d'auth eux-mêmes (login, register…)
                    is_auth_endpoint = any(kw in path_lower for kw in AUTH_PATH_KEYWORDS)
                    if is_auth_endpoint:
                        is_protected = False
                    else:
                        params = operation.get('parameters', [])
                        has_token_param = any(
                            p.get('name', '').lower() in TOKEN_PARAM_NAMES
                            and p.get('in') == 'query'
                            for p in params
                        )
                        is_protected = has_token_param

                if is_protected:
                    protected.append({'path': path, 'method': method.upper()})

        return protected
    
    def detect_auth_scheme(self, spec: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Détecte le schéma d'authentification utilisé par l'API.
        
        Analyse les securitySchemes dans la spec et détermine:
        - Type: 'bearer' | 'api_key' | 'basic' | 'oauth2' | 'custom' | 'none'
        - Localisation: 'header' | 'query' | 'cookie' | 'unknown'
        - Nom du header/param: ex: 'Authorization', 'X-API-Key', etc.
        - Prefix: ex: 'Bearer', 'Token', etc.
        
        Returns first matching scheme. For multi-auth support, use detect_auth_schemes()
        to get ALL available schemes and try them in order.
        
        Args:
            spec: Optional spec dict. If None, uses self._spec
            
        Returns:
            {
                'type': 'bearer',           # Type d'auth détecté
                'location': 'header',       # Où injecter
                'header_name': 'Authorization',  # Nom du header/param
                'prefix': 'Bearer',         # Préfixe (Bearer, Token, etc.)
                'scheme_name': 'bearerAuth',  # Nom du scheme dans spec
                'confidence': 0.95,         # Confiance [0-1]
                'description': 'HTTP Bearer token'
            }
        """
        schemes = self.detect_auth_schemes(spec)
        if schemes:
            return schemes[0]  # Retourner le premier (priorité + confiance)
        
        return {
            'type': 'none',
            'location': None,
            'header_name': None,
            'prefix': None,
            'scheme_name': None,
            'confidence': 0.0,
            'description': 'No authentication required'
        }
    
    def detect_auth_schemes(self, spec: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Détecte TOUS les schémas d'authentification disponibles dans l'API.
        Retourne une liste ordonnée par confiance / préférence.
        
        Utile pour les APIs avec multi-auth support (Bearer OU ApiKey).
        Pour chaque schéma détecté, l'exécuteur peut essayer l'auth en ordre.
        
        Args:
            spec: Optional spec dict. If None, uses self._spec
            
        Returns:
            List de dicts auth_scheme, triés par confidence décroissante:
            [
                {'type': 'bearer', 'confidence': 0.99, ...},
                {'type': 'api_key', 'confidence': 0.85, ...},
            ]
        """
        spec = spec or self._spec
        if not spec:
            return []
        
        all_schemes = []
        
        try:
            # OpenAPI 3.0+: securitySchemes en components
            if 'components' in spec:
                schemes = spec.get('components', {}).get('securitySchemes', {})
            # Swagger 2.0: securityDefinitions au root
            elif 'securityDefinitions' in spec:
                schemes = spec.get('securityDefinitions', {})
            else:
                return []
            
            if not schemes:
                schemes = {}
            
            # Analyser chaque schéma de sécurité disponible
            for scheme_name, scheme_obj in schemes.items():
                scheme_type = scheme_obj.get('type', '').lower()
                
                # ─ TYPE: HTTP (Bearer, Basic, custom) ─────────────────────
                if scheme_type == 'http':
                    bearer_scheme = scheme_obj.get('scheme', '').lower()
                    
                    if bearer_scheme == 'bearer':
                        all_schemes.append({
                            'type': 'bearer',
                            'location': 'header',
                            'header_name': 'Authorization',
                            'prefix': 'Bearer',
                            'scheme_name': scheme_name,
                            'confidence': 0.99,
                            'description': 'HTTP Bearer token (JWT or similar)'
                        })
                    elif bearer_scheme == 'basic':
                        all_schemes.append({
                            'type': 'basic',
                            'location': 'header',
                            'header_name': 'Authorization',
                            'prefix': 'Basic',
                            'scheme_name': scheme_name,
                            'confidence': 0.99,
                            'description': 'HTTP Basic authentication'
                        })
                    else:
                        # Custom HTTP scheme (e.g., "Token", "Digest")
                        all_schemes.append({
                            'type': 'custom',
                            'location': 'header',
                            'header_name': 'Authorization',
                            'prefix': bearer_scheme.capitalize(),
                            'scheme_name': scheme_name,
                            'confidence': 0.85,
                            'description': f'Custom HTTP scheme: {bearer_scheme}'
                        })
                
                # ─ TYPE: APIKEYHEADER / APIKEY ──────────────────────────
                elif scheme_type == 'apikey':
                    param_name = scheme_obj.get('name', 'X-API-Key')
                    param_in = scheme_obj.get('in', 'header').lower()
                    
                    all_schemes.append({
                        'type': 'api_key',
                        'location': param_in,  # 'header' or 'query'
                        'header_name': param_name,
                        'prefix': None,  # API Keys don't use prefix typically
                        'scheme_name': scheme_name,
                        'confidence': 0.99,
                        'description': f'API Key in {param_in}: {param_name}'
                    })
                
                # ─ TYPE: OAUTH2 ─────────────────────────────────────────
                elif scheme_type == 'oauth2':
                    # OAuth2 typically uses Bearer token in Authorization header
                    all_schemes.append({
                        'type': 'oauth2',
                        'location': 'header',
                        'header_name': 'Authorization',
                        'prefix': 'Bearer',
                        'scheme_name': scheme_name,
                        'confidence': 0.95,
                        'description': 'OAuth 2.0 with Bearer token'
                    })
                
                # ─ TYPE: OPENID CONNECT ─────────────────────────────────
                elif scheme_type == 'openidconnect':
                    all_schemes.append({
                        'type': 'openid',
                        'location': 'header',
                        'header_name': 'Authorization',
                        'prefix': 'Bearer',
                        'scheme_name': scheme_name,
                        'confidence': 0.95,
                        'description': 'OpenID Connect with Bearer token'
                    })
            
            # Si aucun scheme spécifique ne correspond, chercher des patterns
            # dans les noms (ex: "bearerAuth", "api_key", etc.)
            for scheme_name in schemes.keys():
                # Skip if already added
                if any(s['scheme_name'] == scheme_name for s in all_schemes):
                    continue
                
                sch_lower = scheme_name.lower()
                
                if 'bearer' in sch_lower:
                    all_schemes.append({
                        'type': 'bearer',
                        'location': 'header',
                        'header_name': 'Authorization',
                        'prefix': 'Bearer',
                        'scheme_name': scheme_name,
                        'confidence': 0.80,
                        'description': 'Bearer token detected from scheme name'
                    })
                elif 'api' in sch_lower and 'key' in sch_lower:
                    all_schemes.append({
                        'type': 'api_key',
                        'location': 'header',
                        'header_name': 'X-API-Key',
                        'prefix': None,
                        'scheme_name': scheme_name,
                        'confidence': 0.75,
                        'description': 'API Key detected from scheme name'
                    })
            
            # ─ FALLBACK : Query param token (pattern custom sans securitySchemes) ──
            # Chercher sur des endpoints NON-AUTH pour éviter les faux positifs
            if not all_schemes:
                TOKEN_PARAM_NAMES = ('token', 'access_token', 'api_token',
                                     'auth_token', 'jwt', 'bearer')
                AUTH_PATH_KEYWORDS = ('login', 'signin', 'sign-in', 'logout',
                                      'register', 'signup', 'sign-up',
                                      'refresh', 'oauth')

                for path, methods in spec.get('paths', {}).items():
                    path_lower = path.lower()
                    # Ignorer les endpoints d'auth
                    if any(kw in path_lower for kw in AUTH_PATH_KEYWORDS):
                        continue

                    for method, operation in methods.items():
                        if method.upper() not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                            continue
                        params = operation.get('parameters', [])
                        for p in params:
                            p_name_raw = p.get('name', '')
                            p_name = p_name_raw.lower()
                            p_in = p.get('in', '')
                            if p_name in TOKEN_PARAM_NAMES and p_in == 'query':
                                all_schemes.append({
                                    'type': 'query_token',
                                    'location': 'query',
                                    'header_name': p_name_raw,
                                    'param_name': p_name_raw,
                                    'prefix': None,
                                    'scheme_name': p_name_raw,
                                    'confidence': 0.80,
                                    'description': f'Token as query param: ?{p_name_raw}=<token>'
                                })
                                break
                    if all_schemes:
                        break
            
            # Sort by confidence descending, then by type priority
            type_priority = {'bearer': 1, 'oauth2': 2, 'api_key': 3, 'basic': 4, 'custom': 5, 'query_token': 6}
            all_schemes.sort(
                key=lambda s: (-s.get('confidence', 0), type_priority.get(s['type'], 999))
            )
            
            return all_schemes
            
        except Exception as e:
            return []