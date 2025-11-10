"""
Centralized configuration settings for the SecureFile application
"""

import os

class AppConfig:
    """Centralized application configuration"""
    
    # API Server Configuration
    API_HOST = os.getenv('API_HOST', '10.30.209.167')
    API_PORT = os.getenv('API_PORT', '8000')
    API_BASE_URL = f"http://{API_HOST}:{API_PORT}"
    
    # Socket Server Configuration  
    SOCKET_HOST = os.getenv('SOCKET_HOST', '10.30.209.167')
    SOCKET_PORT = os.getenv('SOCKET_PORT', '8889')
    
    # Application Configuration
    APP_NAME = "SecureFile"
    APP_VERSION = "1.0"
    
    # File Transfer Configuration
    CHUNK_SIZE = 8192
    WINDOW_SIZE = 8
    TIMEOUT = 5.0
    MAX_RETRIES = 3
    
    # UI Configuration
    DEFAULT_WINDOW_WIDTH = 1000
    DEFAULT_WINDOW_HEIGHT = 750
    
    @classmethod
    def get_api_url(cls) -> str:
        """Get the full API base URL"""
        return cls.API_BASE_URL
    
    @classmethod
    def get_socket_config(cls) -> tuple[str, int]:
        """Get socket server configuration"""
        return cls.SOCKET_HOST, int(cls.SOCKET_PORT)