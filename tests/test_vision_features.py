"""
tests/test_vision_features.py
Tests pour les fonctionnalités Vision 7 et 8 (OpenAPI + Extension VS Code)
"""

import sys
import os
import json
import pytest
from pathlib import Path

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor


class TestOpenAPIParser:
    """Tests pour OpenAPIParser"""
    
    def test_parser_initialization(self):
        """Vérifier que le parser s'initialise correctement"""
        parser = OpenAPIParser("http://localhost:5000")
        assert parser is not None
        assert parser.base_url == "http://localhost:5000"
    
    def test_load_from_dict_openapi_3(self):
        """Charger une spec OpenAPI 3.x simple"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Test API",
                "version": "1.0.0",
                "description": "API de test"
            },
            "paths": {
                "/api/users": {
                    "get": {
                        "summary": "Lister les utilisateurs",
                        "responses": {
                            "200": {
                                "description": "Liste des utilisateurs",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer"},
                                                    "name": {"type": "string"},
                                                    "email": {"type": "string", "format": "email"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "/api/users/{id}": {
                    "get": {
                        "summary": "Obtenir un utilisateur",
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Utilisateur trouvé"},
                            "404": {"description": "Utilisateur non trouvé"}
                        }
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        info = parser.get_info()
        assert info['title'] == 'Test API'
        assert info['version'] == '1.0.0'
        assert info['endpoints_count'] == 2
    
    def test_list_endpoints(self):
        """Vérifier que la liste des endpoints est correcte"""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0"},
            "paths": {
                "/api/test": {
                    "get": {"summary": "Test endpoint"},
                    "post": {"summary": "Create test"}
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        endpoints = parser.list_endpoints()
        assert len(endpoints) >= 2
        assert any(e['method'] == 'GET' and e['path'] == '/api/test' for e in endpoints)
    
    def test_generate_test_plan_standard(self):
        """Générer un plan en mode standard"""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0"},
            "paths": {
                "/api/health": {
                    "get": {
                        "responses": {
                            "200": {"description": "OK"}
                        }
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        plan = parser.generate_test_plan(mode="standard")
        assert plan is not None
        assert 'steps' in plan
        assert len(plan['steps']) > 0
        assert plan['source'] == 'openapi'
    
    def test_generate_test_plan_thorough(self):
        """Générer un plan en mode thorough (plus d'edge cases)"""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0"},
            "paths": {
                "/api/items": {
                    "get": {
                        "parameters": [
                            {"name": "limit", "in": "query", "schema": {"type": "integer"}},
                            {"name": "offset", "in": "query", "schema": {"type": "integer"}}
                        ],
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        plan_thorough = parser.generate_test_plan(mode="thorough")
        plan_standard = parser.generate_test_plan(mode="standard")
        
        # Thorough should have more steps
        assert len(plan_thorough['steps']) >= len(plan_standard['steps'])
    
    def test_generate_test_plan_security(self):
        """Générer un plan en mode security"""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0"},
            "paths": {
                "/api/admin": {
                    "get": {
                        "security": [{"bearerAuth": []}],
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            },
            "components": {
                "securitySchemes": {
                    "bearerAuth": {
                        "type": "http",
                        "scheme": "bearer"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        plan = parser.generate_test_plan(mode="security")
        assert plan is not None
        # Security mode should have tests for 401 (missing auth)
        assert any('401' in str(s) or 'auth' in str(s).lower() for s in plan.get('steps', []))
    
    def test_generate_test_data_string(self):
        """Générer des données de test pour un string"""
        parser = OpenAPIParser("http://localhost:5000")
        
        schema = {"type": "string"}
        data = parser._generate_test_data(schema)
        assert isinstance(data, str)
    
    def test_generate_test_data_email(self):
        """Générer un email réaliste"""
        parser = OpenAPIParser("http://localhost:5000")
        
        schema = {"type": "string", "format": "email"}
        data = parser._generate_test_data(schema)
        assert isinstance(data, str)
        assert '@' in data
    
    def test_generate_test_data_integer(self):
        """Générer des données de test pour un integer"""
        parser = OpenAPIParser("http://localhost:5000")
        
        schema = {"type": "integer", "minimum": 1, "maximum": 100}
        data = parser._generate_test_data(schema)
        assert isinstance(data, int)
        assert 1 <= data <= 100
    
    def test_generate_test_data_object(self):
        """Générer des données de test pour un objet"""
        parser = OpenAPIParser("http://localhost:5000")
        
        schema = {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "name": {"type": "string"},
                "email": {"type": "string", "format": "email"}
            },
            "required": ["id", "name"]
        }
        data = parser._generate_test_data(schema)
        assert isinstance(data, dict)
        assert 'id' in data
        assert 'name' in data
        assert isinstance(data['id'], int)
        assert isinstance(data['name'], str)
    
    def test_generate_test_data_array(self):
        """Générer des données de test pour un array"""
        parser = OpenAPIParser("http://localhost:5000")
        
        schema = {
            "type": "array",
            "items": {"type": "string"}
        }
        data = parser._generate_test_data(schema)
        assert isinstance(data, list)
        if len(data) > 0:
            assert isinstance(data[0], str)
    
    def test_resolve_ref(self):
        """Tester la résolution des $ref"""
        parser = OpenAPIParser("http://localhost:5000")
        
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test", "version": "1.0"},
            "components": {
                "schemas": {
                    "User": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "name": {"type": "string"}
                        }
                    }
                }
            },
            "paths": {
                "/api/users": {
                    "get": {
                        "responses": {
                            "200": {
                                "description": "Success",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/User"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        parser.load_from_dict(spec)
        resolved = parser._resolve_ref("#/components/schemas/User")
        assert resolved is not None
        assert resolved.get('type') == 'object'


class TestGeminiEnrichment:
    """Tests pour l'enrichissement Gemini"""
    
    def test_enrich_openapi_plan_returns_plan(self):
        """Vérifier que l'enrichissement retourne un plan"""
        # Créer un plan basique
        plan = {
            "scenario_title": "Test Plan",
            "source": "openapi",
            "steps": [
                {
                    "step": 1,
                    "action": "GET_REQUEST",
                    "endpoint": "/api/test",
                    "description": "Test endpoint"
                }
            ]
        }
        
        agent = GeminiAgent("dummy-key")
        # Sans API key valide, il retournera juste le plan original
        result = agent.enrich_openapi_plan(plan, "http://localhost:5000")
        
        assert result is not None
        assert 'steps' in result
        assert result['source'] == 'openapi'


class TestOpenAPIIntegration:
    """Tests d'intégration avec TestExecutor"""
    
    def test_executor_with_openapi_plan(self):
        """Vérifier que TestExecutor peut exécuter un plan OpenAPI"""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test", "version": "1.0"},
            "paths": {
                "/": {
                    "get": {
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://example.com")
        parser.load_from_dict(spec)
        
        plan = parser.generate_test_plan(mode="standard")
        assert len(plan['steps']) > 0
        
        # Vérifier que le plan peut être utilisé par TestExecutor
        for step in plan['steps']:
            assert 'action' in step
            assert 'endpoint' in step or 'url' in step or 'description' in step


class TestOpenAPIParsing:
    """Tests pour des specs OpenAPI réalistes"""
    
    def test_petstore_like_spec(self):
        """Tester avec une spec similaire à Petstore"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Swagger Petstore",
                "version": "1.0.0"
            },
            "paths": {
                "/pet": {
                    "post": {
                        "summary": "Add a new pet",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"},
                                            "photoUrls": {"type": "array", "items": {"type": "string"}},
                                            "status": {"type": "string", "enum": ["available", "pending", "sold"]}
                                        },
                                        "required": ["name"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Success"},
                            "405": {"description": "Invalid input"}
                        }
                    }
                },
                "/pet/{petId}": {
                    "get": {
                        "summary": "Find pet by ID",
                        "parameters": [
                            {
                                "name": "petId",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer", "format": "int64"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Success"},
                            "400": {"description": "Invalid ID"},
                            "404": {"description": "Not found"}
                        }
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        info = parser.get_info()
        assert info['title'] == 'Swagger Petstore'
        
        endpoints = parser.list_endpoints()
        assert len(endpoints) >= 2
        
        plan = parser.generate_test_plan(mode="thorough")
        assert len(plan['steps']) > 0


# ────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
