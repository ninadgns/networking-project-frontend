"""
Thread for handling file transfers in the background
"""

from PyQt5.QtCore import QThread, pyqtSignal
from client.file_server_client import FileServerClient

class FileTransferThread(QThread):
    """Thread for handling file transfers"""
    progress_updated = pyqtSignal(int)
    transfer_completed = pyqtSignal(bool, str)
    
    def __init__(self, client: FileServerClient, operation: str, **kwargs):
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