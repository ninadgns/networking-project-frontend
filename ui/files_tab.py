"""
Files tab UI components for file operations
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, 
                           QGroupBox, QPushButton, QListWidget, QListWidgetItem,
                           QFileDialog, QProgressBar, QLabel, QMessageBox)
from PyQt5.QtCore import pyqtSignal, QTimer
from PyQt5.QtGui import QFont
from .loading_spinner import LoadingSpinner

class FilesTab(QWidget):
    """Files tab widget for file operations"""
    
    upload_requested = pyqtSignal(str)  # file_path
    download_requested = pyqtSignal(str, str)  # filename, save_path
    refresh_requested = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.selected_file_path = None  # Initialize the attribute
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the files UI"""
        layout = QVBoxLayout(self)
        
        # Upload group
        self.create_upload_group(layout)
        
        # Server files group
        self.create_server_files_group(layout)
        
        # File operations progress
        self.create_progress_group(layout)
        
        layout.addStretch()
    
    def create_upload_group(self, parent_layout):
        """Create file upload section"""
        upload_group = QGroupBox("Upload Files")
        upload_layout = QVBoxLayout(upload_group)
        
        # Upload controls
        controls_layout = QHBoxLayout()
        
        self.select_file_btn = QPushButton("Select File")
        self.select_file_btn.clicked.connect(self.select_file_for_upload)
        controls_layout.addWidget(self.select_file_btn)
        
        self.upload_btn = QPushButton("Upload")
        self.upload_btn.clicked.connect(self.upload_file)
        self.upload_btn.setEnabled(False)
        controls_layout.addWidget(self.upload_btn)
        
        # Upload spinner
        self.upload_spinner = LoadingSpinner()
        self.upload_spinner.hide()
        controls_layout.addWidget(self.upload_spinner)
        
        controls_layout.addStretch()
        upload_layout.addLayout(controls_layout)
        
        # Selected file display
        self.selected_file_label = QLabel("No file selected")
        self.selected_file_label.setStyleSheet("color: #666; font-style: italic;")
        upload_layout.addWidget(self.selected_file_label)
        
        parent_layout.addWidget(upload_group)
    
    def create_server_files_group(self, parent_layout):
        """Create server files listing section"""
        server_group = QGroupBox("Server Files")
        server_layout = QVBoxLayout(server_group)
        
        # Refresh controls
        refresh_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("Refresh File List")
        self.refresh_btn.clicked.connect(self.refresh_files)
        refresh_layout.addWidget(self.refresh_btn)
        
        # Refresh spinner
        self.refresh_spinner = LoadingSpinner()
        self.refresh_spinner.hide()
        refresh_layout.addWidget(self.refresh_spinner)
        
        refresh_layout.addStretch()
        server_layout.addLayout(refresh_layout)
        
        # Files list
        self.files_list = QListWidget()
        self.files_list.itemDoubleClicked.connect(self.download_selected_file)
        server_layout.addWidget(self.files_list)
        
        # Download button
        download_layout = QHBoxLayout()
        
        self.download_btn = QPushButton("Download Selected")
        self.download_btn.clicked.connect(self.download_selected_file)
        self.download_btn.setEnabled(False)
        download_layout.addWidget(self.download_btn)
        
        # Download spinner
        self.download_spinner = LoadingSpinner()
        self.download_spinner.hide()
        download_layout.addWidget(self.download_spinner)
        
        download_layout.addStretch()
        server_layout.addLayout(download_layout)
        
        # Enable download button when item is selected
        self.files_list.itemSelectionChanged.connect(self.on_file_selection_changed)
        
        parent_layout.addWidget(server_group)
    
    def create_progress_group(self, parent_layout):
        """Create file transfer progress section"""
        progress_group = QGroupBox("Transfer Progress")
        progress_layout = QFormLayout(progress_group)
        
        # Current operation label
        self.operation_label = QLabel("No active transfers")
        progress_layout.addRow("Current Operation:", self.operation_label)
        
        # Progress bar
        self.transfer_progress = QProgressBar()
        self.transfer_progress.setRange(0, 100)
        self.transfer_progress.setValue(0)
        self.transfer_progress.hide()
        progress_layout.addRow("Progress:", self.transfer_progress)
        
        parent_layout.addWidget(progress_group)
    
    def select_file_for_upload(self):
        """Select a file for upload"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Select File to Upload",
            "",
            "All Files (*)"
        )
        
        if file_path:
            self.selected_file_path = file_path
            # Use os.path.basename for cross-platform compatibility
            import os
            filename = os.path.basename(file_path)
            self.selected_file_label.setText(f"Selected: {filename}")
            self.selected_file_label.setStyleSheet("color: #333; font-weight: bold;")
            self.upload_btn.setEnabled(True)
        else:
            self.selected_file_path = None
            self.selected_file_label.setText("No file selected")
            self.selected_file_label.setStyleSheet("color: #666; font-style: italic;")
            self.upload_btn.setEnabled(False)
    
    def upload_file(self):
        """Upload the selected file"""
        if self.selected_file_path:
            self.set_upload_loading(True)
            self.upload_requested.emit(self.selected_file_path)
    
    def download_selected_file(self):
        """Download the selected file"""
        current_item = self.files_list.currentItem()
        if current_item:
            # Extract filename from display text (handle both formats)
            display_text = current_item.text()
            if ' - ' in display_text:
                filename = display_text.split(' - ')[0]  # Remove size info
            else:
                filename = display_text  # Just the filename
            
            save_path, _ = QFileDialog.getSaveFileName(
                self,
                f"Save {filename}",
                filename,
                "All Files (*)"
            )
            
            if save_path:
                self.set_download_loading(True)
                self.download_requested.emit(filename, save_path)
    
    def refresh_files(self):
        """Refresh the files list"""
        self.set_refresh_loading(True)
        self.refresh_requested.emit()
    
    def on_file_selection_changed(self):
        """Handle file selection change"""
        has_selection = len(self.files_list.selectedItems()) > 0
        self.download_btn.setEnabled(has_selection)
    
    def _has_selected_file(self) -> bool:
        """Check if a file is selected for upload"""
        return self.selected_file_path is not None and self.selected_file_path != ""
    
    def set_upload_loading(self, loading=True):
        """Set upload loading state"""
        if loading:
            self.upload_btn.setText("Uploading...")
            self.upload_btn.setEnabled(False)
            self.select_file_btn.setEnabled(False)
            self.upload_spinner.start()
            self.operation_label.setText("Uploading file...")
            self.transfer_progress.show()
        else:
            self.upload_btn.setText("Upload")
            self.upload_btn.setEnabled(self._has_selected_file())  # Use helper method
            self.select_file_btn.setEnabled(True)
            self.upload_spinner.stop()
            self.operation_label.setText("No active transfers")
            self.transfer_progress.hide()
            self.transfer_progress.setValue(0)
    
    def set_download_loading(self, loading=True):
        """Set download loading state"""
        if loading:
            self.download_btn.setText("Downloading...")
            self.download_btn.setEnabled(False)
            self.refresh_btn.setEnabled(False)
            self.download_spinner.start()
            self.operation_label.setText("Downloading file...")
            self.transfer_progress.show()
        else:
            self.download_btn.setText("Download Selected")
            self.download_btn.setEnabled(len(self.files_list.selectedItems()) > 0)
            self.refresh_btn.setEnabled(True)
            self.download_spinner.stop()
            self.operation_label.setText("No active transfers")
            self.transfer_progress.hide()
            self.transfer_progress.setValue(0)
    
    def set_refresh_loading(self, loading=True):
        """Set refresh loading state"""
        if loading:
            self.refresh_btn.setText("Refreshing...")
            self.refresh_btn.setEnabled(False)
            self.refresh_spinner.start()
        else:
            self.refresh_btn.setText("Refresh File List")
            self.refresh_btn.setEnabled(True)
            self.refresh_spinner.stop()
    
    def update_transfer_progress(self, progress):
        """Update transfer progress"""
        self.transfer_progress.setValue(progress)
    
    def update_files_list(self, files):
        """Update the files list - handles both string filenames and dict file info"""
        self.files_list.clear()
        self.set_refresh_loading(False)
        
        if not files:
            item = QListWidgetItem("No files on server")
            item.setFont(QFont("Arial", 9, QFont.StyleItalic))
            self.files_list.addItem(item)
        else:
            for file_info in files:
                # Handle both string filenames and dictionary file info
                if isinstance(file_info, str):
                    # If it's just a string filename
                    filename = file_info
                    display_text = filename
                elif isinstance(file_info, dict):
                    # If it's a dictionary with file info
                    filename = file_info.get('filename', 'Unknown')
                    size = file_info.get('size', 0)
                    
                    # Format file size
                    if size < 1024:
                        size_str = f"{size} B"
                    elif size < 1024 * 1024:
                        size_str = f"{size / 1024:.1f} KB"
                    else:
                        size_str = f"{size / (1024 * 1024):.1f} MB"
                    
                    if size !=0:
                        display_text = f"{filename} - {size_str}"
                    else:
                        display_text = filename
                else:
                    # Fallback for unexpected data types
                    display_text = str(file_info)
                
                item = QListWidgetItem(display_text)
                self.files_list.addItem(item)
    
    def handle_transfer_error(self, error_message):
        """Handle transfer errors"""
        self.set_upload_loading(False)
        self.set_download_loading(False)
        QMessageBox.critical(self, "Transfer Error", error_message)
    
    def handle_transfer_success(self, message):
        """Handle successful transfers"""
        self.set_upload_loading(False)
        self.set_download_loading(False)
        
        # Clear selected file after successful upload
        if "upload" in message.lower():
            self.selected_file_path = None
            self.selected_file_label.setText("No file selected")
            self.selected_file_label.setStyleSheet("color: #666; font-style: italic;")
            self.upload_btn.setEnabled(False)
            # Auto-refresh files list after upload
            QTimer.singleShot(500, self.refresh_files)
        
        QMessageBox.information(self, "Success", message)