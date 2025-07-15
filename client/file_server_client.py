import socket
import struct
import json
import os
from typing import Optional, List, Dict, Callable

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
            auth_data = {"token": token}
            self.send_message(auth_data)
            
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
    
    def upload_file(self, file_path: str, progress_callback: Optional[Callable[[int], None]] = None) -> tuple[bool, str]:
        """Upload a file to the server"""
        try:
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            request = {
                "operation": "upload",
                "filename": filename,
                "file_size": file_size
            }
            self.send_message(request)
            
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_upload':
                return False, f"Server not ready: {response.get('error', 'Unknown error') if response else 'No response'}"
            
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
            
            final_response = self.receive_message()
            if final_response and final_response.get('status') == 'success':
                return True, final_response.get('message', 'Upload successful')
            else:
                return False, final_response.get('error', 'Upload failed') if final_response else 'No response'
                
        except Exception as e:
            return False, f"Upload error: {str(e)}"
    
    def download_file(self, filename: str, save_path: str, progress_callback: Optional[Callable[[int], None]] = None) -> tuple[bool, str]:
        """Download a file from the server"""
        try:
            request = {
                "operation": "download",
                "filename": filename
            }
            self.send_message(request)
            
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_download':
                return False, f"Download failed: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            file_size = response.get('file_size')
            if not file_size:
                return False, "Invalid file size"
            
            self.send_message({"status": "ready"})
            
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
                files_data = response.get('files', [])
                
                # Ensure files_data is in the correct format
                formatted_files = []
                for file_item in files_data:
                    if isinstance(file_item, str):
                        # If it's just a filename string, create a dict
                        formatted_files.append({
                            'filename': file_item,
                            'size': 0  # Default size if not provided
                        })
                    elif isinstance(file_item, dict):
                        # If it's already a dict, keep it as is
                        formatted_files.append(file_item)
                    else:
                        # Fallback for unexpected types
                        formatted_files.append({
                            'filename': str(file_item),
                            'size': 0
                        })
                
                return True, formatted_files, "Files listed successfully"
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
            length_data = self.socket.recv(4)
            if len(length_data) != 4:
                return None
            
            length = struct.unpack('!I', length_data)[0]
            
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