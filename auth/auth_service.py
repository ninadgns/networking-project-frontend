"""
Authentication service for handling user registration and login
"""

import requests
import json
import os
from typing import Tuple, Optional
from pathlib import Path

from config import AppConfig 

class AuthService:
    """Service for handling authentication with the FastAPI server"""
    
    def __init__(self, api_base_url: str = None):
        # Use centralized config if no URL provided
        self.api_base_url = api_base_url or AppConfig.get_api_url()
        self.access_token: Optional[str] = None
        self.current_user: Optional[str] = None
        self.token_file = Path.home() / ".file_transfer_client" / "auth_token.json"
        
        # Create directory if it doesn't exist
        self.token_file.parent.mkdir(exist_ok=True)
    
    def _save_token(self):
        """Save token and user info to persistent storage"""
        try:
            token_data = {
                'access_token': self.access_token,
                'current_user': self.current_user
            }
            with open(self.token_file, 'w') as f:
                json.dump(token_data, f)
        except Exception as e:
            print(f"Failed to save token: {e}")
    
    def _load_token(self) -> bool:
        """Load token from persistent storage"""
        try:
            if self.token_file.exists():
                with open(self.token_file, 'r') as f:
                    token_data = json.load(f)
                    self.access_token = token_data.get('access_token')
                    self.current_user = token_data.get('current_user')
                    return True
        except Exception as e:
            print(f"Failed to load token: {e}")
        return False
    
    def _clear_token_file(self):
        """Clear the saved token file"""
        try:
            if self.token_file.exists():
                self.token_file.unlink()
        except Exception as e:
            print(f"Failed to clear token file: {e}")
    
    def validate_token(self) -> Tuple[bool, str]:
        """Validate the current token with the server"""
        if not self.access_token:
            return False, "No token available"
        
        try:
            headers = {'Authorization': f'Bearer {self.access_token}'}
            response = requests.get(
                f"{self.api_base_url}/validate-token",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return True, "Token is valid"
            else:
                # Token is invalid, clear it
                self.logout()
                return False, "Token is invalid or expired"
                
        except requests.exceptions.RequestException as e:
            return False, f"Network error: {str(e)}"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    def load_saved_session(self) -> Tuple[bool, str]:
        """Load and validate saved session on app startup"""
        if self._load_token():
            is_valid, message = self.validate_token()
            if is_valid:
                return True, f"Auto-logged in as: {self.current_user}"
            else:
                return False, message
        return False, "No saved session found"
    
    def register(self, username: str, email: str, password: str) -> Tuple[bool, str]:
        """Register a new user"""
        data = {
            'username': username,
            'email': email,
            'password': password
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/register",
                data=data,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                return True, result.get('message', 'User registered successfully')
            else:
                error_detail = response.json().get('detail', 'Registration failed')
                return False, error_detail
                
        except requests.exceptions.RequestException as e:
            return False, f"Network error: {str(e)}"
        except Exception as e:
            return False, f"Registration error: {str(e)}"
    
    def login(self, email: str, password: str) -> Tuple[bool, str]:
        """Login user and get JWT token"""
        data = {
            'email': email,
            'password': password
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/login",
                data=data,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                access_token = result.get('access_token')
                
                if access_token:
                    self.access_token = access_token
                    self.current_user = email
                    self._save_token()  # Save token persistently
                    return True, "Login successful"
                else:
                    return False, "No access token received"
            else:
                error_detail = response.json().get('detail', 'Login failed')
                return False, error_detail
                
        except requests.exceptions.RequestException as e:
            return False, f"Network error: {str(e)}"
        except Exception as e:
            return False, f"Login error: {str(e)}"
    
    def logout(self):
        """Logout user and clear token"""
        self.access_token = None
        self.current_user = None
        self._clear_token_file()  # Clear saved token
    
    def is_authenticated(self) -> bool:
        """Check if user is authenticated"""
        return self.access_token is not None
    
    def get_token(self) -> Optional[str]:
        """Get the current access token"""
        return self.access_token
    
    def get_current_user(self) -> Optional[str]:
        """Get the current user"""
        return self.current_user