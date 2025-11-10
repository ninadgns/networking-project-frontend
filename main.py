"""
PyQt5 File Transfer Client - Main Application with all tabs
"""

import sys
import os
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QVBoxLayout, QWidget, QMessageBox, QFileDialog
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtCore import QTimer, pyqtSignal

from client.file_server_client import FileServerClient
from auth.auth_service import AuthService
from threads.file_transfer_thread import FileTransferThread
from ui.styles import APP_STYLES
from ui.auth_tab import AuthTab
from ui.connection_tab import ConnectionTab
from ui.files_tab import FilesTab
from ui.logs_tab import LogsTab
from config import AppConfig 

class FileTransferApp(QMainWindow):
    """Main application window with all tabs"""
    
    def __init__(self):
        super().__init__()
        # Use centralized config
        self.client = FileServerClient()
        self.auth_service = AuthService()
        self.transfer_thread = None
        self.init_ui()
        self.connect_signals()
        
        # Check for saved session on startup
        QTimer.singleShot(500, self.check_saved_session)
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle(f"{AppConfig.APP_NAME} - Your Digital Locker")
        self.setGeometry(50, 50, AppConfig.DEFAULT_WINDOW_WIDTH, AppConfig.DEFAULT_WINDOW_HEIGHT)
        self.setStyleSheet(APP_STYLES)
        
        # Set application icon
        self.set_window_icon()
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # Create tabs
        self.auth_tab = AuthTab()
        self.connection_tab = ConnectionTab()
        self.files_tab = FilesTab()
        self.logs_tab = LogsTab()
        
        self.tabs.addTab(self.auth_tab, "Authentication")
        self.tabs.addTab(self.connection_tab, "Connection")
        self.tabs.addTab(self.files_tab, "Files")
        self.tabs.addTab(self.logs_tab, "Logs")
        
        # Initially disable connection and files tabs
        self.tabs.setTabEnabled(1, False)  # Connection
        self.tabs.setTabEnabled(2, False)  # Files
        
    def check_saved_session(self):
        """Check for saved session and auto-login if valid"""
        self.logs_tab.log_info("Checking for saved authentication session...")
        
        success, message = self.auth_service.load_saved_session()
        
        if success:
            self.logs_tab.log_info(f"Found valid saved session: {message}")
            # Update UI to reflect authenticated state
            self.auth_tab.update_auth_status(True, self.auth_service.get_current_user())
            self.connection_tab.set_token_display(self.auth_service.get_token())
            self.tabs.setTabEnabled(1, True)  # Enable connection tab
            
            # Auto-connect to socket server
            QTimer.singleShot(200, self.auto_connect_to_server)
        else:
            self.logs_tab.log_info(f"No valid saved session: {message}")
    
    def auto_connect_to_server(self):
        """Auto-connect to server with saved credentials"""
        self.logs_tab.log_info("Auto-connecting to socket server...")
        
        # Use default connection details from connection tab
        host, port = self.connection_tab.get_connection_details()
        self.client.host = host
        self.client.port = port
        
        if self.client.connect():
            success, message = self.client.authenticate(self.auth_service.get_token())
            
            if success:
                self.connection_tab.update_connection_status(True, "Connected & Authenticated")
                self.tabs.setTabEnabled(2, True)  # Enable files tab
                self.tabs.setCurrentIndex(2)  # Switch to files tab
                self.logs_tab.log_connection(host, port, True)
                self.logs_tab.log_info("Auto-connection successful - switched to Files tab")
                
                # Show welcome message
                QTimer.singleShot(1000, lambda: QMessageBox.information(
                    self, "Welcome Back!", 
                    f"Welcome back!\n\nAuto-logged in as: {self.auth_service.get_current_user()}\nConnected to server successfully."
                ))
            else:
                self.connection_tab.update_connection_status(False, "Authentication failed")
                self.logs_tab.log_error(f"Auto-connection authentication failed: {message}")
                # Stay on connection tab for manual retry
                self.tabs.setCurrentIndex(1)
                QMessageBox.warning(self, "Auto-Connection Failed", 
                                  f"Authentication with socket server failed:\n{message}\n\nPlease try connecting manually.")
        else:
            self.logs_tab.log_error("Auto-connection to socket server failed")
            # Stay on connection tab for manual retry
            self.tabs.setCurrentIndex(1)
            QMessageBox.warning(self, "Auto-Connection Failed", 
                              "Failed to connect to socket server.\n\nPlease check server status and try connecting manually.")
        
    def connect_signals(self):
        """Connect all signal handlers"""
        # Auth tab signals
        self.auth_tab.registration_requested.connect(self.handle_registration)
        self.auth_tab.login_requested.connect(self.handle_login)
        self.auth_tab.logout_requested.connect(self.handle_logout)
        self.auth_tab.api_host_changed.connect(self.handle_api_host_change)  # New signal
        
        # Connection tab signals
        self.connection_tab.connection_requested.connect(self.handle_connection_request)
        self.connection_tab.disconnection_requested.connect(self.handle_disconnection_request)
        
        # Files tab signals
        self.files_tab.upload_requested.connect(self.handle_file_upload)
        self.files_tab.download_requested.connect(self.handle_file_download)
        self.files_tab.refresh_requested.connect(self.handle_files_refresh)
        self.files_tab.delete_requested.connect(self.handle_file_delete)  # New signal
        
        # Logs tab signals
        self.logs_tab.export_logs_requested.connect(self.handle_export_logs)
    
    def handle_api_host_change(self, new_host: str):
        """Handle API host configuration change"""
        try:
            # Update the auth service with new API URL
            self.auth_service.api_base_url = AppConfig.get_api_url()
            
            # Log the change
            self.logs_tab.log_info(f"API host changed to: {new_host}")
            self.logs_tab.log_info(f"New API URL: {AppConfig.get_api_url()}")
            
            # If user was authenticated, they might need to re-authenticate
            if self.auth_service.is_authenticated():
                self.logs_tab.log_warning("API host changed. You may need to re-authenticate.")
                
        except Exception as e:
            self.logs_tab.log_error(f"Error updating API host: {str(e)}")
    
    def on_tab_changed(self, index):
        """Handle tab change - auto-refresh files list when files tab is activated"""
        # Check if we switched to files tab (index 2) and we're connected
        if index == 2:  # Files tab index
            if (self.client.socket and self.client.authenticated and 
                self.auth_service.is_authenticated()):
                # Always refresh files when tab is activated, regardless of loading state
                self.logs_tab.log_info("Auto-refreshing files list on tab activation")
                self.handle_files_refresh()

    def handle_registration(self, username: str, email: str, password: str, confirm_password: str):
        """Handle user registration with loading animation"""
        # Validation
        if not username or not email or not password:
            self.auth_tab.set_registration_loading(False)
            self.logs_tab.log_warning("Registration validation failed: Empty fields")
            QMessageBox.warning(self, "Registration", "Please fill in all fields")
            return
            
        if password != confirm_password:
            self.auth_tab.set_registration_loading(False)
            self.logs_tab.log_warning("Registration validation failed: Password mismatch")
            QMessageBox.warning(self, "Registration", "Passwords do not match")
            return
            
        if len(password) < 6:
            self.auth_tab.set_registration_loading(False)
            self.logs_tab.log_warning("Registration validation failed: Password too short")
            QMessageBox.warning(self, "Registration", "Password must be at least 6 characters")
            return
        
        self.logs_tab.log_info(f"Attempting registration for user: {username} ({email})")
        
        # Use QTimer to simulate async operation and show loading
        QTimer.singleShot(100, lambda: self._perform_registration(username, email, password))
    
    def _perform_registration(self, username: str, email: str, password: str):
        """Perform the actual registration"""
        success, message = self.auth_service.register(username, email, password)
        
        # Stop loading animation
        self.auth_tab.set_registration_loading(False)
        
        # Log the result
        self.logs_tab.log_registration(username, email, success)
        
        if success:
            QMessageBox.information(self, "Registration Successful", 
                                  f"Account created successfully!\n\nUsername: {username}\nEmail: {email}")
            self.auth_tab.clear_registration_fields()
            self.auth_tab.set_login_email(email)
            
        else:
            QMessageBox.critical(self, "Registration Failed", message)
    
    def handle_login(self, email: str, password: str):
        """Handle user login with loading animation"""
        if not email or not password:
            self.auth_tab.set_login_loading(False)
            self.logs_tab.log_warning("Login validation failed: Empty fields")
            QMessageBox.warning(self, "Login", "Please enter email and password")
            return
        
        self.logs_tab.log_info(f"Attempting login for user: {email}")
        
        # Use QTimer to simulate async operation and show loading
        QTimer.singleShot(100, lambda: self._perform_login(email, password))
    
    def _perform_login(self, email: str, password: str):
        """Perform the actual login"""
        success, message = self.auth_service.login(email, password)
        
        # Stop loading animation
        self.auth_tab.set_login_loading(False)
        
        # Log the result
        self.logs_tab.log_auth_attempt(email, success)
        
        if success:
            self.auth_tab.update_auth_status(True, email)
            self.connection_tab.set_token_display(self.auth_service.get_token())
            self.tabs.setTabEnabled(1, True)
            self.tabs.setCurrentIndex(1)
            QMessageBox.information(self, "Login Successful", f"Welcome back!\n\nLogged in as: {email}")
        else:
            self.auth_tab.handle_auth_error()
            QMessageBox.critical(self, "Login Failed", message)
    
    def handle_logout(self):
        """Handle user logout"""
        user_email = self.auth_service.get_current_user()
        self.logs_tab.log_info(f"User logged out: {user_email}")
        
        self.auth_service.logout()
        self.auth_tab.update_auth_status(False)
        self.connection_tab.clear_token_display()
        self.tabs.setTabEnabled(1, False)
        self.tabs.setTabEnabled(2, False)
        
        if self.client.socket:
            self.client.disconnect()
            self.connection_tab.update_connection_status(False)
        
        self.tabs.setCurrentIndex(0)
        QMessageBox.information(self, "Logout", "You have been logged out successfully")
    
    def handle_connection_request(self, host: str, port: int):
        """Handle connection request from connection tab"""
        if not self.auth_service.is_authenticated():
            self.connection_tab.set_connecting_state(False)
            self.logs_tab.log_warning("Connection attempt without authentication")
            QMessageBox.warning(self, "Connection", "Please login first to get authentication token")
            return
        
        self.client.host = host
        self.client.port = port
        
        self.logs_tab.log_info(f"Attempting connection to {host}:{port}")
        
        if self.client.connect():
            success, message = self.client.authenticate(self.auth_service.get_token())
            
            if success:
                self.connection_tab.update_connection_status(True, "Connected & Authenticated")
                self.tabs.setTabEnabled(2, True)  # Enable files tab
                self.tabs.setCurrentIndex(2)  # Switch to files tab
                self.logs_tab.log_connection(host, port, True)
                QMessageBox.information(self, "Success", "Connected and authenticated successfully")
            else:
                self.client.disconnect()
                self.connection_tab.update_connection_status(False, "Authentication failed")
                self.logs_tab.log_error(f"Socket authentication failed: {message}")
                QMessageBox.critical(self, "Authentication Error", 
                                   f"Socket server authentication failed:\n{message}")
        else:
            self.connection_tab.update_connection_status(False, "Connection failed")
            self.logs_tab.log_connection(host, port, False)
            QMessageBox.critical(self, "Connection Error", "Failed to connect to socket server")

    def handle_disconnection_request(self):
        """Handle disconnection request from connection tab"""
        self.logs_tab.log_info("Disconnecting from server")
        self.client.disconnect()
        self.connection_tab.update_connection_status(False, "Disconnected")
        self.tabs.setTabEnabled(2, False)  # Disable files tab
        self.tabs.setCurrentIndex(1)  # Stay on connection tab
        QMessageBox.information(self, "Disconnected", "Disconnected from server successfully")
    
    def handle_file_upload(self, file_path: str):
        """Handle file upload"""
        if not self.client.socket or not self.client.authenticated:
            self.files_tab.set_upload_loading(False)
            self.logs_tab.log_error("Upload attempt without connection")
            QMessageBox.warning(self, "Upload Error", "Please connect to server first")
            return
        
        filename = os.path.basename(file_path)
        self.logs_tab.log_info(f"Starting upload: {filename}")
        
        # Create transfer thread
        self.transfer_thread = FileTransferThread(self.client, 'upload', file_path=file_path)
        self.transfer_thread.progress_updated.connect(self.files_tab.update_transfer_progress)
        self.transfer_thread.transfer_completed.connect(self.on_transfer_completed)
        self.transfer_thread.start()
    
    def handle_file_download(self, filename: str, save_path: str):
        """Handle file download"""
        if not self.client.socket or not self.client.authenticated:
            self.files_tab.set_download_loading(False)
            self.logs_tab.log_error("Download attempt without connection")
            QMessageBox.warning(self, "Download Error", "Please connect to server first")
            return
        
        self.logs_tab.log_info(f"Starting download: {filename}")
        
        # Create transfer thread
        self.transfer_thread = FileTransferThread(self.client, 'download', 
                                                filename=filename, save_path=save_path)
        self.transfer_thread.progress_updated.connect(self.files_tab.update_transfer_progress)
        self.transfer_thread.transfer_completed.connect(self.on_transfer_completed)
        self.transfer_thread.start()
    
    def handle_files_refresh(self):
        """Handle files list refresh"""
        if not self.client.socket or not self.client.authenticated:
            self.files_tab.set_refresh_loading(False)
            self.logs_tab.log_error("Files refresh attempt without connection")
            QMessageBox.warning(self, "Refresh Error", "Please connect to server first")
            return
        
        self.logs_tab.log_info("Refreshing files list")
        
        success, files, message = self.client.list_files()
        if success:
            self.files_tab.update_files_list(files)
            self.logs_tab.log_info(f"Files list refreshed: {len(files)} files found")
        else:
            self.files_tab.set_refresh_loading(False)
            self.logs_tab.log_error(f"Files refresh failed: {message}")
            QMessageBox.critical(self, "Refresh Error", f"Failed to refresh files list:\n{message}")
    
    def handle_file_delete(self, filename: str):
        """Handle file deletion"""
        if not self.client.socket or not self.client.authenticated:
            self.files_tab.set_delete_loading(False)
            self.logs_tab.log_error("Delete attempt without connection")
            QMessageBox.warning(self, "Delete Error", "Please connect to server first")
            return
        
        self.logs_tab.log_info(f"Starting deletion: {filename}")
        
        # Perform deletion immediately (no threading needed for simple operations)
        QTimer.singleShot(100, lambda: self._perform_file_delete(filename))
    
    def _perform_file_delete(self, filename: str):
        """Perform the actual file deletion"""
        success, message = self.client.delete_file(filename)
        
        if success:
            self.files_tab.handle_delete_success(message)
            self.logs_tab.log_file_operation("delete", filename, True, message)
        else:
            self.files_tab.handle_delete_error(message)
            self.logs_tab.log_file_operation("delete", filename, False, message)
    
    def on_transfer_completed(self, success: bool, message: str):
        """Handle transfer completion"""
        if success:
            self.files_tab.handle_transfer_success(message)
            if "upload" in message.lower():
                self.logs_tab.log_file_operation("upload", "file", True, message)
            else:
                self.logs_tab.log_file_operation("download", "file", True, message)
        else:
            self.files_tab.handle_transfer_error(message)
            operation = "upload" if "upload" in message.lower() else "download"
            self.logs_tab.log_file_operation(operation, "file", False, message)
    
    def handle_export_logs(self):
        """Handle logs export"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Logs",
            f"file_transfer_logs_{QTimer().remainingTime()}.txt",
            "Text Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.logs_tab.get_logs_text())
                self.logs_tab.log_info(f"Logs exported to: {file_path}")
                QMessageBox.information(self, "Export Successful", f"Logs exported to:\n{file_path}")
            except Exception as e:
                self.logs_tab.log_error(f"Failed to export logs: {str(e)}")
                QMessageBox.critical(self, "Export Error", f"Failed to export logs:\n{str(e)}")
    
    def closeEvent(self, event):
        """Handle application close"""
        self.logs_tab.log_info("Application closing")
        if self.client.socket:
            self.client.disconnect()
        event.accept()

    def set_window_icon(self):
        """Set the window icon"""
        # Try to load icon from different possible locations
        icon_paths = [
            "assets/icons/app_icon.png",
            "assets/app_icon.png", 
            "icons/app_icon.png",
            "app_icon.png",
            "assets/icons/locker.png",
            "assets/locker.png"
        ]
        
        icon_set = False
        for icon_path in icon_paths:
            if os.path.exists(icon_path):
                try:
                    icon = QIcon(icon_path)
                    if not icon.isNull():
                        self.setWindowIcon(icon)
                        icon_set = True
                        print(f"Icon loaded from: {icon_path}")
                        break
                except Exception as e:
                    print(f"Failed to load icon from {icon_path}: {e}")
        
        if not icon_set:
            # Create a simple text-based icon as fallback
            self.create_fallback_icon()
    
    def create_fallback_icon(self):
        """Create a simple fallback icon using text"""
        from PyQt5.QtGui import QPixmap, QPainter, QFont
        from PyQt5.QtCore import Qt
        
        # Create a 32x32 pixmap
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        
        # Paint a simple "S" for app_icon
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw background circle
        painter.setBrush(Qt.blue)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(2, 2, 28, 28)
        
        # Draw "S" text
        painter.setPen(Qt.white)
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "S")
        
        painter.end()
        
        # Set the icon
        icon = QIcon(pixmap)
        self.setWindowIcon(icon)
        print("Using fallback text icon")

def main():
    """Main function"""
    app = QApplication(sys.argv)
    app.setApplicationName(AppConfig.APP_NAME)
    app.setApplicationVersion(AppConfig.APP_VERSION)
    
    # Set application icon for taskbar
    if os.path.exists("assets/icons/app_icon.png"):
        app.setWindowIcon(QIcon("assets/icons/app_icon.png"))
    
    window = FileTransferApp()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()