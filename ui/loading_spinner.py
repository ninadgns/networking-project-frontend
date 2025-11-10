"""
Loading spinner widget for indicating background operations
"""

from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout
from PyQt5.QtCore import QTimer, QPropertyAnimation, QRect, pyqtProperty
from PyQt5.QtGui import QPainter, QPen, QColor
from PyQt5.QtCore import Qt

class LoadingSpinner(QWidget):
    """A rotating loading spinner widget"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angle = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.rotate)
        self.setFixedSize(30, 30)
    
    def start(self):
        """Start the spinning animation"""
        self.timer.start(50)  # Update every 50ms
        self.show()
    
    def stop(self):
        """Stop the spinning animation"""
        self.timer.stop()
        self.hide()
    
    def rotate(self):
        """Rotate the spinner"""
        self.angle = (self.angle + 10) % 360
        self.update()
    
    def paintEvent(self, event):
        """Paint the spinner"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Set up the painter
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.angle)
        
        # Draw the spinner
        pen = QPen(QColor(52, 152, 219), 3)
        painter.setPen(pen)
        
        for i in range(8):
            painter.drawLine(0, -10, 0, -8)
            painter.rotate(45)

class LoadingButton(QWidget):
    """A button that shows loading state"""
    
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.original_text = text
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the loading button UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create spinner (initially hidden)
        self.spinner = LoadingSpinner()
        self.spinner.hide()
        
        # Create label for text
        self.text_label = QLabel(self.original_text)
        self.text_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(self.spinner)
        layout.addWidget(self.text_label)
        layout.addStretch()
    
    def set_loading(self, loading=True, text="Loading..."):
        """Set the loading state"""
        if loading:
            self.spinner.start()
            self.text_label.setText(text)
            self.setEnabled(False)
        else:
            self.spinner.stop()
            self.text_label.setText(self.original_text)
            self.setEnabled(True)
    
    def mousePressEvent(self, event):
        """Handle mouse press to emit clicked signal"""
        if self.isEnabled():
            # You can connect this to a clicked signal if needed
            pass