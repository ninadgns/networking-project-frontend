"""
Authentication service for handling user registration and login
"""

import requests
from typing import Tuple, Optional

class AuthService:
    """Service for handling authentication with the FastAPI server"""
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        self.access_token: Optional[str] = None
        self.current_user: Optional[str] = None
    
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
    
    def is_authenticated(self) -> bool:
        """Check if user is authenticated"""
        return self.access_token is not None
    
    def get_token(self) -> Optional[str]:
        """Get the current access token"""
        return self.access_token
    
    def get_current_user(self) -> Optional[str]:
        """Get the current user"""
        return self.current_user