"""
Connection tab UI components
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QGroupBox, QLineEdit, QPushButton, QLabel

class ConnectionTab(QWidget):
    """Connection tab widget"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the connection UI"""
        layout = QVBoxLayout(self)
        
        # Connection group
        conn_group = QGroupBox("Socket Server Connection")
        conn_layout = QFormLayout(conn_group)
        
        self.host_input = QLineEdit("localhost")
        self.port_input = QLineEdit("8889")
        conn_layout.addRow("Host:", self.host_input)
        conn_layout.addRow("Port:", self.port_input)
        
        self.connect_btn = QPushButton("Connect to Socket Server")
        conn_layout.addRow(self.connect_btn)
        
        self.connection_status = QLabel("Not connected")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
        conn_layout.addRow("Status:", self.connection_status)
        
        layout.addWidget(conn_group)
        
        # Token info group
        token_group = QGroupBox("Authentication Token")
        token_layout = QFormLayout(token_group)
        
        self.token_display = QLineEdit()
        self.token_display.setReadOnly(True)
        self.token_display.setPlaceholderText("Login first to get authentication token")
        token_layout.addRow("Token:", self.token_display)
        
        layout.addWidget(token_group)
        layout.addStretch()
    
    def get_connection_details(self) -> tuple[str, int]:
        """Get host and port from inputs"""
        return self.host_input.text(), int(self.port_input.text())
    
    def set_token_display(self, token: str):
        """Set the token display"""
        display_token = token[:50] + "..." if len(token) > 50 else token
        self.token_display.setText(display_token)
    
    def clear_token_display(self):
        """Clear the token display"""
        self.token_display.clear()
    
    def update_connection_status(self, connected: bool, message: str = ""):
        """Update connection status"""
        if connected:
            self.connection_status.setText(message or "Connected")
            self.connection_status.setStyleSheet("color: green; font-weight: bold;")
            self.connect_btn.setText("Disconnect")
        else:
            self.connection_status.setText(message or "Not connected")
            self.connection_status.setStyleSheet("color: red; font-weight: bold;")
            self.connect_btn.setText("Connect to Socket Server")