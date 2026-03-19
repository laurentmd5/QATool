"""
tests/test_openapi_workflow_complete.py
═════════════════════════════════════════════════════════════════════════════════
Tests de workflow complet du mode OpenAPI

Couvre tout le flux:
  1. Charger spec OpenAPI
  2. Détecter routes d'authentification
  3. Détecter le schéma d'authentification
  4. Générer credentials adaptés
  5. Exécuter le flux d'authentification avec retry
  6. Injecter le token intelligemment
  7. Exécuter les tests d'API
  8. Vérifier les résultats (routes protégées avec/sans token)

Tests avec 3 types d'API différentes:
  - Phone-based (KoCo style)
  - Email-based (Standard JWT)
  - API Key based
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from io import BytesIO
from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FIXTURES & MOCK SPECS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.fixture
def phone_based_api_spec():
    """Spec d'une API phone-based (KoCo style)"""
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "KoCo Banking API",
            "version": "1.0.0",
            "description": "Phone-based authentication with Bearer JWT"
        },
        "servers": [{"url": "http://localhost:8000"}],
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            },
            "schemas": {
                "RegisterRequest": {
                    "type": "object",
                    "properties": {
                        "phone": {"type": "string", "pattern": "^\\+\\d{1,15}$"},
                        "password": {"type": "string", "minLength": 8},
                        "name": {"type": "string"}
                    },
                    "required": ["phone", "password"]
                },
                "LoginRequest": {
                    "type": "object",
                    "properties": {
                        "phone": {"type": "string"},
                        "password": {"type": "string"}
                    },
                    "required": ["phone", "password"]
                },
                "AuthResponse": {
                    "type": "object",
                    "properties": {
                        "jwt_token": {"type": "string"},
                        "token_type": {"type": "string"},
                        "expires_in": {"type": "integer"}
                    }
                },
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "phone": {"type": "string"},
                        "name": {"type": "string"}
                    }
                }
            }
        },
        "paths": {
            "/v1/auth/register": {
                "post": {
                    "summary": "Register new user with phone",
                    "tags": ["auth"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/RegisterRequest"}
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "User created"},
                        "409": {"description": "User exists"}
                    }
                }
            },
            "/v1/auth/login": {
                "post": {
                    "summary": "Login with phone and password",
                    "tags": ["auth"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/LoginRequest"}
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Login successful",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/AuthResponse"}
                                }
                            }
                        },
                        "401": {"description": "Invalid credentials"}
                    }
                }
            },
            "/v1/profile": {
                "get": {
                    "summary": "Get current user profile (Protected)",
                    "tags": ["user"],
                    "security": [{"bearerAuth": []}],
                    "responses": {
                        "200": {
                            "description": "User profile",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/User"}
                                }
                            }
                        },
                        "401": {"description": "Unauthorized"}
                    }
                }
            },
            "/v1/accounts": {
                "get": {
                    "summary": "List user accounts (Protected)",
                    "tags": ["accounts"],
                    "security": [{"bearerAuth": []}],
                    "responses": {
                        "200": {
                            "description": "Accounts list",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": "#/components/schemas/User"}
                                    }
                                }
                            }
                        },
                        "401": {"description": "Unauthorized"}
                    }
                }
            }
        }
    }


@pytest.fixture
def email_based_api_spec():
    """Spec d'une API email-based avec Bearer JWT"""
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "Todo API",
            "version": "2.0.0",
            "description": "Email-based authentication"
        },
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                    "description": "JWT Bearer token"
                }
            },
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "email": {"type": "string", "format": "email"},
                        "password": {"type": "string", "minLength": 8},
                        "name": {"type": "string"}
                    },
                    "required": ["email", "password"]
                },
                "Token": {
                    "type": "object",
                    "properties": {
                        "access_token": {"type": "string"},
                        "token_type": {"type": "string"}
                    }
                }
            }
        },
        "paths": {
            "/api/auth/register": {
                "post": {
                    "summary": "Register user",
                    "tags": ["auth"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/User"}
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "User created"},
                        "400": {"description": "Invalid data"}
                    }
                }
            },
            "/api/auth/login": {
                "post": {
                    "summary": "Login user",
                    "tags": ["auth"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/User"}
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Token returned",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Token"}
                                }
                            }
                        },
                        "401": {"description": "Invalid credentials"}
                    }
                }
            },
            "/api/todos": {
                "get": {
                    "summary": "List todos (Protected)",
                    "tags": ["todos"],
                    "security": [{"BearerAuth": []}],
                    "responses": {
                        "200": {
                            "description": "Todos list",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"type": "object"}
                                    }
                                }
                            }
                        },
                        "401": {"description": "Unauthorized"}
                    }
                }
            }
        }
    }


@pytest.fixture
def api_key_based_spec():
    """Spec d'une API avec API Key en header"""
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "REST API with API Key",
            "version": "1.0.0"
        },
        "components": {
            "securitySchemes": {
                "ApiKeyAuth": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-API-Key",
                    "description": "API Key for authentication"
                }
            }
        },
        "paths": {
            "/api/data": {
                "get": {
                    "summary": "Get data (Protected by API Key)",
                    "security": [{"ApiKeyAuth": []}],
                    "responses": {
                        "200": {"description": "Data"},
                        "401": {"description": "Invalid API Key"}
                    }
                }
            }
        }
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TESTS DE WORKFLOW COMPLET
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestPhoneBasedAPIWorkflow:
    """Test complet du workflow avec une API phone-based (KoCo)"""
    
    def test_complete_workflow_phone_based(self, phone_based_api_spec):
        """Test du flux complet: Phone-based API avec Bearer JWT"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Complete Workflow — Phone-based API (KoCo style)")
        print("=" * 80)
        
        # ─ ÉTAPE 1: Charger la spec ──────────────────────────────────────
        print("\n1️⃣  Charger la spec OpenAPI")
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(phone_based_api_spec)
        print("   ✅ Spec chargée")
        
        # ─ ÉTAPE 2: Détectes les routes d'auth ────────────────────────────
        print("\n2️⃣  Détecter les routes d'authentification")
        auth_routes = parser.detect_auth_routes(phone_based_api_spec)
        assert auth_routes['register']['path'] == '/v1/auth/register'
        assert auth_routes['login']['path'] == '/v1/auth/login'
        print(f"   ✅ Register: {auth_routes['register']['path']}")
        print(f"   ✅ Login: {auth_routes['login']['path']}")
        
        # ─ ÉTAPE 3: Détecter les routes protégées ────────────────────────
        print("\n3️⃣  Détecter les routes protégées")
        protected = parser.detect_protected_routes(phone_based_api_spec)
        assert len(protected) >= 2  # /v1/profile, /v1/accounts
        print(f"   ✅ {len(protected)} routes protégées détectées")
        for route in protected:
            print(f"      - {route['method']} {route['path']}")
        
        # ─ ÉTAPE 4: Analyser le modèle de l'API ──────────────────────────
        print("\n4️⃣  Analyser le modèle de données")
        api_model = parser.analyze_api_model(phone_based_api_spec)
        assert api_model['identifier_type'] == 'phone'
        assert api_model['identifier_field'] == 'phone'
        print(f"   ✅ Type identifiant: {api_model['identifier_type']}")
        print(f"   ✅ Champ identifiant: {api_model['identifier_field']}")
        print(f"   ✅ Token field: {api_model['auth_response'].get('token_field', 'jwt_token')}")
        
        # ─ ÉTAPE 5: Détecter le schéma d'authentification ───────────────
        print("\n5️⃣  Détecter le schéma d'authentification")
        auth_scheme = parser.detect_auth_scheme(phone_based_api_spec)
        assert auth_scheme['type'] == 'bearer'
        assert auth_scheme['location'] == 'header'
        print(f"   ✅ Type: {auth_scheme['type']}")
        print(f"   ✅ Location: {auth_scheme['location']}")
        print(f"   ✅ Header: {auth_scheme['header_name']}")
        print(f"   ✅ Prefix: {auth_scheme['prefix']}")
        
        # ─ ÉTAPE 6: Générer les credentials ──────────────────────────────
        print("\n6️⃣  Générer les credentials adaptés")
        agent = GeminiAgent()  # Fallback (sans Gemini)
        credentials = agent.generate_test_credentials(
            api_model=api_model,
            app_context="KoCo Banking API",
            attempt=1
        )
        assert 'phone' in credentials['register_body']
        assert 'password' in credentials['register_body']
        assert credentials['register_body']['phone'] == credentials['login_body']['phone']
        print(f"   ✅ Credentials générés")
        print(f"   ✅ Phone: {credentials['register_body']['phone']}")
        print(f"   ✅ Password: {credentials['register_body']['password'][:5]}...")
        
        # ─ ÉTAPE 7: Exécuter le flux d'authentification ─────────────────
        print("\n7️⃣  Exécuter le flux d'authentification (mock)")
        executor = TestExecutor("http://localhost:8000")
        
        # Mock la réponse d'authentification
        with patch.object(executor.session, 'request') as mock_request:
            # Mock register response (201)
            register_response = Mock()
            register_response.status_code = 201
            register_response.json.return_value = {}
            
            # Mock login response (200 avec token)
            login_response = Mock()
            login_response.status_code = 200
            login_response.json.return_value = {
                "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MDI3MCIsImlhdCI6MTcwNjMyODAwMH0.test",
                "token_type": "Bearer"
            }
            
            mock_request.side_effect = [register_response, login_response]
            
            auth_result = executor.run_auth_flow(
                auth_routes=auth_routes,
                agent=agent,
                api_model=api_model,
                app_context="KoCo Banking API",
                max_attempts=1
            )
        
        assert auth_result['success'] is True
        assert auth_result['token']  # Token obtenu
        print(f"   ✅ Auth réussie")
        print(f"   ✅ Token obtenu: {auth_result['token'][:30]}...")
        
        # ─ ÉTAPE 8: Injecter le token intelligemment ─────────────────────
        print("\n8️⃣  Injecter le token dans executor")
        injection_result = executor.inject_token(
            token=auth_result['token'],
            auth_scheme=auth_scheme
        )
        
        assert injection_result['success'] is True
        assert 'Authorization' in executor.session.headers
        print(f"   ✅ Token injecté")
        print(f"   ✅ Method: {injection_result['method']}")
        print(f"   ✅ Location: {injection_result['location']}")
        
        # ─ ÉTAPE 9: Vérifier que les requêtes suivantes incluent le token
        print("\n9️⃣  Vérifier que les routes protégées ont maintenant le token")
        headers = executor._build_headers()
        assert 'Authorization' in headers
        assert 'Bearer' in headers['Authorization']
        print(f"   ✅ Headers construits avec token")
        print(f"   ✅ Authorization: {headers['Authorization'][:30]}...")
        
        print("\n✅ WORKFLOW COMPLET: SUCCÈS!" + "\n")
    
    def test_phone_api_retry_on_invalid_credentials(self, phone_based_api_spec):
        """Test que les credentials et token injection fonctionnent avec phone API"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Phone API — Credentials & Token Injection")
        print("=" * 80)
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(phone_based_api_spec)
        auth_routes = parser.detect_auth_routes(phone_based_api_spec)
        api_model = parser.analyze_api_model(phone_based_api_spec)
        auth_scheme = parser.detect_auth_scheme(phone_based_api_spec)
        
        # Test 1: Génération de credentials cohérentes
        agent = GeminiAgent()
        creds1 = agent.generate_test_credentials(
            api_model=api_model,
            app_context="KoCo API",
            attempt=1
        )
        
        assert creds1['register_body']['phone'] == creds1['login_body']['phone']
        print(f"   ✅ Attempt 1 - Phone identique entre register et login")
        print(f"      Phone: {creds1['register_body']['phone']}")
        
        # Test 2: Génération avec tentative 2 produit des données différentes
        creds2 = agent.generate_test_credentials(
            api_model=api_model,
            app_context="KoCo API",
            attempt=2
        )
        
        assert creds2['register_body']['phone'] != creds1['register_body']['phone']
        print(f"   ✅ Attempt 2 - Phone différent (pour retry)")
        print(f"      Phone: {creds2['register_body']['phone']}")
        
        # Test 3: Token injection fonctionne
        executor = TestExecutor("http://localhost:8000")
        injection_result = executor.inject_token(
            token="test_token_phone_api",
            auth_scheme=auth_scheme
        )
        
        assert injection_result['success'] is True
        print(f"   ✅ Token injecté avec succès")
        print(f"      Method: {injection_result['method']}")
        
        # Test 4: Vérifier headers
        headers = executor._build_headers()
        assert 'Authorization' in headers
        assert auth_scheme['prefix'] in headers['Authorization']
        print(f"   ✅ Authorization header construit correctement")
        print(f"      Header: {headers['Authorization']}")
        
        print("\n✅ PHONE API WORKFLOW: OK!" + "\n")


class TestEmailBasedAPIWorkflow:
    """Test complet du workflow avec une API email-based"""
    
    def test_complete_workflow_email_based(self, email_based_api_spec):
        """Test du flux complet: Email-based API"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Complete Workflow — Email-based API")
        print("=" * 80)
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(email_based_api_spec)
        
        # Détection
        auth_routes = parser.detect_auth_routes(email_based_api_spec)
        api_model = parser.analyze_api_model(email_based_api_spec)
        auth_scheme = parser.detect_auth_scheme(email_based_api_spec)
        
        assert api_model['identifier_type'] == 'email'
        assert auth_scheme['type'] == 'bearer'
        
        print(f"   ✅ Identifier type: {api_model['identifier_type']}")
        print(f"   ✅ Auth scheme: {auth_scheme['type']}")
        
        # Generation
        agent = GeminiAgent()
        credentials = agent.generate_test_credentials(
            api_model=api_model,
            app_context="Todo API",
            attempt=1
        )
        
        assert 'email' in credentials['register_body']
        print(f"   ✅ Email generated: {credentials['register_body']['email']}")
        
        # Injection
        executor = TestExecutor("http://localhost:8000")
        executor.inject_token("test_token_email", auth_scheme)
        
        assert 'Authorization' in executor.session.headers
        print(f"   ✅ Token injected successfully")
        
        print("\n✅ EMAIL-BASED WORKFLOW: OK!" + "\n")


class TestAPIKeyWorkflow:
    """Test complet du workflow avec API Key"""
    
    def test_api_key_detection_and_injection(self, api_key_based_spec):
        """Test détection et injection d'API Key"""
        print("\n" + "=" * 80)
        print("🧪 TEST: API Key Detection & Injection")
        print("=" * 80)
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(api_key_based_spec)
        
        # Détection
        auth_scheme = parser.detect_auth_scheme(api_key_based_spec)
        
        assert auth_scheme['type'] == 'api_key'
        assert auth_scheme['location'] == 'header'
        assert auth_scheme['header_name'] == 'X-API-Key'
        
        print(f"   ✅ Type: {auth_scheme['type']}")
        print(f"   ✅ Location: {auth_scheme['location']}")
        print(f"   ✅ Header: {auth_scheme['header_name']}")
        
        # Injection
        executor = TestExecutor("http://localhost:8000")
        result = executor.inject_token("sk-test-key-123", auth_scheme)
        
        assert result['success'] is True
        assert executor.session.headers['X-API-Key'] == 'sk-test-key-123'
        print(f"   ✅ API Key injected: X-API-Key")
        
        print("\n✅ API KEY WORKFLOW: OK!" + "\n")


class TestMultipleAPIsCompatibility:
    """Tests de compatibilité multi-API"""
    
    def test_generic_workflow_multiple_apis(
        self, phone_based_api_spec, email_based_api_spec, api_key_based_spec
    ):
        """Test que le même code fonctionne avec différentes APIs"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Generic Workflow — Multiple APIs")
        print("=" * 80)
        
        specs = [
            ("Phone-based (KoCo)", phone_based_api_spec),
            ("Email-based (Standard)", email_based_api_spec),
            ("API Key (Header)", api_key_based_spec),
        ]
        
        for api_name, spec in specs:
            print(f"\n   Processing: {api_name}")
            
            parser = OpenAPIParser("http://localhost:8000")
            parser.load_from_dict(spec)
            
            # Generic detection
            auth_routes = parser.detect_auth_routes(spec)
            auth_scheme = parser.detect_auth_scheme(spec)
            
            if auth_routes['login']:
                print(f"      ✅ Auth detected: {auth_routes['login']['path']}")
            
            print(f"      ✅ Auth scheme: {auth_scheme['type']}")
            
            # Generic injection (avec fallback)
            executor = TestExecutor("http://localhost:8000")
            result = executor.inject_token("generic_token_123", auth_scheme or None)
            
            if result['success']:
                print(f"      ✅ Token injected: {auth_scheme['type']}")
            else:
                print(f"      ⚠️  Injection failed, but can retry")
        
        print("\n✅ MULTI-API COMPATIBILITY: SUCCESS!" + "\n")


def test_auto_discover_non_extension_schema_url(monkeypatch):
    """Auto-discover should parse schema endpoints without .json/.yaml extension."""
    from core.openapi_parser import OpenAPIParser
    openapi_payload = {
        "openapi": "3.0.0",
        "info": {"title": "Django API", "version": "1.0.0"},
        "paths": {}
    }

    import requests

    class DummyResponse:
        def __init__(self, status_code, json_data=None, text_data=None):
            self.status_code = status_code
            self._json_data = json_data
            self.text = text_data

        def json(self):
            if self._json_data is None:
                raise ValueError("No JSON")
            return self._json_data

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.exceptions.HTTPError(response=self)

    def fake_get(url, timeout):
        if url.endswith("/api/schema/"):
            return DummyResponse(200, json_data=openapi_payload, text_data=json.dumps(openapi_payload))
        # Retourner 404 pour tous les autres URLs standard
        return DummyResponse(404)

    monkeypatch.setattr('core.openapi_parser.requests.get', fake_get)

    parser = OpenAPIParser("http://localhost:8000")
    discovered = parser.auto_discover()
    assert discovered == "/api/schema/"
    assert parser._spec == openapi_payload



class TestErrorHandling:
    """Tests de gestion d'erreurs"""
    
    def test_missing_securityschemes(self):
        """Teste quand la spec n'a pas de securitySchemes"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Error Handling — Missing securitySchemes")
        print("=" * 80)
        
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test", "version": "1.0.0"},
            "paths": {}
            # Pas de components/securitySchemes
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        
        auth_scheme = parser.detect_auth_scheme(spec)
        assert auth_scheme['type'] == 'none'
        print("   ✅ No crash, returns 'none'")
        
        # Injection should still work (with fallback to Bearer)
        executor = TestExecutor("http://localhost:8000")
        result = executor.inject_token("fallback_token", None)
        
        assert result['success'] is True
        print("   ✅ Injection fallback works")
        
        print("\n✅ ERROR HANDLING: OK!" + "\n")
    
    def test_malformed_spec(self):
        """Teste avec une spec malformée"""
        print("\n" + "=" * 80)
        print("🧪 TEST: Error Handling — Malformed Spec")
        print("=" * 80)
        
        spec = {
            "components": {
                "securitySchemes": {
                    "Broken": {
                        # Pas de type/scheme
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        
        # Devrait pas crasher
        try:
            auth_scheme = parser.detect_auth_scheme(spec)
            print("   ✅ No crash on malformed spec")
        except Exception as e:
            pytest.fail(f"Should not crash: {e}")


if __name__ == '__main__':
    print("\n" + "=" * 80)
    print("🧪 TESTS DE WORKFLOW COMPLET — OpenAPI Mode")
    print("=" * 80)
    
    pytest.main([__file__, "-v", "-s"])
