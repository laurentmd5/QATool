"""
tests/test_jwt_injection_fix.py
═════════════════════════════════════════════════════════════════════════════════
Tests unitaires pour le FIX JWT Injection Intelligente

Couvre:
  1. Détection automatique du schéma d'auth (Bearer, API Key, Basic, OAuth2, custom)
  2. Injection intelligente du token selon le schéma détecté
  3. Fallback robuste quand détection échoue
  4. Support multi-API (générique)
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from core.openapi_parser import OpenAPIParser
from core.test_executor import TestExecutor


class TestDetectAuthScheme:
    """Tests pour OpenAPIParser.detect_auth_scheme()"""
    
    def test_detect_bearer_token(self):
        """Détecte HTTP Bearer token (JWT, OAuth2, etc.)"""
        spec = {
            "components": {
                "securitySchemes": {
                    "bearerAuth": {
                        "type": "http",
                        "scheme": "bearer",
                        "bearerFormat": "JWT"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'bearer'
        assert scheme['location'] == 'header'
        assert scheme['header_name'] == 'Authorization'
        assert scheme['prefix'] == 'Bearer'
        assert scheme['confidence'] >= 0.95
        print(f"✅ Bearer detection: {scheme['description']}")
    
    def test_detect_api_key_header(self):
        """Détecte API Key en header"""
        spec = {
            "components": {
                "securitySchemes": {
                    "ApiKeyAuth": {
                        "type": "apiKey",
                        "in": "header",
                        "name": "X-API-Key"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'api_key'
        assert scheme['location'] == 'header'
        assert scheme['header_name'] == 'X-API-Key'
        assert scheme['prefix'] is None
        assert scheme['confidence'] >= 0.95
        print(f"✅ API Key (header) detection: {scheme['description']}")
    
    def test_detect_api_key_query(self):
        """Détecte API Key en query param"""
        spec = {
            "components": {
                "securitySchemes": {
                    "ApiKeyQuery": {
                        "type": "apiKey",
                        "in": "query",
                        "name": "api_key"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'api_key'
        assert scheme['location'] == 'query'
        assert scheme['header_name'] == 'api_key'
        print(f"✅ API Key (query) detection: {scheme['description']}")
    
    def test_detect_basic_auth(self):
        """Détecte HTTP Basic Auth"""
        spec = {
            "components": {
                "securitySchemes": {
                    "BasicAuth": {
                        "type": "http",
                        "scheme": "basic"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'basic'
        assert scheme['header_name'] == 'Authorization'
        assert scheme['prefix'] == 'Basic'
        print(f"✅ Basic Auth detection: {scheme['description']}")
    
    def test_detect_oauth2(self):
        """Détecte OAuth2"""
        spec = {
            "components": {
                "securitySchemes": {
                    "OAuth2": {
                        "type": "oauth2",
                        "flows": {
                            "implicit": {
                                "authorizationUrl": "https://example.com/oauth/authorize",
                                "scopes": {"read": "Read access"}
                            }
                        }
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'oauth2'
        assert scheme['location'] == 'header'
        assert scheme['prefix'] == 'Bearer'
        print(f"✅ OAuth2 detection: {scheme['description']}")
    
    def test_detect_custom_http_scheme(self):
        """Détecte custom HTTP scheme (ex: Token, Digest)"""
        spec = {
            "components": {
                "securitySchemes": {
                    "CustomToken": {
                        "type": "http",
                        "scheme": "Token"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'custom'
        assert scheme['header_name'] == 'Authorization'
        assert scheme['prefix'] == 'Token'
        print(f"✅ Custom HTTP scheme detection: {scheme['description']}")
    
    def test_detect_openid_connect(self):
        """Détecte OpenID Connect"""
        spec = {
            "components": {
                "securitySchemes": {
                    "OpenID": {
                        "type": "openIdConnect",
                        "openIdConnectUrl": "https://example.com/.well-known/openid-configuration"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'openid'
        assert scheme['prefix'] == 'Bearer'
        print(f"✅ OpenID Connect detection: {scheme['description']}")
    
    def test_detect_pattern_matching(self):
        """Détecte par pattern matching si type n'est pas explicite"""
        spec = {
            "components": {
                "securitySchemes": {
                    "bearerAuth": {
                        # Pas de type/scheme explicite, mais le nom en dit long
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        # Devrait détecter "bearer" depuis le nom "bearerAuth"
        assert scheme['type'] == 'bearer'
        assert scheme['confidence'] >= 0.70
        print(f"✅ Pattern matching detection: {scheme['description']}")
    
    def test_no_auth_detected(self):
        """Retourne 'none' quand pas d'auth dans la spec"""
        spec = {
            "components": {},
            "paths": {}
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'none'
        assert scheme['confidence'] == 0.0
        print(f"✅ No auth detected: {scheme['description']}")
    
    def test_swagger_2_api_key_detection(self):
        """Détecte API Key en Swagger 2.0 format"""
        spec = {
            "swagger": "2.0",
            "securityDefinitions": {
                "ApiKeyAuth": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-Token"
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        assert scheme['type'] == 'api_key'
        assert scheme['header_name'] == 'X-Token'
        print(f"✅ Swagger 2.0 API Key detection: {scheme['description']}")


class TestInjectToken:
    """Tests pour TestExecutor.inject_token()"""
    
    def test_inject_bearer_token(self):
        """Injecte Bearer token dans Authorization header"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'bearer',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Bearer'
        }
        
        token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.signature"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert result['method'] == 'bearer'
        assert result['location'] == 'header:Authorization'
        assert executor.session.headers['Authorization'] == f"Bearer {token}"
        print(f"✅ Bearer token injection: {result['message']}")
    
    def test_inject_api_key_header(self):
        """Injecte API Key en header"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'api_key',
            'location': 'header',
            'header_name': 'X-API-Key',
            'prefix': None
        }
        
        token = "sk-1234567890abcdefgh"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert result['method'] == 'api_key'
        assert result['location'] == 'header:X-API-Key'
        assert executor.session.headers['X-API-Key'] == token
        print(f"✅ API Key (header) injection: {result['message']}")
    
    def test_inject_basic_auth(self):
        """Injecte Basic Auth"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'basic',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Basic'
        }
        
        token = "user:password"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert result['method'] == 'basic'
        assert 'Authorization' in executor.session.headers
        assert executor.session.headers['Authorization'].startswith('Basic ')
        print(f"✅ Basic Auth injection: {result['message']}")
    
    def test_inject_custom_scheme(self):
        """Injecte custom scheme (ex: Token prefix)"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'custom',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Token'
        }
        
        token = "xyz789"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert result['method'] == 'custom'
        assert executor.session.headers['Authorization'] == 'Token xyz789'
        print(f"✅ Custom scheme injection: {result['message']}")
    
    def test_inject_oauth2_token(self):
        """Injecte OAuth2 token (Bearer)"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'oauth2',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Bearer'
        }
        
        token = "access_token_xyz"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert result['method'] == 'oauth2'
        assert executor.session.headers['Authorization'] == f"Bearer {token}"
        print(f"✅ OAuth2 token injection: {result['message']}")
    
    def test_injection_with_none_scheme(self):
        """Injecte avec scheme=None, utilise Bearer par défaut"""
        executor = TestExecutor("http://localhost:8000")
        
        token = "fallback_token"
        result = executor.inject_token(token, auth_scheme=None)
        
        assert result['success'] is True
        assert executor.session.headers['Authorization'] == f"Bearer {token}"
        print(f"✅ Fallback injection (Bearer): {result['message']}")
    
    def test_injection_empty_token(self):
        """Rejette injection avec token vide"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {'type': 'bearer', 'prefix': 'Bearer'}
        
        result = executor.inject_token("", auth_scheme)
        
        assert result['success'] is False
        print(f"✅ Empty token rejection: {result['message']}")
    
    def test_injection_updates_session_headers(self):
        """Vérifie que session.headers est bien mis à jour"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'bearer',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Bearer'
        }
        
        token = "test_token_123"
        executor.inject_token(token, auth_scheme)
        
        # Vérifier que session.headers et _default_headers sont synchro
        assert executor.session.headers['Authorization'] == f"Bearer {token}"
        assert executor._default_headers['Authorization'] == f"Bearer {token}"
        print(f"✅ Session headers sync: OK")
    
    def test_injection_token_preview(self):
        """Vérifie que le message affiche un aperçu du token"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {
            'type': 'bearer',
            'location': 'header',
            'header_name': 'Authorization',
            'prefix': 'Bearer'
        }
        
        long_token = "a" * 100
        result = executor.inject_token(long_token, auth_scheme)
        
        # Message devrait contenir un aperçu tronqué
        assert '...' in result['message'] or 'aaaaaa' in result['message']
        print(f"✅ Token preview in message: OK")


class TestIntegrationAuthSchemeAndInjection:
    """Tests d'intégration: détection + injection ensemble"""
    
    def test_full_flow_bearer(self):
        """Test complet: Détecter Bearer → Injecter Bearer"""
        spec = {
            "components": {
                "securitySchemes": {
                    "bearerAuth": {
                        "type": "http",
                        "scheme": "bearer"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        
        # 1. Détecter le scheme
        auth_scheme = parser.detect_auth_scheme(spec)
        assert auth_scheme['type'] == 'bearer'
        
        # 2. Injecter le token
        executor = TestExecutor("http://localhost:8000")
        token = "jwt_token_xyz"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert 'Bearer' in executor.session.headers['Authorization']
        print(f"✅ Full flow (Bearer): Detected → Injected")
    
    def test_full_flow_api_key(self):
        """Test complet: Détecter API Key → Injecter API Key"""
        spec = {
            "components": {
                "securitySchemes": {
                    "ApiKey": {
                        "type": "apiKey",
                        "in": "header",
                        "name": "X-API-Key"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        
        # 1. Détecter le scheme
        auth_scheme = parser.detect_auth_scheme(spec)
        assert auth_scheme['type'] == 'api_key'
        
        # 2. Injecter le token
        executor = TestExecutor("http://localhost:8000")
        token = "sk-test-key"
        result = executor.inject_token(token, auth_scheme)
        
        assert result['success'] is True
        assert executor.session.headers['X-API-Key'] == token
        print(f"✅ Full flow (API Key): Detected → Injected")
    
    def test_fallback_on_detection_error(self):
        """Test fallback quand détection échoue: utiliser Bearer par défaut"""
        spec = {} # Spec vide, pas de securitySchemes
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        
        # Détection retourne 'none'
        auth_scheme = parser.detect_auth_scheme(spec)
        assert auth_scheme['type'] == 'none'
        
        # Mais injection fonctionne quand même (avec fallback Bearer)
        executor = TestExecutor("http://localhost:8000")
        token = "fallback_token"
        result = executor.inject_token(token, auth_scheme=None)
        
        assert result['success'] is True
        print(f"✅ Fallback on detection error: OK")


class TestRobustness:
    """Tests de robustesse et gestion d'erreurs"""
    
    def test_malformed_auth_scheme(self):
        """Gère les schémas malformés gracieusement"""
        spec = {
            "components": {
                "securitySchemes": {
                    "Incomplete": {
                        "type": "unknown_type"
                    }
                }
            }
        }
        
        parser = OpenAPIParser("http://localhost:8000")
        parser.load_from_dict(spec)
        scheme = parser.detect_auth_scheme(spec)
        
        # Devrait retourner 'none' au lieu de crasher
        assert scheme['type'] == 'none'
        print(f"✅ Malformed scheme handling: OK")
    
    def test_injection_exception_handling(self):
        """Gère les exceptions d'injection gracieusement"""
        executor = TestExecutor("http://localhost:8000")
        
        # Passer une auth_scheme invalide
        invalid_scheme = None
        token = "test"
        
        # Devrait pas lever d'exception
        result = executor.inject_token(token, invalid_scheme)
        assert result['success'] is True  # Fallback works
        print(f"✅ Exception handling in injection: OK")
    
    def test_very_long_token(self):
        """Gère les tokens très longs"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {'type': 'bearer', 'prefix': 'Bearer'}
        
        long_token = "x" * 5000
        result = executor.inject_token(long_token, auth_scheme)
        
        assert result['success'] is True
        assert len(executor.session.headers['Authorization']) > 5000
        print(f"✅ Very long token handling: OK")
    
    def test_special_characters_in_token(self):
        """Gère les caractères spéciaux dans le token"""
        executor = TestExecutor("http://localhost:8000")
        auth_scheme = {'type': 'bearer', 'prefix': 'Bearer'}
        
        special_token = "eyJ.aGVsbG8gd29ybGQh.xyz/?#&="
        result = executor.inject_token(special_token, auth_scheme)
        
        assert result['success'] is True
        assert executor.session.headers['Authorization'] == f"Bearer {special_token}"
        print(f"✅ Special characters in token: OK")


if __name__ == '__main__':
    print("\n" + "=" * 80)
    print("🧪 TESTS UNITAIRES — JWT Injection Intelligente")
    print("=" * 80 + "\n")
    
    pytest.main([__file__, "-v", "-s"])
