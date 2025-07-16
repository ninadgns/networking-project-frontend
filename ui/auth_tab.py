"""
Authentication tab UI components with loading animations
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, QGroupBox, 
                           QLineEdit, QPushButton, QLabel, QHBoxLayout, QProgressBar)
from PyQt5.QtCore import pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QMovie, QPixmap
from .loading_spinner import LoadingSpinner

class AuthTab(QWidget):
    """Authentication tab widget with loading animations"""
    
    registration_requested = pyqtSignal(str, str, str, str)
    login_requested = pyqtSignal(str, str)
    logout_requested = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_animations()
    
    def setup_ui(self):
        """Setup the authentication UI"""
        layout = QVBoxLayout(self)
        
        # Registration group
        self.create_registration_group(layout)
        
        # Login group
        self.create_login_group(layout)
        
        # Status group
        self.create_status_group(layout)
        
        layout.addStretch()
    
    def setup_animations(self):
        """Setup loading animations"""
        # Progress bar animation timer
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_value = 0
    
    def create_registration_group(self, parent_layout):
        """Create registration form with loading states"""
        register_group = QGroupBox("Register New Account")
        register_layout = QFormLayout(register_group)
        
        self.reg_username_input = QLineEdit()
        self.reg_username_input.setPlaceholderText("Enter username")
        register_layout.addRow("Username:", self.reg_username_input)
        
        self.reg_email_input = QLineEdit()
        self.reg_email_input.setPlaceholderText("Enter email address")
        register_layout.addRow("Email:", self.reg_email_input)
        
        self.reg_password_input = QLineEdit()
        self.reg_password_input.setEchoMode(QLineEdit.Password)
        self.reg_password_input.setPlaceholderText("Enter password")
        register_layout.addRow("Password:", self.reg_password_input)
        
        self.reg_confirm_password_input = QLineEdit()
        self.reg_confirm_password_input.setEchoMode(QLineEdit.Password)
        self.reg_confirm_password_input.setPlaceholderText("Confirm password")
        register_layout.addRow("Confirm Password:", self.reg_confirm_password_input)
        
        # Registration button with loading state
        reg_button_layout = QHBoxLayout()
        self.register_btn = QPushButton("Register")
        self.register_btn.setProperty("class", "register-btn")
        self.register_btn.clicked.connect(self.on_register_clicked)
        
        self.reg_spinner = LoadingSpinner()
        self.reg_spinner.hide()
        
        reg_button_layout.addWidget(self.register_btn)
        reg_button_layout.addWidget(self.reg_spinner)
        reg_button_layout.addStretch()
        
        register_layout.addRow(reg_button_layout)
        
        # # Registration progress bar
        # self.reg_progress = QProgressBar()
        # self.reg_progress.setRange(0, 100)
        # self.reg_progress.hide()
        # register_layout.addRow("Progress:", self.reg_progress)
        
        parent_layout.addWidget(register_group)
    
    def create_login_group(self, parent_layout):
        """Create login form with loading states"""
        login_group = QGroupBox("Login to Existing Account")
        login_layout = QFormLayout(login_group)
        
        self.login_email_input = QLineEdit()
        self.login_email_input.setPlaceholderText("Enter email address")
        login_layout.addRow("Email:", self.login_email_input)
        
        self.login_password_input = QLineEdit()
        self.login_password_input.setEchoMode(QLineEdit.Password)
        self.login_password_input.setPlaceholderText("Enter password")
        self.login_password_input.returnPressed.connect(self.on_login_clicked)  # Enter key support
        login_layout.addRow("Password:", self.login_password_input)
        
        # Login button with loading state
        login_button_layout = QHBoxLayout()
        self.login_btn = QPushButton("Login")
        self.login_btn.clicked.connect(self.on_login_clicked)
        
        self.login_spinner = LoadingSpinner()
        self.login_spinner.hide()
        
        login_button_layout.addWidget(self.login_btn)
        login_button_layout.addWidget(self.login_spinner)
        login_button_layout.addStretch()
        
        login_layout.addRow(login_button_layout)
        
        # # Login progress bar
        # self.login_progress = QProgressBar()
        # self.login_progress.setRange(0, 100)
        # self.login_progress.hide()
        # self.login_progress.setStyleSheet("""
        #     QProgressBar {
        #         border: 2px solid grey;
        #         border-radius: 5px;
        #         text-align: center;
        #     }
        #     QProgressBar::chunk {
        #         background-color: #4CAF50;
        #         width: 20px;
        #     }
        # """)
        # login_layout.addRow("Authenticating:", self.login_progress)
        
        parent_layout.addWidget(login_group)
    
    def create_status_group(self, parent_layout):
        """Create status display"""
        status_group = QGroupBox("Authentication Status")
        status_layout = QFormLayout(status_group)
        
        self.auth_status_label = QLabel("Not authenticated")
        self.auth_status_label.setStyleSheet("color: red; font-weight: bold;")
        status_layout.addRow("Status:", self.auth_status_label)
        
        self.current_user_label = QLabel("No user")
        status_layout.addRow("Current User:", self.current_user_label)
        
        self.logout_btn = QPushButton("Logout")
        self.logout_btn.clicked.connect(self.logout_requested.emit)
        self.logout_btn.setEnabled(False)
        status_layout.addRow(self.logout_btn)
        
        parent_layout.addWidget(status_group)
    
    def on_register_clicked(self):
        """Handle register button click with loading state"""
        self.set_registration_loading(True)
        
        username = self.reg_username_input.text().strip()
        email = self.reg_email_input.text().strip()
        password = self.reg_password_input.text()
        confirm_password = self.reg_confirm_password_input.text()
        
        self.registration_requested.emit(username, email, password, confirm_password)
    
    def on_login_clicked(self):
        """Handle login button click with loading state"""
        self.set_login_loading(True)
        
        email = self.login_email_input.text().strip()
        password = self.login_password_input.text()
        
        self.login_requested.emit(email, password)
    
    def set_registration_loading(self, loading=True):
        """Set registration loading state"""
        if loading:
            self.register_btn.setText("Registering...")
            self.register_btn.setEnabled(False)
            self.reg_spinner.start()
            self.reg_progress.show()
            self.start_progress_animation(self.reg_progress)
        else:
            self.register_btn.setText("Register")
            self.register_btn.setEnabled(True)
            self.reg_spinner.stop()
            self.reg_progress.hide()
            self.stop_progress_animation()
    
    def set_login_loading(self, loading=True):
        """Set login loading state"""
        if loading:
            self.login_btn.setText("Logging in...")
            self.login_btn.setEnabled(False)
            self.login_spinner.start()
            self.login_progress.show()
            self.start_progress_animation(self.login_progress)
            
            # Disable input fields during login
            self.login_email_input.setEnabled(False)
            self.login_password_input.setEnabled(False)
        else:
            self.login_btn.setText("Login")
            self.login_btn.setEnabled(True)
            self.login_spinner.stop()
            self.login_progress.hide()
            self.stop_progress_animation()
            
            # Re-enable input fields
            self.login_email_input.setEnabled(True)
            self.login_password_input.setEnabled(True)
    
    def start_progress_animation(self, progress_bar):
        """Start progress bar animation"""
        self.current_progress_bar = progress_bar
        self.progress_value = 0
        self.progress_timer.start(50)  # Update every 50ms
    
    def stop_progress_animation(self):
        """Stop progress bar animation"""
        self.progress_timer.stop()
        if hasattr(self, 'current_progress_bar'):
            self.current_progress_bar.setValue(0)
    
    def update_progress(self):
        """Update progress bar animation"""
        if hasattr(self, 'current_progress_bar'):
            self.progress_value = (self.progress_value + 2) % 100
            self.current_progress_bar.setValue(self.progress_value)
    
    def clear_registration_fields(self):
        """Clear registration input fields and reset loading state"""
        self.reg_username_input.clear()
        self.reg_email_input.clear()
        self.reg_password_input.clear()
        self.reg_confirm_password_input.clear()
        self.set_registration_loading(False)
    
    def set_login_email(self, email: str):
        """Pre-fill login email"""
        self.login_email_input.setText(email)
    
    def update_auth_status(self, authenticated: bool, username: str = ""):
        """Update authentication status display and reset loading states"""
        # Reset loading states
        self.set_login_loading(False)
        self.set_registration_loading(False)
        
        if authenticated:
            self.auth_status_label.setText("Authenticated")
            self.auth_status_label.setStyleSheet("color: green; font-weight: bold;")
            self.current_user_label.setText(username)
            self.logout_btn.setEnabled(True)
        else:
            self.auth_status_label.setText("Not authenticated")
            self.auth_status_label.setStyleSheet("color: red; font-weight: bold;")
            self.current_user_label.setText("No user")
            self.logout_btn.setEnabled(False)
    
    def handle_auth_error(self):
        """Handle authentication error and reset loading states"""
        self.set_login_loading(False)
        self.set_registration_loading(False)