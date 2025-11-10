"""
Files tab UI components for file operations
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, 
                           QGroupBox, QPushButton, QListWidget, QListWidgetItem,
                           QFileDialog, QProgressBar, QLabel, QMessageBox,
                           QFrame, QSizePolicy, QScrollArea, QGridLayout)
from PyQt5.QtCore import pyqtSignal, QTimer, Qt, QSize
from PyQt5.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QPen, QBrush
from .loading_spinner import LoadingSpinner
import os
import mimetypes

class FileGridItem(QFrame):
    """Custom file item widget for grid display"""
    
    def __init__(self, filename, size=0, is_placeholder=False):
        super().__init__()
        self.filename = filename
        self.size = size
        self.is_placeholder = is_placeholder
        self.is_selected = False
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the file item UI"""
        self.setFixedSize(120, 140)
        self.setFrameStyle(QFrame.Box)
        self.setLineWidth(1)
        
        if self.is_placeholder:
            self.setStyleSheet("""
                QFrame {
                    background-color: #f8f9fa;
                    border: 1px dashed #dee2e6;
                    border-radius: 8px;
                    color: #6c757d;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #e9ecef;
                    border-radius: 8px;
                    padding: 8px;
                }
                QFrame:hover {
                    background-color: #f8f9fa;
                    border-color: #007bff;
                    transform: translateY(-2px);
                }
            """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        
        # File icon
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setFixedSize(64, 64)
        
        if self.is_placeholder:
            self.icon_label.setText("📁")
            self.icon_label.setStyleSheet("font-size: 32px; color: #6c757d;")
        else:
            icon_pixmap = self.get_file_icon()
            self.icon_label.setPixmap(icon_pixmap)
        
        layout.addWidget(self.icon_label)
        
        # Filename
        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.name_label.setWordWrap(True)
        self.name_label.setMaximumHeight(32)
        
        if self.is_placeholder:
            self.name_label.setText("No files on server")
            self.name_label.setStyleSheet("font-size: 12px; color: #6c757d; font-style: italic;")
        else:
            # Truncate long filenames
            display_name = self.filename
            if len(display_name) > 15:
                display_name = display_name[:12] + "..."
            self.name_label.setText(display_name)
            self.name_label.setStyleSheet("font-size: 11px; font-weight: 500; color: #333;")
            self.name_label.setToolTip(self.filename)
        
        layout.addWidget(self.name_label)
        
        # File size
        if not self.is_placeholder and self.size > 0:
            size_text = self.format_file_size(self.size)
            self.size_label = QLabel(size_text)
            self.size_label.setAlignment(Qt.AlignCenter)
            self.size_label.setStyleSheet("font-size: 9px; color: #6c757d;")
            layout.addWidget(self.size_label)
        
        layout.addStretch()
    
    def get_file_icon(self):
        """Get appropriate icon for file type"""
        file_ext = os.path.splitext(self.filename)[1].lower()
        
        # Create a colored icon based on file type
        pixmap = QPixmap(48, 48)
        pixmap.fill(Qt.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Determine color and icon based on file type
        if file_ext in ['.txt', '.md', '.rtf']:
            color = QColor('#4285f4')  # Blue
            icon_text = "📄"
        elif file_ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg']:
            color = QColor('#34a853')  # Green
            icon_text = "🖼️"
        elif file_ext in ['.mp4', '.avi', '.mkv', '.mov', '.wmv']:
            color = QColor('#ea4335')  # Red
            icon_text = "🎬"
        elif file_ext in ['.mp3', '.wav', '.flac', '.aac']:
            color = QColor('#ff6d01')  # Orange
            icon_text = "🎵"
        elif file_ext in ['.pdf']:
            color = QColor('#dc2626')  # Red
            icon_text = "📕"
        elif file_ext in ['.zip', '.rar', '.7z', '.tar', '.gz']:
            color = QColor('#9333ea')  # Purple
            icon_text = "📦"
        elif file_ext in ['.py', '.js', '.html', '.css', '.cpp', '.java']:
            color = QColor('#059669')  # Emerald
            icon_text = "💻"
        elif file_ext in ['.doc', '.docx']:
            color = QColor('#2563eb')  # Blue
            icon_text = "📘"
        elif file_ext in ['.xls', '.xlsx']:
            color = QColor('#16a34a')  # Green
            icon_text = "📊"
        else:
            color = QColor('#6b7280')  # Gray
            icon_text = "📄"
        
        # Draw background circle
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(color.darker(120), 2))
        painter.drawEllipse(4, 4, 40, 40)

        # Draw icon text
        painter.setPen(QPen(Qt.white))
        painter.setFont(QFont("Arial", 16))
        painter.drawText(8, 8, 32, 32, Qt.AlignCenter, icon_text)
                
        painter.end()
        return pixmap
    
    def format_file_size(self, size):
        """Format file size in human readable format"""
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        else:
            return f"{size / (1024 * 1024):.1f} MB"
    
    def mousePressEvent(self, event):
        """Handle mouse press for selection"""
        if not self.is_placeholder:
            self.toggle_selection()
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        """Handle double click for download"""
        if not self.is_placeholder:
            # Emit signal to parent for download
            parent = self.parent()
            while parent and not hasattr(parent, 'download_file_item'):
                parent = parent.parent()
            if parent:
                parent.download_file_item(self.filename)
        super().mouseDoubleClickEvent(event)
    
    def contextMenuEvent(self, event):
        """Handle right-click context menu"""
        if not self.is_placeholder:
            from PyQt5.QtWidgets import QMenu, QAction
            
            context_menu = QMenu(self)
            
            # Download action
            download_action = QAction("💾 Download", self)
            download_action.triggered.connect(lambda: self.download_file_item())
            context_menu.addAction(download_action)
            
            # Delete action
            delete_action = QAction("🗑️ Delete", self)
            delete_action.triggered.connect(lambda: self.delete_file_item(self.filename))
            context_menu.addAction(delete_action)
                        
            context_menu.exec_(event.globalPos())
    
    def download_file_item(self):
        """Trigger download for this file"""
        parent = self.parent()
        while parent and not hasattr(parent, 'download_file_item'):
            parent = parent.parent()
        if parent:
            parent.download_file_item(self.filename)
    
    def delete_file_item(self, filename):
        """Delete a specific file (called from context menu)"""
        # Show confirmation dialog
        from PyQt5.QtWidgets import QMessageBox
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Are you sure you want to delete '{filename}'?\n\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Find parent FilesTab to emit delete signal
            parent = self.parent()
            while parent and not hasattr(parent, 'delete_requested'):
                parent = parent.parent()
            if parent:
                parent.delete_requested.emit(filename)

    def toggle_selection(self):
        """Toggle selection state - only allow single selection"""
        # If this item is being selected, clear all other selections first
        if not self.is_selected:
            # Find the parent FilesTab to access all file items
            parent = self.parent()
            while parent and not hasattr(parent, 'file_items'):
                parent = parent.parent()
            
            if parent:
                # Clear all other selections
                for item in parent.file_items:
                    if item != self and item.is_selected:
                        item.set_selected(False)
        
        # Toggle this item's selection
        self.is_selected = not self.is_selected
        self.update_selection_style()
        
        # Notify parent of selection change
        parent = self.parent()
        while parent and not hasattr(parent, 'on_file_selection_changed'):
            parent = parent.parent()
        if parent:
            parent.on_file_selection_changed()
    
    def set_selected(self, selected):
        """Set selection state"""
        self.is_selected = selected
        self.update_selection_style()
    
    def update_selection_style(self):
        """Update visual style based on selection"""
        if self.is_selected:
            self.setStyleSheet("""
                QFrame {
                    background-color: #e3f2fd;
                    border: 2px solid #2196f3;
                    border-radius: 8px;
                    padding: 6px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #e9ecef;
                    border-radius: 8px;
                    padding: 8px;
                }
                QFrame:hover {
                    background-color: #f8f9fa;
                    border-color: #007bff;
                }
            """)

class FilesTab(QWidget):
    """Files tab widget for file operations with modern grid view"""
    
    upload_requested = pyqtSignal(str)  # file_path
    download_requested = pyqtSignal(str, str)  # filename, save_path
    refresh_requested = pyqtSignal()
    delete_requested = pyqtSignal(str)  # filename
    
    def __init__(self):
        super().__init__()
        self.selected_file_path = None
        self.file_items = []  # Store file grid items
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the modern files UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(16, 16, 16, 16)
        
        # Upload section
        self.create_upload_section(layout)
        
        # Server files section
        self.create_server_files_section(layout)
        
        # Progress section
        self.create_progress_section(layout)
        
        layout.addStretch()
    
    def create_upload_section(self, parent_layout):
        """Create modern file upload section"""
        upload_card = QFrame()
        upload_card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e9ecef;
                border-radius: 12px;
                padding: 16px;
            }
        """)
        upload_layout = QVBoxLayout(upload_card)
        
        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("📤 Upload Files")
        title_label.setStyleSheet("font-size: 16px; font-weight: 600; color: #333; margin-bottom: 8px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # Upload spinner
        self.upload_spinner = LoadingSpinner()
        self.upload_spinner.hide()
        header_layout.addWidget(self.upload_spinner)
        
        upload_layout.addLayout(header_layout)
        
        # Upload controls
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)
        
        self.select_file_btn = QPushButton("📁 Select File")
        self.select_file_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                border: 2px dashed #dee2e6;
                border-radius: 8px;
                padding: 12px 20px;
                font-weight: 500;
                color: #495057;
            }
            QPushButton:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
        """)
        self.select_file_btn.clicked.connect(self.select_file_for_upload)
        controls_layout.addWidget(self.select_file_btn)
        
        self.upload_btn = QPushButton("⬆️ Upload")
        self.upload_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-weight: 600;
                color: white;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                color: #dee2e6;
            }
        """)
        self.upload_btn.clicked.connect(self.upload_file)
        self.upload_btn.setEnabled(False)
        controls_layout.addWidget(self.upload_btn)
        
        upload_layout.addLayout(controls_layout)
        
        # Selected file display
        self.selected_file_label = QLabel("No file selected")
        self.selected_file_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-style: italic;
                padding: 8px;
                background-color: #f8f9fa;
                border-radius: 6px;
                margin-top: 8px;
            }
        """)
        upload_layout.addWidget(self.selected_file_label)
        
        parent_layout.addWidget(upload_card)
    
    def create_server_files_section(self, parent_layout):
        """Create modern server files section with grid view"""
        files_card = QFrame()
        files_card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e9ecef;
                border-radius: 12px;
                padding: 16px;
            }
        """)
        files_layout = QVBoxLayout(files_card)
        
        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("🗂️ Server Files")
        title_label.setStyleSheet("font-size: 16px; font-weight: 600; color: #333; margin-bottom: 8px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        # Move buttons to header - right side
        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: 500;
                color: white;
            }
            QPushButton:hover {
                background-color: #1e7e34;
            }
        """)
        self.refresh_btn.clicked.connect(self.refresh_files)
        header_layout.addWidget(self.refresh_btn)

        self.download_btn = QPushButton("💾 Download Selected")
        self.download_btn.setStyleSheet("""
            QPushButton {
                background-color: #17a2b8;
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: 500;
                color: white;
            }
            QPushButton:hover {
                background-color: #117a8b;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                color: #dee2e6;
            }
        """)
        self.download_btn.clicked.connect(self.download_selected_file)
        self.download_btn.setEnabled(False)
        header_layout.addWidget(self.download_btn)

        # Add delete button
        self.delete_btn = QPushButton("🗑️ Delete Selected")
        self.delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: 500;
                color: white;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:disabled {
                background-color: #6c757d;
                color: #dee2e6;
            }
        """)
        self.delete_btn.clicked.connect(self.delete_selected_file)
        self.delete_btn.setEnabled(False)
        header_layout.addWidget(self.delete_btn)

        # Download spinner
        self.download_spinner = LoadingSpinner()
        self.download_spinner.hide()
        header_layout.addWidget(self.download_spinner)

        # Delete spinner
        self.delete_spinner = LoadingSpinner()
        self.delete_spinner.hide()
        header_layout.addWidget(self.delete_spinner)

        # Refresh spinner
        self.refresh_spinner = LoadingSpinner()
        self.refresh_spinner.hide()
        header_layout.addWidget(self.refresh_spinner)

        files_layout.addLayout(header_layout)
        
        # Files grid container
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                min-height: 300px;
            }
        """)
        
        # Grid widget
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setContentsMargins(16, 16, 16, 16)
        
        scroll_area.setWidget(self.grid_widget)
        files_layout.addWidget(scroll_area)
        
        parent_layout.addWidget(files_card)
    
    def create_progress_section(self, parent_layout):
        """Create modern progress section"""
        progress_card = QFrame()
        progress_card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e9ecef;
                border-radius: 12px;
                padding: 16px;
            }
        """)
        progress_layout = QVBoxLayout(progress_card)
        
        # Header
        title_label = QLabel("📊 Transfer Progress")
        title_label.setStyleSheet("font-size: 16px; font-weight: 600; color: #333; margin-bottom: 8px;")
        progress_layout.addWidget(title_label)
        
        # Status and progress
        status_layout = QHBoxLayout()
        
        self.operation_label = QLabel("No active transfers")
        self.operation_label.setStyleSheet("color: #6c757d; font-weight: 500; font-size: 14px;")
        status_layout.addWidget(self.operation_label)
        status_layout.addStretch()
        
        # Add percentage label
        self.percentage_label = QLabel("0%")
        self.percentage_label.setStyleSheet("color: #007bff; font-weight: 600; font-size: 14px;")
        self.percentage_label.hide()
        status_layout.addWidget(self.percentage_label)
        
        progress_layout.addLayout(status_layout)
        
        # Progress bar with modern styling
        self.transfer_progress = QProgressBar()
        self.transfer_progress.setRange(0, 100)
        self.transfer_progress.setValue(0)
        self.transfer_progress.hide()
        self.transfer_progress.setTextVisible(False)  # Hide default text to use custom label
        self.transfer_progress.setFixedHeight(32)
        self.transfer_progress.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 16px;
                background-color: #f1f3f4;
                text-align: center;
                font-weight: 600;
                font-size: 12px;
                color: white;
            }
            QProgressBar::chunk {
                border-radius: 16px;
                background-color: #007bff;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
        """)
        progress_layout.addWidget(self.transfer_progress)
        
        # Speed and ETA info
        info_layout = QHBoxLayout()
        
        self.speed_label = QLabel("")
        self.speed_label.setStyleSheet("color: #5f6368; font-size: 12px; font-weight: 500;")
        self.speed_label.hide()
        info_layout.addWidget(self.speed_label)
        
        info_layout.addStretch()
        
        self.eta_label = QLabel("")
        self.eta_label.setStyleSheet("color: #5f6368; font-size: 12px; font-weight: 500;")
        self.eta_label.hide()
        info_layout.addWidget(self.eta_label)
        
        progress_layout.addLayout(info_layout)
        
        parent_layout.addWidget(progress_card)

    # ... existing code for file operations ...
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
            filename = os.path.basename(file_path)
            self.selected_file_label.setText(f"📄 Selected: {filename}")
            self.selected_file_label.setStyleSheet("""
                QLabel {
                    color: #28a745;
                    font-weight: 600;
                    padding: 8px;
                    background-color: #d4edda;
                    border: 1px solid #c3e6cb;
                    border-radius: 6px;
                    margin-top: 8px;
                }
            """)
            self.upload_btn.setEnabled(True)
        else:
            self.selected_file_path = None
            self.selected_file_label.setText("No file selected")
            self.selected_file_label.setStyleSheet("""
                QLabel {
                    color: #6c757d;
                    font-style: italic;
                    padding: 8px;
                    background-color: #f8f9fa;
                    border-radius: 6px;
                    margin-top: 8px;
                }
            """)
            self.upload_btn.setEnabled(False)

    def upload_file(self):
        """Upload the selected file"""
        if self.selected_file_path:
            self.set_upload_loading(True)
            self.upload_requested.emit(self.selected_file_path)

    def download_selected_file(self):
        """Download the selected file"""
        selected_items = [item for item in self.file_items if item.is_selected]
        
        if selected_items:
            filename = selected_items[0].filename
            save_path, _ = QFileDialog.getSaveFileName(
                self,
                f"Save {filename}",
                filename,
                "All Files (*)"
            )
            
            if save_path:
                self.set_download_loading(True)
                self.download_requested.emit(filename, save_path)

    def download_file_item(self, filename):
        """Download a specific file (called from double-click)"""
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

    def delete_selected_file(self):
        """Delete the selected file"""
        selected_items = [item for item in self.file_items if item.is_selected]
        
        if selected_items:
            filename = selected_items[0].filename
            
            # Show confirmation dialog
            from PyQt5.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                self,
                "Confirm Deletion",
                f"Are you sure you want to delete '{filename}'?\n\nThis action cannot be undone.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.set_delete_loading(True)
                self.delete_requested.emit(filename)

    def on_file_selection_changed(self):
        """Handle file selection change"""
        has_selection = any(item.is_selected for item in self.file_items)
        self.download_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection)

    def _has_selected_file(self) -> bool:
        """Check if a file is selected for upload"""
        return self.selected_file_path is not None and self.selected_file_path != ""

    def update_files_list(self, files):
        """Update the files grid with modern file items"""
        # Clear existing items
        for item in self.file_items:
            item.setParent(None)
        self.file_items.clear()
        
        # Clear grid layout
        for i in reversed(range(self.grid_layout.count())):
            child = self.grid_layout.itemAt(i).widget()
            if child:
                child.setParent(None)
        
        self.set_refresh_loading(False)
        
        if not files:
            # Show placeholder
            placeholder = FileGridItem("", 0, is_placeholder=True)
            self.grid_layout.addWidget(placeholder, 0, 0)
        else:
            # Add file items to grid
            columns = 5  # Number of columns in grid
            for index, file_info in enumerate(files):
                # Handle both string filenames and dictionary file info
                if isinstance(file_info, str):
                    filename = file_info
                    size = 0
                elif isinstance(file_info, dict):
                    filename = file_info.get('filename', 'Unknown')
                    size = file_info.get('size', 0)
                else:
                    filename = str(file_info)
                    size = 0
                
                file_item = FileGridItem(filename, size)
                self.file_items.append(file_item)
                
                row = index // columns
                col = index % columns
                self.grid_layout.addWidget(file_item, row, col)
            
            # Add stretch to fill remaining space
            self.grid_layout.setRowStretch(self.grid_layout.rowCount(), 1)

    # ... rest of existing methods remain the same ...
    def set_upload_loading(self, loading=True):
        """Set upload loading state with enhanced progress"""
        if loading:
            self.upload_btn.setText("⬆️ Uploading...")
            self.upload_btn.setEnabled(False)
            self.select_file_btn.setEnabled(False)
            self.upload_spinner.start()
            self.operation_label.setText("🔄 Uploading file...")
            self.transfer_progress.show()
            self.percentage_label.show()
            self.speed_label.show()
            self.eta_label.show()
            self.speed_label.setText("🚀 Calculating speed...")
            self.eta_label.setText("⏱️ Estimating time...")
        else:
            self.upload_btn.setText("⬆️ Upload")
            self.upload_btn.setEnabled(self._has_selected_file())
            self.select_file_btn.setEnabled(True)
            self.upload_spinner.stop()
            self.operation_label.setText("✅ Upload completed")
            self.transfer_progress.hide()
            self.percentage_label.hide()
            self.speed_label.hide()
            self.eta_label.hide()
            self.transfer_progress.setValue(0)

    def set_download_loading(self, loading=True):
        """Set download loading state with enhanced progress"""
        if loading:
            self.download_btn.setText("💾 Downloading...")
            self.download_btn.setEnabled(False)
            self.refresh_btn.setEnabled(False)
            self.download_spinner.start()
            self.operation_label.setText("🔄 Downloading file...")
            self.transfer_progress.show()
            self.percentage_label.show()
            self.speed_label.show()
            self.eta_label.show()
            self.speed_label.setText("🚀 Calculating speed...")
            self.eta_label.setText("⏱️ Estimating time...")
        else:
            self.download_btn.setText("💾 Download Selected")
            self.download_btn.setEnabled(any(item.is_selected for item in self.file_items))
            self.refresh_btn.setEnabled(True)
            self.download_spinner.stop()
            self.operation_label.setText("✅ Download completed")
            self.transfer_progress.hide()
            self.percentage_label.hide()
            self.speed_label.hide()
            self.eta_label.hide()
            self.transfer_progress.setValue(0)

    def set_refresh_loading(self, loading=True):
        """Set refresh loading state"""
        if loading:
            self.refresh_btn.setText("🔄 Refreshing...")
            self.refresh_btn.setEnabled(False)
            self.refresh_spinner.start()
        else:
            self.refresh_btn.setText("🔄 Refresh")
            self.refresh_btn.setEnabled(True)
            self.refresh_spinner.stop()

    def set_delete_loading(self, loading=True):
        """Set delete loading state"""
        if loading:
            self.delete_btn.setText("🗑️ Deleting...")
            self.delete_btn.setEnabled(False)
            self.refresh_btn.setEnabled(False)
            self.download_btn.setEnabled(False)
            self.delete_spinner.start()
            self.operation_label.setText("🔄 Deleting file...")
        else:
            self.delete_btn.setText("🗑️ Delete Selected")
            self.delete_btn.setEnabled(any(item.is_selected for item in self.file_items))
            self.refresh_btn.setEnabled(True)
            self.download_btn.setEnabled(any(item.is_selected for item in self.file_items))
            self.delete_spinner.stop()
            self.operation_label.setText("✅ Delete completed")

    def update_transfer_progress(self, progress):
        """Update transfer progress with single color"""
        self.transfer_progress.setValue(progress)
        self.percentage_label.setText(f"{progress}%")
        
        # Keep the same styling without gradient changes
        self.transfer_progress.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 16px;
                background-color: #f1f3f4;
                text-align: center;
                font-weight: 600;
                font-size: 12px;
                color: white;
            }
            QProgressBar::chunk {
                border-radius: 16px;
                background-color: #007bff;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
        """)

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
            self.selected_file_label.setStyleSheet("""
                QLabel {
                    color: #6c757d;
                    font-style: italic;
                    padding: 8px;
                    background-color: #f8f9fa;
                    border-radius: 6px;
                    margin-top: 8px;
                }
            """)
            self.upload_btn.setEnabled(False)
            # Auto-refresh files list after upload
            QTimer.singleShot(500, self.refresh_files)
        
        QMessageBox.information(self, "Success", message)

    def handle_delete_success(self, message):
        """Handle successful deletion"""
        self.set_delete_loading(False)
        
        # Clear selection after successful delete
        for item in self.file_items:
            item.set_selected(False)
        
        # Auto-refresh files list after deletion
        QTimer.singleShot(500, self.refresh_files)
        
        QMessageBox.information(self, "Success", message)

    def handle_delete_error(self, error_message):
        """Handle deletion errors"""
        self.set_delete_loading(False)
        QMessageBox.critical(self, "Delete Error", error_message)