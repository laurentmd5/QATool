"""
tests/test_adaptive_auth.py
═════════════════════════════════════════════════════════════════════════════════
Comprehensive tests for the adaptive authentication system.

Tests all components:
  - analyze_api_model() — deep API model analysis
  - _generate_smart_credentials() — intelligent credential generation
  - _ensure_credentials_coherence() — login/register credential matching
  - run_auth_flow() — retry logic with error analysis
  - Multi-API type support (phone-based, email-based, username-based)

Run with: pytest tests/test_adaptive_auth.py -v
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.openapi_parser import OpenAPIParser
from core.gemini_agent import GeminiAgent
from core.test_executor import TestExecutor


class TestAnalyzeApiModel:
    """Tests for analyze_api_model() — deep API model analysis."""
    
    def test_analyze_email_based_api(self):
        """Test analysis of email-based authentication API."""
        spec = {
            'paths': {
                '/auth/register': {
                    'post': {
                        'operationId': 'register',
                        'summary': 'User registration',
                        'requestBody': {
                            'required': True,
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'email': {'type': 'string', 'format': 'email'},
                                    'password': {'type': 'string', 'minLength': 8},
                                    'name': {'type': 'string'},
                                    'role': {'type': 'string', 'enum': ['user', 'admin']}
                                },
                                'required': ['email', 'password']
                            }}}
                        },
                        'responses': {'201': {'description': 'Created'}}
                    }
                },
                '/auth/login': {
                    'post': {
                        'operationId': 'login',
                        'summary': 'User login',
                        'requestBody': {
                            'required': True,
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'email': {'type': 'string'},
                                    'password': {'type': 'string'}
                                },
                                'required': ['email', 'password']
                            }}}
                        },
                        'responses': {'200': {
                            'description': 'OK',
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'access_token': {'type': 'string'},
                                    'token_type': {'type': 'string'}
                                }
                            }}}
                        }}
                    }
                }
            },
            'info': {'title': 'Test API', 'version': '1.0'}
        }
        
        parser = OpenAPIParser('http://localhost:5000')
        model = parser.analyze_api_model(spec)
        
        assert model['identifier_type'] == 'email'
        assert model['identifier_field'] == 'email'
        assert model['password_field'] == 'password'
        assert 'email' in model['register_fields']
        assert 'password' in model['register_fields']
        assert model['register_fields']['email']['required'] == True
        assert model['roles'] == ['user', 'admin']
        assert model['auth_response']['token_field'] == 'access_token'
    
    def test_analyze_phone_based_api(self):
        """Test analysis of phone-based authentication API."""
        spec = {
            'paths': {
                '/v1/auth/register': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'phone': {'type': 'string', 'format': 'phone'},
                                    'password': {'type': 'string'},
                                    'country_code': {'type': 'string'}
                                },
                                'required': ['phone', 'password']
                            }}}
                        }
                    }
                },
                '/v1/auth/login': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'phone': {'type': 'string'},
                                    'password': {'type': 'string'}
                                },
                                'required': ['phone', 'password']
                            }}}
                        },
                        'responses': {'200': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'jwt': {'type': 'string'}
                                }
                            }}}
                        }}
                    }
                }
            }
        }
        
        parser = OpenAPIParser('http://localhost:8000')
        model = parser.analyze_api_model(spec)
        
        assert model['identifier_type'] == 'phone'
        assert model['identifier_field'] == 'phone'
        assert 'phone' in model['register_fields']
        assert model['auth_response']['token_field'] == 'jwt'
    
    def test_analyze_username_based_api(self):
        """Test analysis of username-based authentication API."""
        spec = {
            'paths': {
                '/auth/register': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'username': {'type': 'string'},
                                    'email': {'type': 'string'},
                                    'password': {'type': 'string'}
                                },
                                'required': ['username', 'password']
                            }}}
                        }
                    }
                },
                '/auth/login': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'username': {'type': 'string'},
                                    'password': {'type': 'string'}
                                },
                                'required': ['username', 'password']
                            }}}
                        },
                        'responses': {'200': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'token': {'type': 'string'}
                                }
                            }}}
                        }}
                    }
                }
            }
        }
        
        parser = OpenAPIParser('http://localhost:5000')
        model = parser.analyze_api_model(spec)
        
        assert model['identifier_type'] == 'username'
        assert model['identifier_field'] == 'username'
        assert 'username' in model['register_fields']
        assert model['auth_response']['token_field'] == 'token'
    
    def test_analyze_with_refs(self):
        """Test analysis with $ref resolution."""
        spec = {
            'components': {
                'schemas': {
                    'RegisterRequest': {
                        'type': 'object',
                        'properties': {
                            'email': {'type': 'string'},
                            'password': {'type': 'string'}
                        },
                        'required': ['email', 'password']
                    }
                }
            },
            'paths': {
                '/auth/register': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                '$ref': '#/components/schemas/RegisterRequest'
                            }}}
                        }
                    }
                },
                '/auth/login': {
                    'post': {
                        'requestBody': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'email': {'type': 'string'},
                                    'password': {'type': 'string'}
                                },
                                'required': ['email', 'password']
                            }}}
                        },
                        'responses': {'200': {
                            'content': {'application/json': {'schema': {
                                'type': 'object',
                                'properties': {
                                    'access_token': {'type': 'string'}
                                }
                            }}}
                        }}
                    }
                }
            }
        }
        
        parser = OpenAPIParser('http://localhost:5000')
        model = parser.analyze_api_model(spec)
        
        assert model['identifier_type'] == 'email'
        assert 'email' in model['register_fields']


class TestGenerateSmartCredentials:
    """Tests for _generate_smart_credentials() — intelligent generation without Gemini."""
    
    def test_email_based_credentials(self):
        """Test credential generation for email-based API."""
        api_model = {
            'identifier_type': 'email',
            'identifier_field': 'email',
            'password_field': 'password',
            'register_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True},
                'name': {'type': 'string', 'required': False}
            },
            'login_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': []
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        # Both register and login should have same email and password
        assert creds['register_body']['email'] == creds['login_body']['email']
        assert creds['register_body']['password'] == creds['login_body']['password']
        assert '@' in creds['register_body']['email']
        assert len(creds['register_body']['password']) >= 8
    
    def test_phone_based_credentials(self):
        """Test credential generation for phone-based API."""
        api_model = {
            'identifier_type': 'phone',
            'identifier_field': 'phone',
            'password_field': 'password',
            'register_fields': {
                'phone': {'type': 'string', 'required': True, 'format': 'phone'},
                'password': {'type': 'string', 'required': True},
                'country_code': {'type': 'string', 'required': False}
            },
            'login_fields': {
                'phone': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': []
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        # Phone credentials must match
        assert creds['register_body']['phone'] == creds['login_body']['phone']
        assert creds['register_body']['password'] == creds['login_body']['password']
        assert creds['register_body']['phone'].startswith('+')
    
    def test_username_based_credentials(self):
        """Test credential generation for username-based API."""
        api_model = {
            'identifier_type': 'username',
            'identifier_field': 'username',
            'password_field': 'password',
            'register_fields': {
                'username': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True},
                'email': {'type': 'string', 'required': False}
            },
            'login_fields': {
                'username': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': []
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        assert creds['register_body']['username'] == creds['login_body']['username']
        assert creds['register_body']['password'] == creds['login_body']['password']
    
    def test_attempt_variance(self):
        """Test that different attempts generate different credentials."""
        api_model = {
            'identifier_type': 'email',
            'identifier_field': 'email',
            'password_field': 'password',
            'register_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'login_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': []
        }
        
        agent = GeminiAgent()
        creds1 = agent._generate_smart_credentials(api_model, attempt=1)
        creds2 = agent._generate_smart_credentials(api_model, attempt=2)
        
        # Different attempts should generate different emails
        assert creds1['register_body']['email'] != creds2['register_body']['email']


class TestEnsureCredentialsCoherence:
    """Tests for _ensure_credentials_coherence() — login/register matching."""
    
    def test_coherence_email(self):
        """Test coherence enforcement for email credentials."""
        api_model = {
            'identifier_type': 'email',
            'identifier_field': 'email',
            'password_field': 'password'
        }
        
        data = {
            'register_body': {
                'email': 'test@example.com',
                'password': 'Password123'
            },
            'login_body': {
                'email': 'different@example.com',  # Different!
                'password': 'Password123'
            }
        }
        
        agent = GeminiAgent()
        corrected = agent._ensure_credentials_coherence(data, api_model)
        
        # Should enforce coherence
        assert corrected['login_body']['email'] == corrected['register_body']['email']
    
    def test_coherence_password(self):
        """Test coherence enforcement for password credentials."""
        api_model = {
            'identifier_type': 'email',
            'identifier_field': 'email',
            'password_field': 'password'
        }
        
        data = {
            'register_body': {
                'email': 'test@example.com',
                'password': 'Password123'
            },
            'login_body': {
                'email': 'test@example.com',
                'password': 'DifferentPassword456'  # Different!
            }
        }
        
        agent = GeminiAgent()
        corrected = agent._ensure_credentials_coherence(data, api_model)
        
        # Should enforce coherence
        assert corrected['login_body']['password'] == corrected['register_body']['password']


class TestAnalyzeAuthError:
    """Tests for _analyze_auth_error() — error analysis and retry strategy."""
    
    def test_strategy_user_exists(self):
        """Test strategy when user already exists (409)."""
        executor = TestExecutor('http://localhost:5000')
        result = {
            'register_status': 409,
            'login_result': {},
            'error': 'User already exists'
        }
        
        strategy = executor._analyze_auth_error(result)
        assert strategy == 'retry_existing'
    
    def test_strategy_invalid_data(self):
        """Test strategy when data is invalid (400/422)."""
        executor = TestExecutor('http://localhost:5000')
        result = {
            'register_status': 422,
            'login_result': {},
            'error': 'Validation error'
        }
        
        strategy = executor._analyze_auth_error(result)
        assert strategy == 'retry_new_data'
    
    def test_strategy_login_failed_with_valid_register(self):
        """Test strategy when login fails after successful register (401)."""
        executor = TestExecutor('http://localhost:5000')
        result = {
            'register_status': 201,
            'login_result': {'response_status': 401},
            'error': 'Login failed'
        }
        
        strategy = executor._analyze_auth_error(result)
        assert strategy == 'retry_new_data'
    
    def test_strategy_stop_on_not_found(self):
        """Test strategy when endpoint not found (404)."""
        executor = TestExecutor('http://localhost:5000')
        result = {
            'register_status': 404,
            'login_result': {},
            'error': 'Not found'
        }
        
        strategy = executor._analyze_auth_error(result)
        assert strategy == 'stop'
    
    def test_strategy_stop_on_server_error(self):
        """Test strategy when server errors out (500)."""
        executor = TestExecutor('http://localhost:5000')
        result = {
            'register_status': 0,
            'login_result': {'response_status': 500},
            'error': 'Server error'
        }
        
        strategy = executor._analyze_auth_error(result)
        assert strategy == 'stop'


class TestRunAuthFlowRetry:
    """Tests for run_auth_flow() — retry logic with multiple attempts."""
    
    def test_backward_compatibility_simple_format(self):
        """Test that old run_auth_flow(auth_routes, credentials) still works."""
        auth_routes = {'login': None}
        credentials = {'register_body': {}, 'login_body': {}}
        
        executor = TestExecutor('http://localhost:5000')
        result = executor.run_auth_flow(auth_routes, credentials)
        
        # Should return a valid result dict with attempts key
        assert 'success' in result
        assert 'attempts' in result
        assert result['attempts'] >= 1


class TestMultiApiTypeSupport:
    """Integration tests for different API types."""
    
    def test_email_based_flow(self):
        """Test complete flow for email-based API model."""
        api_model = {
            'identifier_type': 'email',
            'identifier_field': 'email',
            'password_field': 'password',
            'register_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True, 'minLength': 8}
            },
            'login_fields': {
                'email': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': ['user', 'admin'],
            'auth_response': {'token_field': 'access_token'}
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        # Verify structure
        assert 'email' in creds['register_body']
        assert 'password' in creds['register_body']
        assert creds['register_body']['email'] == creds['login_body']['email']
        assert creds['register_body']['password'] == creds['login_body']['password']
        assert '@' in creds['register_body']['email']
        assert len(creds['register_body']['password']) >= 8
    
    def test_phone_based_flow(self):
        """Test complete flow for phone-based API model."""
        api_model = {
            'identifier_type': 'phone',
            'identifier_field': 'phone',
            'password_field': 'password',
            'register_fields': {
                'phone': {'type': 'string', 'required': True, 'format': 'phone'},
                'password': {'type': 'string', 'required': True}
            },
            'login_fields': {
                'phone': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': [],
            'auth_response': {'token_field': 'jwt'}
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        # Verify E.164 format
        assert creds['register_body']['phone'].startswith('+')
        assert len(creds['register_body']['phone']) >= 10
        assert creds['register_body']['phone'] == creds['login_body']['phone']
    
    def test_username_based_flow(self):
        """Test complete flow for username-based API model."""
        api_model = {
            'identifier_type': 'username',
            'identifier_field': 'username',
            'password_field': 'password',
            'register_fields': {
                'username': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True},
                'email': {'type': 'string', 'required': False}
            },
            'login_fields': {
                'username': {'type': 'string', 'required': True},
                'password': {'type': 'string', 'required': True}
            },
            'roles': [],
            'auth_response': {'token_field': 'token'}
        }
        
        agent = GeminiAgent()
        creds = agent._generate_smart_credentials(api_model, attempt=1)
        
        assert creds['register_body']['username'] == creds['login_body']['username']
        assert creds['register_body']['password'] == creds['login_body']['password']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
