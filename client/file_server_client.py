import socket
import struct
import json
import os
import time
import threading
from typing import Optional, List, Dict, Callable
from collections import deque

from config import AppConfig 


class ReliableTransferProtocol:
    """Implements sliding window protocol for reliable data transfer"""
    
    def __init__(self, socket_obj: socket.socket
        , window_size=8, timeout=5.0, chunk_size=8192):
        self.socket = socket_obj
        self.window_size = window_size
        self.timeout = timeout
        self.chunk_size = chunk_size
        self.sequence_number = 0
        self.ack_number = 0
        self.window = deque()
        self.ack_received = {}
        self.retransmit_timer = {}
        self.lock = threading.Lock()
        
    def send_data_reliable(self, data: bytes, progress_callback: Optional[Callable[[int], None]] = None):
        """Send data using sliding window protocol"""
        print(f"Sending data of size {len(data)} bytes with chunk size {self.chunk_size} and window size {self.window_size}")
        total_size = len(data)
        sent_size = 0
        chunks = []
        
        # Split data into chunks
        for i in range(0, total_size, self.chunk_size):
            chunk = data[i:i + self.chunk_size]
            chunks.append(chunk)
        
        total_chunks = len(chunks)
        self.sequence_number = 0
        self.ack_received.clear()
        self.retransmit_timer.clear()
        
        print(f"Total chunks to send: {total_chunks}")
        
        # Sliding window implementation
        base = 0  # Base of the window
        next_seq = 0  # Next sequence number to send
        
        while base < total_chunks:
            print(f"Window base: {base}, next sequence: {next_seq}")
            # Send packets within the window
            while next_seq < min(base + self.window_size, total_chunks):
                if next_seq not in self.ack_received:
                    print(f"Sending chunk {next_seq} of size {len(chunks[next_seq])}")
                    self._send_data_packet(next_seq, chunks[next_seq])
                    self.retransmit_timer[next_seq] = time.time()
                    print(f"Packet {next_seq} sent, waiting for ACK")
                next_seq += 1
            
            # Wait for ACKs
            start_time = time.time()
            while time.time() - start_time < self.timeout:
                try:
                    ack_packet = self._receive_ack()
                    if ack_packet:
                        ack_seq = ack_packet.get('ack_seq', -1)
                        if ack_seq >= base and ack_seq not in self.ack_received:
                            self.ack_received[ack_seq] = True
                            
                            # Update progress
                            if progress_callback:
                                progress = int(((ack_seq + 1) / total_chunks) * 100)
                                progress_callback(progress)
                            
                            # Move window forward
                            while base in self.ack_received and base < total_chunks:
                                sent_size += len(chunks[base])
                                base += 1
                            
                            if base >= total_chunks:
                                break
                except socket.timeout:
                    continue
            
            # Handle timeouts - retransmit unacknowledged packets
            current_time = time.time()
            for seq in range(base, min(base + self.window_size, total_chunks)):
                if seq not in self.ack_received:
                    if seq in self.retransmit_timer and current_time - self.retransmit_timer[seq] > self.timeout:
                        self._send_data_packet(seq, chunks[seq])
                        self.retransmit_timer[seq] = current_time
        
        # Send end-of-transmission signal
        self._send_data_packet(-1, b'')
        
    def receive_data_reliable(self, expected_size: int, progress_callback: Optional[Callable[[int], None]] = None) -> bytes:
        """Receive data using sliding window protocol"""
        received_chunks = {}
        expected_seq = 0
        total_received = 0
        self.ack_received.clear()
        self.retransmit_timer.clear()
        
        while total_received <= expected_size:
            try:
                packet = self._receive_data_packet()
                if packet:
                    seq = packet.get('seq', -1)
                    data = packet.get('data', b'')
                    
                    if seq == -1:  # End of transmission
                        break
                    
                    # Send ACK for received packet
                    self._send_ack(seq)
                    
                    # Store packet if not already received
                    if seq not in received_chunks:
                        received_chunks[seq] = data
                        
                        # Update progress
                        if progress_callback:
                            progress = int((total_received / expected_size) * 100)
                            progress_callback(progress)
                    
                    # Deliver consecutive packets
                    while expected_seq in received_chunks:
                        total_received += len(received_chunks[expected_seq])
                        expected_seq += 1
                        
            except socket.timeout:
                continue
        
        # Reconstruct data in order
        result = b''
        for i in range(len(received_chunks)):
            if i in received_chunks:
                result += received_chunks[i]
        
        return result
    
    def _send_data_packet(self, seq: int, data: bytes):
        """Send a data packet with sequence number"""
        packet = {
            'type': 'data',
            'seq': seq,
            'data': data.hex() if data else ''
        }
        self._send_packet(packet)
    
    def _send_ack(self, seq: int):
        """Send an ACK packet"""
        packet = {
            'type': 'ack',
            'ack_seq': seq
        }
        self._send_packet(packet)
    
    def _receive_data_packet(self):
        """Receive a data packet"""
        packet = self._receive_packet()
        if packet and packet.get('type') == 'data':
            # Convert hex data back to bytes
            hex_data = packet.get('data', '')
            packet['data'] = bytes.fromhex(hex_data) if hex_data else b''
            return packet
        return None
    
    def _receive_ack(self):
        """Receive an ACK packet"""
        packet = self._receive_packet()
        if packet and packet.get('type') == 'ack':
            return packet
        return None
    
    def _send_packet(self, packet: dict):
        """Send a packet using the existing message protocol"""
        try:
            json_data = json.dumps(packet).encode('utf-8')
            length = len(json_data)
            self.socket.sendall(struct.pack('!I', length))
            self.socket.sendall(json_data)
            print(f"Sent packet: {packet}")
        except Exception as e:
            print(f"Failed to send packet: {e}")
    
    def _receive_packet(self) -> Optional[dict]:
        """Receive a packet using the existing message protocol"""
        try:
            # Set socket timeout for non-blocking receive
            self.socket.settimeout(0.1)
            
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
        except (socket.timeout, Exception):
            return None
        finally:
            self.socket.settimeout(None)

 
class FileServerClient:
    """Client for communicating with the file server"""
    
    def __init__(self, host: str = None, port: int = None):
        # Use centralized config if no host/port provided
        if host is None or port is None:
            default_host, default_port = AppConfig.get_socket_config()
            self.host = host or default_host
            self.port = port or default_port
        else:
            self.host = host
            self.port = port
            
        self.socket = None
        self.authenticated = False
        self.username = None
        self.reliable_protocol = None
    
    def connect(self) -> bool:
        """Connect to the server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.reliable_protocol = ReliableTransferProtocol(self.socket)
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
        """Upload a file to the server using reliable transfer"""
        try:
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            # total_chunks = (file_size + self.chunk_size - 1) // self.chunk_size
            
            # Send upload request
            request = {
                "operation": "upload",
                "filename": filename,
                "file_size": file_size,
                "reliable_transfer": True  # Indicate we want reliable transfer
            }
            self.send_message(request)
            # sleep 100ms 
            time.sleep(0.01)
            
            response = self.receive_message()
            
            if not response or response.get('status') != 'ready_for_upload':
                return False, f"Server not ready: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            time.sleep(0.01)
            # Read file data
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Use reliable transfer protocol
            self.reliable_protocol.send_data_reliable(file_data, progress_callback)
            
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
            
            time.sleep(0.01)

    
    def download_file(self, filename: str, save_path: str, progress_callback: Optional[Callable[[int], None]] = None) -> tuple[bool, str]:
        """Download a file from the server using reliable transfer"""
        try:
            request = {
                "operation": "download",
                "filename": filename,
                "reliable_transfer": True  # Indicate we want reliable transfer
            }
            self.send_message(request)
            
            response = self.receive_message()
            if not response or response.get('status') != 'ready_for_download':
                return False, f"Download failed: {response.get('error', 'Unknown error') if response else 'No response'}"
            
            file_size = response.get('file_size')
            if not file_size:
                return False, "Invalid file size"
            
            # Send ready signal
            self.send_message({"status": "ready"})
            
            # Use reliable transfer protocol to receive data
            file_data = self.reliable_protocol.receive_data_reliable(file_size, progress_callback)
            
            # Write to file
            with open(save_path, 'wb') as f:
                f.write(file_data)
            
            # Wait for completion confirmation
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
    
    def delete_file(self, filename: str) -> tuple[bool, str]:
        """Delete a file from the server"""
        try:
            request = {
                "operation": "delete",
                "filename": filename
            }
            self.send_message(request)
            
            response = self.receive_message()
            if response and response.get('status') == 'success':
                return True, response.get('message', f'File {filename} deleted successfully')
            else:
                error_msg = response.get('error', 'Delete failed') if response else 'No response'
                return False, error_msg
                
        except Exception as e:
            return False, f"Delete error: {str(e)}"
    
    def send_message(self, message: dict):
        """Send a JSON message with length prefix"""
        print(f"Sending message: {message}")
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
            
            print(f"Received message: {message_data.decode('utf-8')}")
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
        self.reliable_protocol = None