"""
Application styles and themes with loading animations
"""

APP_STYLES = """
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
    min-height: 20px;
}
QPushButton:hover {
    background-color: #45a049;
}
QPushButton:disabled {
    background-color: #cccccc;
    color: #666666;
}
QPushButton.register-btn {
    background-color: #2196F3;
}
QPushButton.register-btn:hover {
    background-color: #1976D2;
}
QPushButton.register-btn:disabled {
    background-color: #cccccc;
    color: #666666;
}
QLineEdit {
    padding: 8px;
    border: 1px solid #ddd;
    border-radius: 4px;
}
QLineEdit:disabled {
    background-color: #f5f5f5;
    color: #999999;
}
QProgressBar {
    border: 2px solid grey;
    border-radius: 5px;
    text-align: center;
    height: 20px;
}
QProgressBar::chunk {
    background-color: #4CAF50;
    width: 20px;
    border-radius: 3px;
}
"""