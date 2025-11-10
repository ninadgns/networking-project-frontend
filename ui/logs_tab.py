"""
Logs tab UI components for application logging
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, 
                           QPushButton, QGroupBox, QCheckBox, QComboBox, QLabel)
from PyQt5.QtCore import QDateTime, pyqtSignal
from PyQt5.QtGui import QFont, QTextCursor

class LogsTab(QWidget):
    """Logs tab widget for application logging"""
    
    clear_logs_requested = pyqtSignal()
    export_logs_requested = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        # Initialize log_levels BEFORE calling setup_ui
        self.log_levels = {
            'INFO': '#2196F3',    # Blue
            'SUCCESS': '#4CAF50', # Green
            'WARNING': '#FF9800', # Orange
            'ERROR': '#F44336',   # Red
            'DEBUG': '#9E9E9E'    # Gray
        }
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the logs UI"""
        layout = QVBoxLayout(self)
        
        # Log controls
        self.create_log_controls(layout)
        
        # Log display
        self.create_log_display(layout)
    
    def create_log_controls(self, parent_layout):
        """Create log control section"""
        controls_group = QGroupBox("Log Controls")
        controls_layout = QHBoxLayout(controls_group)
        
        # Auto-scroll checkbox
        self.auto_scroll_cb = QCheckBox("Auto-scroll")
        self.auto_scroll_cb.setChecked(True)
        controls_layout.addWidget(self.auto_scroll_cb)
        
        # Log level filter
        controls_layout.addWidget(QLabel("Filter Level:"))
        self.level_filter = QComboBox()
        self.level_filter.addItems(['ALL', 'INFO', 'SUCCESS', 'WARNING', 'ERROR', 'DEBUG'])
        self.level_filter.currentTextChanged.connect(self.filter_logs)
        controls_layout.addWidget(self.level_filter)
        
        controls_layout.addStretch()
        
        # Clear logs button
        self.clear_btn = QPushButton("Clear Logs")
        self.clear_btn.clicked.connect(self.clear_logs)
        controls_layout.addWidget(self.clear_btn)
        
        # Export logs button
        self.export_btn = QPushButton("Export Logs")
        self.export_btn.clicked.connect(self.export_logs_requested.emit)
        controls_layout.addWidget(self.export_btn)
        
        parent_layout.addWidget(controls_group)
    
    def create_log_display(self, parent_layout):
        """Create log display section"""
        log_group = QGroupBox("Application Logs")
        log_layout = QVBoxLayout(log_group)
        
        # Log text area
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setFont(QFont("Consolas", 9))
        self.log_display.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #444;
                selection-background-color: #404040;
            }
        """)
        log_layout.addWidget(self.log_display)
        
        parent_layout.addWidget(log_group)
        
        # Add initial log entry
        self.add_log("INFO", "Application started")
    
    def add_log(self, level, message, details=None):
        """Add a log entry"""
        timestamp = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm:ss")
        
        # Format the log entry
        if details:
            log_entry = f"[{timestamp}] [{level}] {message}\n    Details: {details}"
        else:
            log_entry = f"[{timestamp}] [{level}] {message}"
        
        # Get color for the log level
        color = self.log_levels.get(level, '#ffffff')
        
        # Add to display with color
        cursor = self.log_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        # Insert colored text
        format_text = f'<span style="color: {color};">{log_entry}</span><br>'
        cursor.insertHtml(format_text)
        
        # Auto-scroll if enabled
        if self.auto_scroll_cb.isChecked():
            self.log_display.moveCursor(QTextCursor.End)
        
        # Apply filter if needed
        self.filter_logs()
    
    def filter_logs(self):
        """Filter logs by level"""
        filter_level = self.level_filter.currentText()
        if filter_level == 'ALL':
            return  # Show all logs
        
        # This is a simple implementation - in a real app you'd want to store
        # logs separately and filter them properly
        # For now, we'll just add a note about the filter
        pass
    
    def clear_logs(self):
        """Clear all logs"""
        self.log_display.clear()
        self.add_log("INFO", "Logs cleared")
        self.clear_logs_requested.emit()
    
    def get_logs_text(self):
        """Get all logs as plain text"""
        return self.log_display.toPlainText()
    
    def log_auth_attempt(self, email, success):
        """Log authentication attempt"""
        if success:
            self.add_log("SUCCESS", f"User logged in successfully: {email}")
        else:
            self.add_log("ERROR", f"Login failed for user: {email}")
    
    def log_registration(self, username, email, success):
        """Log registration attempt"""
        if success:
            self.add_log("SUCCESS", f"User registered successfully: {username} ({email})")
        else:
            self.add_log("ERROR", f"Registration failed for user: {username} ({email})")
    
    def log_connection(self, host, port, success):
        """Log connection attempt"""
        if success:
            self.add_log("SUCCESS", f"Connected to server: {host}:{port}")
        else:
            self.add_log("ERROR", f"Failed to connect to server: {host}:{port}")
    
    def log_file_operation(self, operation, filename, success, details=None):
        """Log file operation"""
        if success:
            self.add_log("SUCCESS", f"File {operation} successful: {filename}", details)
        else:
            self.add_log("ERROR", f"File {operation} failed: {filename}", details)
    
    def log_info(self, message, details=None):
        """Log info message"""
        self.add_log("INFO", message, details)
    
    def log_warning(self, message, details=None):
        """Log warning message"""
        self.add_log("WARNING", message, details)
    
    def log_error(self, message, details=None):
        """Log error message"""
        self.add_log("ERROR", message, details)
    
    def log_debug(self, message, details=None):
        """Log debug message"""
        self.add_log("DEBUG", message, details)