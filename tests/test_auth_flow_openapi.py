#!/usr/bin/env python3
"""
test_auth_flow_openapi.py
═════════════════════════════════════════════════════════════════════════════

Tests complets du flux d'authentification automatique OpenAPI :
  - Détection des routes d'authentification
  - Génération des credentials de test
  - Exécution du flux register → login → JWT
  - Injection du token dans les appels suivants
  - Gestion des cas d'erreur

À lancer avec : pytest test_auth_flow_openapi.py -v
"""

import json
import pytest
import sys
import os

# Import from core modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor


class TestDetectAuthRoutes:
    """Tests de la détection des routes d'authentification."""
    
    def test_detect_auth_routes_with_register_and_login(self):
        """Doit détecter /auth/register et /auth/login."""
        spec = {
            "paths": {
                "/auth/register": {
                    "post": {
                        "operationId": "register_user",
                        "summary": "Create new account",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"},
                                            "password": {"type": "string"}
                                        },
                                        "required": ["email", "password"]
                                    }
                                }
                            }
                        }
                    }
                },
                "/auth/login": {
                    "post": {
                        "operationId": "login_user",
                        "summary": "User authentication",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"},
                                            "password": {"type": "string"}
                                        },
                                        "required": ["email", "password"]
                                    }
                                }
                            }
                        }
                    }
                },
                "/api/users": {
                    "get": {
                        "operationId": "list_users",
                        "summary": "List all users"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        routes = parser.detect_auth_routes(spec)
        
        assert routes['register'] is not None
        assert routes['register']['path'] == '/auth/register'
        assert routes['register']['method'] == 'POST'
        assert 'email' in routes['register']['schema']['properties']
        
        assert routes['login'] is not None
        assert routes['login']['path'] == '/auth/login'
        assert routes['login']['method'] == 'POST'
    
    def test_detect_auth_routes_without_auth(self):
        """Doit retourner None si aucune route d'auth."""
        spec = {
            "paths": {
                "/api/users": {
                    "get": {
                        "operationId": "list_users"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        routes = parser.detect_auth_routes(spec)
        
        assert routes['register'] is None
        assert routes['login'] is None
        assert routes['refresh'] is None
    
    def test_detect_auth_routes_with_alternate_names(self):
        """Doit détecter les routes avec noms alternatifs (signup, signin, token)."""
        spec = {
            "paths": {
                "/api/auth/signup": {
                    "post": {
                        "operationId": "create_account",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"}
                                        },
                                        "required": ["email"]
                                    }
                                }
                            }
                        }
                    }
                },
                "/api/auth/signin": {
                    "post": {
                        "operationId": "signin_user",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"}
                                        },
                                        "required": ["email"]
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        routes = parser.detect_auth_routes(spec)
        
        assert routes['register'] is not None
        assert 'signup' in routes['register']['path'].lower()
        assert routes['login'] is not None
        assert 'signin' in routes['login']['path'].lower()


class TestDetectProtectedRoutes:
    """Tests de la détection des routes protégées."""
    
    def test_detect_protected_routes(self):
        """Doit détecter les routes avec security."""
        spec = {
            "paths": {
                "/api/profile": {
                    "get": {
                        "operationId": "get_profile",
                        "security": [{"bearerAuth": []}]
                    }
                },
                "/api/public": {
                    "get": {
                        "operationId": "public_endpoint"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        protected = parser.detect_protected_routes(spec)
        
        assert len(protected) == 1
        assert protected[0]['path'] == '/api/profile'
        assert protected[0]['method'] == 'GET'
    
    def test_detect_protected_routes_with_global_security(self):
        """Doit détecter les routes protégées même avec security au niveau global."""
        spec = {
            "security": [{"bearerAuth": []}],
            "paths": {
                "/api/users": {
                    "get": {
                        "operationId": "list_users"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        protected = parser.detect_protected_routes(spec)
        
        assert len(protected) == 1
        assert protected[0]['path'] == '/api/users'


class TestGenerateTestCredentials:
    """Tests de la génération de credentials de test."""
    
    def test_generate_default_credentials(self):
        """Doit générer des credentials par défaut sans Gemini."""
        agent = GeminiAgent()  # Sans API key
        
        register_schema = {
            'properties': {'email': 'string', 'password': 'string'},
            'required': ['email', 'password']
        }
        login_schema = {
            'properties': {'email': 'string', 'password': 'string'},
            'required': ['email', 'password']
        }
        
        creds = agent.generate_test_credentials(register_schema, login_schema)
        
        assert 'register_body' in creds
        assert 'login_body' in creds
        assert 'email' in creds['register_body']
        assert 'password' in creds['register_body']
        assert 'email' in creds['login_body']
        assert 'password' in creds['login_body']
        
        # Vérifier que les emails et passwords correspondent
        assert creds['register_body']['email'] == creds['login_body']['email']
        assert creds['register_body']['password'] == creds['login_body']['password']
        
        # Vérifier le format de l'email
        assert 'ekengue_test_' in creds['register_body']['email']
        assert '@test.com' in creds['register_body']['email']
    
    def test_generate_credentials_with_extra_fields(self):
        """Doit générer des credentials avec des champs supplémentaires."""
        agent = GeminiAgent()
        
        register_schema = {
            'properties': {
                'email': 'string',
                'password': 'string',
                'username': 'string',
                'phone': 'string'
            },
            'required': ['email', 'password', 'username']
        }
        login_schema = {
            'properties': {'email': 'string', 'password': 'string'},
            'required': ['email', 'password']
        }
        
        creds = agent.generate_test_credentials(register_schema, login_schema)
        
        # Register doit avoir tous les champs requis
        assert 'email' in creds['register_body']
        assert 'password' in creds['register_body']
        assert 'username' in creds['register_body']
        
        # Login doit avoir email et password
        assert 'email' in creds['login_body']
        assert 'password' in creds['login_body']


class TestTestExecutorAuthFlow:
    """Tests du flux d'authentification dans TestExecutor."""
    
    def test_inject_bearer_token(self):
        """Doit injecter le token JWT dans les headers."""
        executor = TestExecutor("http://localhost:5000")
        
        assert not executor._default_headers  # Vide initialement
        
        executor._inject_bearer_token("test_jwt_token_123")
        
        assert executor._default_headers['Authorization'] == 'Bearer test_jwt_token_123'
    
    def test_build_headers_includes_injected_token(self):
        """Doit inclure le token injecté dans _build_headers()."""
        executor = TestExecutor("http://localhost:5000")
        
        # Sans token
        headers1 = executor._build_headers()
        assert 'Authorization' not in headers1
        assert 'Content-Type' in headers1
        
        # Avec token
        executor._inject_bearer_token("jwt_xyz_789")
        headers2 = executor._build_headers()
        assert 'Authorization' in headers2
        assert headers2['Authorization'] == 'Bearer jwt_xyz_789'
        assert 'Content-Type' in headers2
    
    def test_run_auth_flow_missing_login_route(self):
        """Doit retourner erreur si route de login manquante."""
        executor = TestExecutor("http://localhost:5000")
        
        auth_routes = {
            'register': None,
            'login': None,
            'refresh': None
        }
        credentials = {'register_body': {}, 'login_body': {}}
        
        result = executor.run_auth_flow(auth_routes, credentials)
        
        assert result['success'] is False
        assert result['token'] is None
        assert 'non détectée' in result['error']


class TestAuthFlowIntegration:
    """Tests d'intégration du flux d'authentification complet."""
    
    def test_full_auth_flow_structure(self):
        """Teste la structure complète du flux d'authentification."""
        # 1. Détection
        spec = {
            "info": {
                "title": "Test API",
                "description": "API de test"
            },
            "paths": {
                "/auth/register": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"},
                                            "password": {"type": "string"}
                                        },
                                        "required": ["email", "password"]
                                    }
                                }
                            }
                        }
                    }
                },
                "/auth/login": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "email": {"type": "string"},
                                            "password": {"type": "string"}
                                        },
                                        "required": ["email", "password"]
                                    }
                                }
                            }
                        }
                    }
                },
                "/api/protected": {
                    "get": {
                        "security": [{"bearerAuth": []}]
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:5000")
        parser.load_from_dict(spec)
        
        # 2. Détection
        auth_routes = parser.detect_auth_routes(spec)
        protected_routes = parser.detect_protected_routes(spec)
        
        assert auth_routes['login'] is not None
        assert len(protected_routes) > 0
        
        # 3. Génération credentials
        agent = GeminiAgent()
        creds = agent.generate_test_credentials(
            auth_routes['register']['schema'],
            auth_routes['login']['schema'],
            spec.get('info', {}).get('description', '')
        )
        
        assert 'register_body' in creds
        assert 'login_body' in creds
        
        # 4. Token injection setup
        executor = TestExecutor("http://localhost:5000")
        assert not executor._default_headers
        
        # Simuler injection
        executor._inject_bearer_token("test_jwt_token")
        headers = executor._build_headers()
        assert 'Authorization' in headers
        assert 'Bearer test_jwt_token' in headers['Authorization']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
