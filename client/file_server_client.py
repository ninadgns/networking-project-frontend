import socket
import struct
import json
import os
import threading
import time
from typing import Optional, List, Dict, Callable

class FileServerClient:
    """Client for communicating with the file server"""
    
    def __init__(self, host='localhost', port=8889):
        self.host = host
        self.port = port
        self.socket = None
        self.authenticated = False
        self.username = None
        
        self.window_size = 10
        self.chunk_size = 8192
        self.timeout = 5.0
        self.max_retries = 3

        
        self.window_base = 0
        self.next_seq_num = 0
        self.window = {}  # seq_num -> (data, timestamp, retry_count)
        self.ack_received = threading.Event()
        self.upload_complete = threading.Event()
        self.error_occurred = threading.Event()
        self.error_message = ""

        
    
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
        """Upload a file to the server with sliding window flow control"""
        try:
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            total_chunks = (file_size + self.chunk_size - 1) // self.chunk_size
            
            # Initial handshake
            request = {
                "operation": "upload",
                "filename": filename,
                "file_size": file_size,
                "chunk_size": self.chunk_size,
                "window_size": self.window_size
            }
            self.send_message(request)
            
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_upload':
                return False, f"Server not ready: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            # Start ACK receiver thread
            ack_thread = threading.Thread(target=self._ack_receiver, daemon=True)
            ack_thread.start()
            
            # Start timeout handler thread
            timeout_thread = threading.Thread(target=self._timeout_handler, daemon=True)
            timeout_thread.start()
            
            # Read file and send chunks
            with open(file_path, 'rb') as f:
                sent_chunks = 0
                
                while sent_chunks < total_chunks and not self.error_occurred.is_set():
                    # Send chunks within window
                    while (self.next_seq_num < total_chunks and 
                           self.next_seq_num - self.window_base < self.window_size and
                           not self.error_occurred.is_set()):
                        
                        # Read chunk
                        chunk_data = f.read(self.chunk_size)
                        if not chunk_data:
                            break
                        
                        # Create packet with sequence number and data
                        packet = self._create_packet(self.next_seq_num, chunk_data)
                        
                        # Send packet
                        self.socket.sendall(packet)
                        
                        # Store in window for potential retransmission
                        self.window[self.next_seq_num] = (packet, time.time(), 0)
                        self.next_seq_num += 1
                        
                        if progress_callback:
                            progress = int((self.next_seq_num / total_chunks) * 100)
                            progress_callback(progress)
                    
                    # Wait for ACKs or timeout
                    if self.window:
                        self.ack_received.wait(timeout=0.1)
                        self.ack_received.clear()
                
                # Wait for all ACKs
                while self.window and not self.error_occurred.is_set():
                    self.ack_received.wait(timeout=0.1)
                    self.ack_received.clear()
                
                if self.error_occurred.is_set():
                    return False, self.error_message
                
                # Send end-of-file marker
                eof_packet = self._create_packet(-1, b'')
                self.socket.sendall(eof_packet)
            
            # Wait for final response
            final_response = self.receive_message()
            if final_response and final_response.get('status') == 'success':
                return True, final_response.get('message', 'Upload successful')
            else:
                return False, final_response.get('error', 'Upload failed') if final_response else 'No response'
                
        except Exception as e:
            return False, f"Upload error: {str(e)}"
    
    def _create_packet(self, seq_num: int, data: bytes) -> bytes:
        """Create a packet with sequence number and data"""
        # Packet format: [seq_num (4 bytes)] [data_length (4 bytes)] [data]
        header = struct.pack('!II', seq_num, len(data))
        return header + data
    
    def _ack_receiver(self):
        """Thread to receive ACKs from server"""
        try:
            while not self.upload_complete.is_set():
                try:
                    response = self.receive_message()
                    if response:
                        if response.get('type') == 'ack':
                            ack_num = response.get('ack_num')
                            if ack_num is not None:
                                self._process_ack(ack_num)
                        elif response.get('type') == 'nack':
                            seq_num = response.get('seq_num')
                            if seq_num is not None:
                                self._process_nack(seq_num)
                        elif response.get('status') == 'error':
                            self.error_message = response.get('error', 'Unknown error')
                            self.error_occurred.set()
                            break
                except Exception:
                    continue
        except Exception as e:
            self.error_message = f"ACK receiver error: {str(e)}"
            self.error_occurred.set()
    
    def _process_ack(self, ack_num: int):
        """Process received ACK"""
        # Remove acknowledged packets from window
        to_remove = []
        for seq_num in self.window:
            if seq_num <= ack_num:
                to_remove.append(seq_num)
        
        for seq_num in to_remove:
            del self.window[seq_num]
        
        # Update window base
        self.window_base = ack_num + 1
        self.ack_received.set()
    
    def _process_nack(self, seq_num: int):
        """Process received NACK - retransmit specific packet"""
        if seq_num in self.window:
            packet, timestamp, retry_count = self.window[seq_num]
            if retry_count < self.max_retries:
                # Retransmit packet
                self.socket.sendall(packet)
                self.window[seq_num] = (packet, time.time(), retry_count + 1)
            else:
                self.error_message = f"Max retries exceeded for packet {seq_num}"
                self.error_occurred.set()
    
    def _timeout_handler(self):
        """Handle timeouts and retransmissions"""
        while not self.upload_complete.is_set() and not self.error_occurred.is_set():
            current_time = time.time()
            to_retransmit = []
            
            for seq_num, (packet, timestamp, retry_count) in self.window.items():
                if current_time - timestamp > self.timeout:
                    if retry_count < self.max_retries:
                        to_retransmit.append(seq_num)
                    else:
                        self.error_message = f"Max retries exceeded for packet {seq_num}"
                        self.error_occurred.set()
                        return
            
            # Retransmit timed-out packets
            for seq_num in to_retransmit:
                if seq_num in self.window:
                    packet, _, retry_count = self.window[seq_num]
                    try:
                        self.socket.sendall(packet)
                        self.window[seq_num] = (packet, current_time, retry_count + 1)
                    except Exception as e:
                        self.error_message = f"Retransmission error: {str(e)}"
                        self.error_occurred.set()
                        return
            
            time.sleep(0.1)

    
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