"""
PyQt5 File Transfer Client
GUI application for interacting with the socket-based file server
"""

import sys
import os
import socket
import struct
import json
import hashlib
import threading
import time
from typing import Optional, List, Dict
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QFileDialog, QListWidget,
    QProgressBar, QTabWidget, QMessageBox, QGroupBox, QFormLayout,
    QListWidgetItem, QSplitter, QFrame
)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QFont, QPalette, QColor

class FileServerClient:
    """Client for communicating with the file server"""
    
    def __init__(self, host='localhost', port=8889):
        self.host = host
        self.port = port
        self.socket = None
        self.authenticated = False
        self.username = None
    
    def connect(self) -> bool:
        """Connect to the server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def authenticate(self, token: str) -> tuple[bool, str]:
        """Authenticate with the server"""
        try:
            # Send authentication token
            auth_data = {"token": token}
            self.send_message(auth_data)
            
            # Receive response
            response = self.receive_message()
            if response and response.get('status') == 'authenticated':
                self.authenticated = True
                self.username = response.get('username')
                return True, f"Authenticated as {self.username}"
            else:
                error_msg = response.get('error', 'Authentication failed') if response else 'No response'
                return False, error_msg
        except Exception as e:
            return False, f"Authentication error: {str(e)}"
    
    def upload_file(self, file_path: str, progress_callback=None) -> tuple[bool, str]:
        """Upload a file to the server"""
        try:
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            # Send upload request
            request = {
                "operation": "upload",
                "filename": filename,
                "file_size": file_size
            }
            self.send_message(request)
            
            # Wait for ready signal
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_upload':
                return False, f"Server not ready: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            # Send file data
            with open(file_path, 'rb') as f:
                sent_size = 0
                chunk_size = 8192
                
                while sent_size < file_size:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    
                    self.socket.sendall(chunk)
                    sent_size += len(chunk)
                    
                    if progress_callback:
                        progress = int((sent_size / file_size) * 100)
                        progress_callback(progress)
            
            # Receive final response
            final_response = self.receive_message()
            if final_response and final_response.get('status') == 'success':
                return True, final_response.get('message', 'Upload successful')
            else:
                return False, final_response.get('error', 'Upload failed') if final_response else 'No response'
                
        except Exception as e:
            return False, f"Upload error: {str(e)}"
    
    def download_file(self, filename: str, save_path: str, progress_callback=None) -> tuple[bool, str]:
        """Download a file from the server"""
        try:
            # Send download request
            request = {
                "operation": "download",
                "filename": filename
            }
            self.send_message(request)
            
            # Receive file info
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_download':
                return False, f"Download failed: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            file_size = response.get('file_size')
            if not file_size:
                return False, "Invalid file size"
            
            # Send ready signal
            self.send_message({"status": "ready"})
            
            # Receive file data
            with open(save_path, 'wb') as f:
                received_size = 0
                chunk_size = 8192
                
                while received_size < file_size:
                    remaining = min(chunk_size, file_size - received_size)
                    data = self.socket.recv(remaining)
                    
                    if not data:
                        raise Exception("Connection lost during download")
                    
                    f.write(data)
                    received_size += len(data)
                    
                    if progress_callback:
                        progress = int((received_size / file_size) * 100)
                        progress_callback(progress)
            
            # Receive completion message
            completion = self.receive_message()
            if completion and completion.get('status') == 'download_complete':
                return True, f"Downloaded {filename} successfully"
            else:
                return False, "Download may be incomplete"
                
        except Exception as e:
            return False, f"Download error: {str(e)}"
    
    def list_files(self) -> tuple[bool, List[Dict], str]:
        """List files on the server"""
        try:
            request = {"operation": "list"}
            self.send_message(request)
            
            response = self.receive_message()
            if response and response.get('status') == 'success':
                return True, response.get('files', []), "Files listed successfully"
            else:
                return False, [], response.get('error', 'Failed to list files') if response else 'No response'
                
        except Exception as e:
            return False, [], f"List error: {str(e)}"
    
    def send_message(self, message: dict):
        """Send a JSON message with length prefix"""
        json_data = json.dumps(message).encode('utf-8')
        length = len(json_data)
        self.socket.sendall(struct.pack('!I', length))
        self.socket.sendall(json_data)
    
    def receive_message(self) -> Optional[dict]:
        """Receive a JSON message with length prefix"""
        try:
            # Receive length first (4 bytes)
            length_data = self.socket.recv(4)
            if len(length_data) != 4:
                return None
            
            length = struct.unpack('!I', length_data)[0]
            
            # Receive message data
            message_data = b''
            while len(message_data) < length:
                chunk = self.socket.recv(length - len(message_data))
                if not chunk:
                    return None
                message_data += chunk
            
            return json.loads(message_data.decode('utf-8'))
        except Exception as e:
            print(f"Failed to receive message: {e}")
            return None
    
    def disconnect(self):
        """Disconnect from the server"""
        if self.socket:
            try:
                self.send_message({"operation": "disconnect"})
            except:
                pass
            self.socket.close()
            self.socket = None
        self.authenticated = False
        self.username = None

class FileTransferThread(QThread):
    """Thread for handling file transfers"""
    progress_updated = pyqtSignal(int)
    transfer_completed = pyqtSignal(bool, str)
    
    def __init__(self, client, operation, **kwargs):
        super().__init__()
        self.client = client
        self.operation = operation
        self.kwargs = kwargs
    
    def run(self):
        try:
            if self.operation == 'upload':
                success, message = self.client.upload_file(
                    self.kwargs['file_path'],
                    progress_callback=self.progress_updated.emit
                )
            elif self.operation == 'download':
                success, message = self.client.download_file(
                    self.kwargs['filename'],
                    self.kwargs['save_path'],
                    progress_callback=self.progress_updated.emit
                )
            else:
                success, message = False, "Unknown operation"
            
            self.transfer_completed.emit(success, message)
        except Exception as e:
            self.transfer_completed.emit(False, f"Transfer error: {str(e)}")

class FileTransferApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.client = FileServerClient()
        self.transfer_thread = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("File Transfer Client")
        self.setGeometry(100, 100, 900, 700)
        
        # Set application style
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin: 5px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
        """)
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_connection_tab()
        self.create_file_operations_tab()
        self.create_log_tab()
        
        # Initially disable file operations tab
        self.tabs.setTabEnabled(1, False)
        
    def create_connection_tab(self):
        """Create the connection and authentication tab"""
        connection_widget = QWidget()
        layout = QVBoxLayout(connection_widget)
        
        # Connection group
        conn_group = QGroupBox("Server Connection")
        conn_layout = QFormLayout(conn_group)
        
        self.host_input = QLineEdit("localhost")
        self.port_input = QLineEdit("8889")
        conn_layout.addRow("Host:", self.host_input)
        conn_layout.addRow("Port:", self.port_input)
        
        self.connect_btn = QPushButton("Connect to Server")
        self.connect_btn.clicked.connect(self.connect_to_server)
        conn_layout.addRow(self.connect_btn)
        
        self.connection_status = QLabel("Not connected")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
        conn_layout.addRow("Status:", self.connection_status)
        
        layout.addWidget(conn_group)
        
        # Authentication group
        auth_group = QGroupBox("Authentication")
        auth_layout = QFormLayout(auth_group)
        
        self.token_input = QLineEdit()
        self.token_input.setEchoMode(QLineEdit.Password)
        self.token_input.setPlaceholderText("Enter your authentication token")
        auth_layout.addRow("Token:", self.token_input)
        
        self.auth_btn = QPushButton("Authenticate")
        self.auth_btn.clicked.connect(self.authenticate)
        self.auth_btn.setEnabled(False)
        auth_layout.addRow(self.auth_btn)
        
        self.auth_status = QLabel("Not authenticated")
        self.auth_status.setStyleSheet("color: red; font-weight: bold;")
        auth_layout.addRow("Status:", self.auth_status)
        
        layout.addWidget(auth_group)
        
        # Add stretch to push everything to top
        layout.addStretch()
        
        self.tabs.addTab(connection_widget, "Connection")
        
    def create_file_operations_tab(self):
        """Create the file operations tab"""
        file_widget = QWidget()
        layout = QVBoxLayout(file_widget)
        
        # Create splitter for left and right panels
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # Left panel - File operations
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Upload group
        upload_group = QGroupBox("Upload File")
        upload_layout = QVBoxLayout(upload_group)
        
        self.selected_file_label = QLabel("No file selected")
        upload_layout.addWidget(self.selected_file_label)
        
        select_file_btn = QPushButton("Select File")
        select_file_btn.clicked.connect(self.select_file)
        upload_layout.addWidget(select_file_btn)
        
        self.upload_btn = QPushButton("Upload File")
        self.upload_btn.clicked.connect(self.upload_file)
        self.upload_btn.setEnabled(False)
        upload_layout.addWidget(self.upload_btn)
        
        left_layout.addWidget(upload_group)
        
        # Download group
        download_group = QGroupBox("Download File")
        download_layout = QVBoxLayout(download_group)
        
        self.download_filename = QLineEdit()
        self.download_filename.setPlaceholderText("Enter filename to download")
        download_layout.addWidget(self.download_filename)
        
        self.download_btn = QPushButton("Download File")
        self.download_btn.clicked.connect(self.download_file)
        download_layout.addWidget(self.download_btn)
        
        left_layout.addWidget(download_group)
        
        # Progress group
        progress_group = QGroupBox("Transfer Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Ready")
        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress_bar)
        
        left_layout.addWidget(progress_group)
        
        splitter.addWidget(left_panel)
        
        # Right panel - File list
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # File list group
        files_group = QGroupBox("Server Files")
        files_layout = QVBoxLayout(files_group)
        
        refresh_btn = QPushButton("Refresh File List")
        refresh_btn.clicked.connect(self.refresh_file_list)
        files_layout.addWidget(refresh_btn)
        
        self.file_list = QListWidget()
        self.file_list.itemDoubleClicked.connect(self.on_file_double_click)
        files_layout.addWidget(self.file_list)
        
        right_layout.addWidget(files_group)
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([400, 500])
        
        self.tabs.addTab(file_widget, "File Operations")
        
    def create_log_tab(self):
        """Create the log tab"""
        log_widget = QWidget()
        layout = QVBoxLayout(log_widget)
        
        log_group = QGroupBox("Activity Log")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_text)
        
        clear_log_btn = QPushButton("Clear Log")
        clear_log_btn.clicked.connect(self.clear_log)
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        self.tabs.addTab(log_widget, "Log")
        
    def log_message(self, message: str):
        """Add a message to the log"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        
    def connect_to_server(self):
        """Connect to the file server"""
        host = self.host_input.text()
        port = int(self.port_input.text())
        
        self.client.host = host
        self.client.port = port
        
        self.log_message(f"Connecting to {host}:{port}...")
        
        if self.client.connect():
            self.connection_status.setText("Connected")
            self.connection_status.setStyleSheet("color: green; font-weight: bold;")
            self.connect_btn.setText("Disconnect")
            self.connect_btn.clicked.disconnect()
            self.connect_btn.clicked.connect(self.disconnect_from_server)
            self.auth_btn.setEnabled(True)
            self.log_message("Connected successfully")
        else:
            self.connection_status.setText("Connection failed")
            self.connection_status.setStyleSheet("color: red; font-weight: bold;")
            self.log_message("Connection failed")
            QMessageBox.critical(self, "Connection Error", "Failed to connect to server")
    
    def disconnect_from_server(self):
        """Disconnect from the server"""
        self.client.disconnect()
        self.connection_status.setText("Not connected")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
        self.auth_status.setText("Not authenticated")
        self.auth_status.setStyleSheet("color: red; font-weight: bold;")
        self.connect_btn.setText("Connect to Server")
        self.connect_btn.clicked.disconnect()
        self.connect_btn.clicked.connect(self.connect_to_server)
        self.auth_btn.setEnabled(False)
        self.tabs.setTabEnabled(1, False)
        self.log_message("Disconnected from server")
        
    def authenticate(self):
        """Authenticate with the server"""
        token = self.token_input.text()
        if not token:
            QMessageBox.warning(self, "Authentication", "Please enter your token")
            return
        
        self.log_message("Authenticating...")
        success, message = self.client.authenticate(token)
        
        if success:
            self.auth_status.setText(f"Authenticated as {self.client.username}")
            self.auth_status.setStyleSheet("color: green; font-weight: bold;")
            self.tabs.setTabEnabled(1, True)
            self.tabs.setCurrentIndex(1)
            self.log_message(f"Authentication successful: {message}")
            self.refresh_file_list()
        else:
            self.auth_status.setText("Authentication failed")
            self.auth_status.setStyleSheet("color: red; font-weight: bold;")
            self.log_message(f"Authentication failed: {message}")
            QMessageBox.critical(self, "Authentication Error", message)
    
    def select_file(self):
        """Select a file for upload"""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File to Upload")
        if file_path:
            self.selected_file_path = file_path
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            self.selected_file_label.setText(f"{filename} ({file_size:,} bytes)")
            self.upload_btn.setEnabled(True)
            self.log_message(f"Selected file: {filename}")
    
    def upload_file(self):
        """Upload the selected file"""
        if not hasattr(self, 'selected_file_path'):
            return
        
        filename = os.path.basename(self.selected_file_path)
        self.log_message(f"Starting upload: {filename}")
        self.progress_label.setText(f"Uploading {filename}...")
        self.progress_bar.setValue(0)
        self.upload_btn.setEnabled(False)
        
        # Start upload thread
        self.transfer_thread = FileTransferThread(
            self.client, 'upload', file_path=self.selected_file_path
        )
        self.transfer_thread.progress_updated.connect(self.update_progress)
        self.transfer_thread.transfer_completed.connect(self.upload_completed)
        self.transfer_thread.start()
    
    def upload_completed(self, success: bool, message: str):
        """Handle upload completion"""
        self.upload_btn.setEnabled(True)
        if success:
            self.progress_label.setText("Upload completed")
            self.progress_bar.setValue(100)
            self.log_message(f"Upload successful: {message}")
            self.refresh_file_list()
            QMessageBox.information(self, "Upload", "File uploaded successfully!")
        else:
            self.progress_label.setText("Upload failed")
            self.progress_bar.setValue(0)
            self.log_message(f"Upload failed: {message}")
            QMessageBox.critical(self, "Upload Error", message)
    
    def download_file(self):
        """Download a file"""
        filename = self.download_filename.text().strip()
        if not filename:
            QMessageBox.warning(self, "Download", "Please enter a filename")
            return
        
        save_path, _ = QFileDialog.getSaveFileName(self, "Save File As", filename)
        if not save_path:
            return
        
        self.log_message(f"Starting download: {filename}")
        self.progress_label.setText(f"Downloading {filename}...")
        self.progress_bar.setValue(0)
        self.download_btn.setEnabled(False)
        
        # Start download thread
        self.transfer_thread = FileTransferThread(
            self.client, 'download', filename=filename, save_path=save_path
        )
        self.transfer_thread.progress_updated.connect(self.update_progress)
        self.transfer_thread.transfer_completed.connect(self.download_completed)
        self.transfer_thread.start()
    
    def download_completed(self, success: bool, message: str):
        """Handle download completion"""
        self.download_btn.setEnabled(True)
        if success:
            self.progress_label.setText("Download completed")
            self.progress_bar.setValue(100)
            self.log_message(f"Download successful: {message}")
            QMessageBox.information(self, "Download", "File downloaded successfully!")
        else:
            self.progress_label.setText("Download failed")
            self.progress_bar.setValue(0)
            self.log_message(f"Download failed: {message}")
            QMessageBox.critical(self, "Download Error", message)
    
    def update_progress(self, progress: int):
        """Update the progress bar"""
        self.progress_bar.setValue(progress)
    
    def refresh_file_list(self):
        """Refresh the list of files on the server"""
        if not self.client.authenticated:
            return
        
        self.log_message("Refreshing file list...")
        success, files, message = self.client.list_files()
        
        self.file_list.clear()
        if success:
            for file_info in files:
                # Handle both string and dictionary formats
                if isinstance(file_info, str):
                    # Server returns simple string filenames
                    filename = file_info
                    item_text = filename
                    file_size = "Unknown"
                    created_date = "Unknown"
                elif isinstance(file_info, dict):
                    # Server returns dictionary with metadata
                    filename = file_info.get('filename', 'Unknown')
                    file_size = file_info.get('size', 0)
                    created_date = file_info.get('created_date', 'Unknown')
                    
                    if isinstance(file_size, int) and file_size > 0:
                        item_text = f"{filename} ({file_size:,} bytes) - {created_date}"
                    else:
                        item_text = f"{filename} - {created_date}"
                else:
                    # Fallback for unexpected format
                    filename = str(file_info)
                    item_text = filename
                
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, filename)  # Store actual filename
                self.file_list.addItem(item)
            
            self.log_message(f"Found {len(files)} files")
        else:
            self.log_message(f"Failed to list files: {message}")
    
    def on_file_double_click(self, item):
        """Handle double-click on file list item"""
        filename = item.data(Qt.UserRole)
        self.download_filename.setText(filename)
        
    def clear_log(self):
        """Clear the log"""
        self.log_text.clear()
        
    def closeEvent(self, event):
        """Handle application close"""
        if self.client.socket:
            self.client.disconnect()
        event.accept()

def main():
    """Main function"""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("File Transfer Client")
    app.setApplicationVersion("1.0")
    
    # Create and show main window
    window = FileTransferApp()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()