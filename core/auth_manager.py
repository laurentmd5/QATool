"""
core/auth_manager.py
Gestion de l'authentification pour les tests.
Supporte : JWT Bearer, Session Cookie, API Key header/param, Basic Auth.
"""

import requests
import json
import os
import base64
from typing import Optional
from datetime import datetime


class AuthConfig:
    """Configuration d'authentification déclarative."""
    
    def __init__(self, config: dict):
        """
        Initialise la config auth.
        
        config = {
            "type": "jwt",              # "jwt" | "session" | "api_key" | "basic" | "none"
            "login_endpoint": "/api/auth/login",
            "method": "POST",
            "credentials": {
                "email": "admin@test.com",  # ou "username"
                "password": "secret123"
            },
            "token_path": "token",      # notation pointée : "data.access_token"
            "header_name": "Authorization",
            "header_prefix": "Bearer",  # ou "Token ", ""
            "api_key": "",              # Pour type api_key
            "api_key_param": "",        # Si en query param au lieu d'header
            "refresh_endpoint": "",
            "refresh_before_expiry_s": 300
        }
        """
        self.type = config.get("type", "none")
        self.login_endpoint = config.get("login_endpoint", "")
        self.method = config.get("method", "POST")
        self.credentials = config.get("credentials", {})
        self.token_path = config.get("token_path", "token")
        self.header_name = config.get("header_name", "Authorization")
        self.header_prefix = config.get("header_prefix", "Bearer")
        self.api_key = config.get("api_key", "") or os.environ.get("AUTH_API_KEY", "")
        self.api_key_param = config.get("api_key_param", "")
        self.refresh_endpoint = config.get("refresh_endpoint", "")
        self.refresh_before_expiry_s = config.get("refresh_before_expiry_s", 300)
        
        # Supporter variables d'environnement pour credentials
        if "username" in self.credentials and not self.credentials["username"]:
            self.credentials["username"] = os.environ.get("AUTH_USERNAME", "")
        if "email" in self.credentials and not self.credentials["email"]:
            self.credentials["email"] = os.environ.get("AUTH_EMAIL", "")
        if "password" in self.credentials and not self.credentials["password"]:
            self.credentials["password"] = os.environ.get("AUTH_PASSWORD", "")
    
    @classmethod
    def from_dict(cls, config: dict) -> "AuthConfig":
        """Factory method."""
        return cls(config)
    
    def is_configured(self) -> bool:
        """Retourne True si une auth est configurée."""
        if self.type == "none":
            return False
        if self.type in ["jwt", "session"]:
            return bool(self.login_endpoint and self.credentials)
        if self.type == "api_key":
            return bool(self.api_key)
        if self.type == "basic":
            return bool(self.credentials.get("username") and self.credentials.get("password"))
        return False


class AuthManager:
    """Effectue la séquence d'authentification."""
    
    def __init__(self, base_url: str, config: AuthConfig, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.config = config
        self.timeout = timeout
        self._token: Optional[str] = None
        self._token_obtained_at: Optional[float] = None
    
    def authenticate(self, session: requests.Session) -> dict:
        """
        Effectue la séquence de login et configure la session.
        
        Retourne un rapport d'authentification :
        {
            "success": True,
            "type": "jwt",
            "token_preview": "eyJ...abc",
            "header_injected": "Authorization: Bearer eyJ...",
            "message": "Authentification JWT réussie"
        }
        
        Lève AuthenticationError si le login échoue.
        """
        if self.config.type == "jwt":
            return self._authenticate_jwt(session)
        elif self.config.type == "session":
            return self._authenticate_session(session)
        elif self.config.type == "api_key":
            return self._authenticate_api_key(session)
        elif self.config.type == "basic":
            return self._authenticate_basic(session)
        else:
            return {"success": True, "message": "Aucune authentification configurée"}
    
    def _authenticate_jwt(self, session: requests.Session) -> dict:
        """Effectue le login JWT."""
        url = self.base_url + self.config.login_endpoint
        
        try:
            resp = session.request(
                self.config.method,
                url,
                json=self.config.credentials,
                timeout=self.timeout,
                verify=False
            )
            
            if not (200 <= resp.status_code < 300):
                raise AuthenticationError(
                    f"Login échoué (HTTP {resp.status_code}): {resp.text[:200]}"
                )
            
            # Extraire le token
            try:
                data = resp.json()
            except json.JSONDecodeError:
                raise AuthenticationError(f"Réponse non-JSON: {resp.text[:200]}")
            
            token = self._extract_token(data, self.config.token_path)
            if not token:
                raise AuthenticationError(
                    f"Token introuvable au chemin '{self.config.token_path}'. "
                    f"Réponse: {json.dumps(data)[:300]}"
                )
            
            self._token = token
            self._inject_jwt(session, token)
            
            preview = self._truncate_token(token)
            return {
                "success": True,
                "type": "jwt",
                "token_preview": preview,
                "header_injected": f"{self.config.header_name}: {self.config.header_prefix} {preview}",
                "message": f"Authentification JWT réussie — token injecté en {self.config.header_name} header"
            }
        
        except AuthenticationError as e:
            raise
        except Exception as e:
            raise AuthenticationError(f"Erreur auth JWT: {str(e)}")
    
    def _authenticate_session(self, session: requests.Session) -> dict:
        """Effectue le login session (cookies)."""
        url = self.base_url + self.config.login_endpoint
        
        try:
            resp = session.request(
                self.config.method,
                url,
                json=self.config.credentials,
                timeout=self.timeout,
                verify=False
            )
            
            if not (200 <= resp.status_code < 300):
                raise AuthenticationError(
                    f"Login échoué (HTTP {resp.status_code}): {resp.text[:200]}"
                )
            
            # Les cookies sont automatiquement dans session.cookies
            cookies_str = "; ".join([f"{k}={v}" for k, v in session.cookies.items()])
            
            return {
                "success": True,
                "type": "session",
                "cookies": list(session.cookies.keys()),
                "message": f"Authentification session réussie — {len(session.cookies)} cookie(s) défini(s): {cookies_str[:100]}"
            }
        
        except AuthenticationError as e:
            raise
        except Exception as e:
            raise AuthenticationError(f"Erreur auth session: {str(e)}")
    
    def _authenticate_api_key(self, session: requests.Session) -> dict:
        """Injecte la clé API."""
        self._inject_api_key(session)
        
        preview = self._truncate_token(self.config.api_key)
        target = self.config.api_key_param if self.config.api_key_param else "header"
        
        return {
            "success": True,
            "type": "api_key",
            "key_preview": preview,
            "location": target,
            "message": f"Clé API injectée en {target}: {preview}"
        }
    
    def _authenticate_basic(self, session: requests.Session) -> dict:
        """Injecte l'auth Basic (Base64)."""
        username = self.config.credentials.get("username", "")
        password = self.config.credentials.get("password", "")
        
        self._inject_basic(session, username, password)
        
        return {
            "success": True,
            "type": "basic",
            "user": username,
            "message": f"Authentification Basic configurée pour {username}"
        }
    
    def _extract_token(self, response_json: dict, path: str) -> Optional[str]:
        """
        Extrait une valeur depuis un dict JSON avec notation pointée.
        "data.access_token" → response_json["data"]["access_token"]
        """
        parts = path.split(".")
        current = response_json
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        
        return str(current) if current else None
    
    def _inject_jwt(self, session: requests.Session, token: str):
        """Injecte le JWT dans le header Authorization."""
        prefix = self.config.header_prefix
        if prefix and not prefix.endswith(" "):
            prefix += " "
        value = f"{prefix}{token}".strip()
        session.headers[self.config.header_name] = value
    
    def _inject_api_key(self, session: requests.Session):
        """Injecte la clé API."""
        if self.config.api_key_param:
            # Sera géré au niveau du step (ajouter en query param)
            pass
        else:
            # Header par défaut
            session.headers[self.config.header_name] = self.config.api_key
    
    def _inject_basic(self, session: requests.Session, username: str, password: str):
        """Injecte l'auth Basic."""
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        session.headers["Authorization"] = f"Basic {credentials}"
    
    @staticmethod
    def _truncate_token(token: str, length: int = 20) -> str:
        """Tronque un token pour l'affichage (sécurité)."""
        if len(token) <= length:
            return token
        return f"{token[:length]}..." if len(token) > length else token
    
    def refresh_if_needed(self, session: requests.Session) -> bool:
        """
        Rafraîchit le token si refresh_endpoint est configuré.
        Retourne True si rafraîchi.
        """
        if not self._token or not self.config.refresh_endpoint:
            return False
        
        # Simplifié : pas de gestion d'expiration (nécessiterait plus de contexte)
        # À enrichir selon les besoins
        return False


class AuthenticationError(Exception):
    """Levée quand la séquence d'authentification échoue."""
    pass
