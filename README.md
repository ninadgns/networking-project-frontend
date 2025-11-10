# SecureFile - File Transfer Client

A secure, reliable file transfer client application built with PyQt5 that implements sliding window protocol for reliable data transfer over TCP sockets. SecureFile provides a user-friendly graphical interface for uploading, downloading, and managing files on a remote server.

## Features

- **User Authentication**: Secure registration and login system with JWT token-based authentication
- **Reliable File Transfer**: Implements sliding window protocol for reliable data transfer with automatic retransmission
- **Modern UI**: Tabbed interface with intuitive design for easy navigation
- **File Management**: Upload, download, list, and delete files on the remote server
- **Session Persistence**: Auto-login functionality with saved authentication sessions
- **Progress Tracking**: Real-time progress bars for file transfers
- **Activity Logging**: Comprehensive logging system with export functionality
- **Cross-platform**: Works on Windows, Linux, and macOS

## Architecture

The application follows a modular architecture:

```
networking-project-frontend/
├── main.py                 # Main application entry point
├── config.py              # Centralized configuration
├── auth/                  # Authentication module
│   └── auth_service.py    # Handles user registration/login
├── client/                # Client communication module
│   └── file_server_client.py  # Socket client with reliable transfer protocol
├── threads/               # Background processing
│   └── file_transfer_thread.py  # File transfer thread
├── ui/                    # User interface components
│   ├── auth_tab.py        # Authentication UI
│   ├── connection_tab.py  # Connection management UI
│   ├── files_tab.py       # File operations UI
│   ├── logs_tab.py        # Logging UI
│   ├── loading_spinner.py # Loading animations
│   └── styles.py          # Application styling
└── assets/                # Application assets
    └── icons/             # Application icons
```

## Requirements

- Python 3.8 or higher
- PyQt5
- requests (for HTTP API calls)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd networking-project-frontend
```

### 2. Create Virtual Environment (Recommended)

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install PyQt5 requests
```

Or create a `requirements.txt` file:

```txt
PyQt5>=5.15.0
requests>=2.28.0
```

Then install:

```bash
pip install -r requirements.txt
```

## Configuration

The application uses centralized configuration in `config.py`. You can modify the following settings:

### API Server Configuration
- `API_HOST`: Default is `10.30.209.167`
- `API_PORT`: Default is `8000`

### Socket Server Configuration
- `SOCKET_HOST`: Default is `10.30.209.167`
- `SOCKET_PORT`: Default is `8889`

### File Transfer Configuration
- `CHUNK_SIZE`: 8192 bytes (8 KB)
- `WINDOW_SIZE`: 8 packets
- `TIMEOUT`: 5.0 seconds
- `MAX_RETRIES`: 3 attempts

You can override these values using environment variables:

```bash
export API_HOST=your-api-host
export API_PORT=8000
export SOCKET_HOST=your-socket-host
export SOCKET_PORT=8889
```

## Usage

### Running the Application

```bash
python main.py
```

### Application Workflow

1. **Authentication Tab**
   - Register a new account or login with existing credentials
   - Configure API host if needed
   - Authentication token is automatically saved for future sessions

2. **Connection Tab**
   - Connect to the socket server using the authentication token
   - Configure server host and port
   - Connection status is displayed in real-time

3. **Files Tab**
   - View list of files on the server
   - Upload files with progress tracking
   - Download files to local system
   - Delete files from server
   - Files are displayed in a grid view with icons

4. **Logs Tab**
   - View all application activities
   - Filter logs by type (Info, Warning, Error, Connection, etc.)
   - Export logs to a text file

### Auto-Login Feature

The application automatically checks for saved authentication sessions on startup. If a valid session is found, it will:
- Auto-login the user
- Auto-connect to the socket server
- Switch to the Files tab

## Reliable Transfer Protocol

The application implements a **sliding window protocol** for reliable file transfer:

- **Window Size**: 8 packets (configurable)
- **Chunk Size**: 8 KB per packet
- **Sequence Numbers**: Each packet has a unique sequence number
- **ACK Mechanism**: Server acknowledges received packets
- **Retransmission**: Unacknowledged packets are automatically retransmitted
- **Timeout Handling**: Packets that timeout are retransmitted up to MAX_RETRIES times

### Protocol Flow

1. **Upload**:
   - Client sends upload request with filename and file size
   - Server responds with ready signal
   - Client splits file into chunks and sends using sliding window
   - Server sends ACK for each received packet
   - Client retransmits unacknowledged packets on timeout
   - Server confirms successful upload

2. **Download**:
   - Client sends download request with filename
   - Server responds with file size and ready signal
   - Server sends file data using sliding window
   - Client sends ACK for each received packet
   - Client reconstructs file from received chunks
   - Server confirms successful download

## Building Executable

The application can be packaged into a standalone executable using PyInstaller:

### Install PyInstaller

```bash
pip install pyinstaller
```

### Build Executable

```bash
pyinstaller SecureFile.spec
```

The executable will be created in the `dist/` directory:
- **Linux/macOS**: `dist/SecureFile`
- **Windows**: `dist/SecureFile.exe`

### Build Options

The `SecureFile.spec` file contains the build configuration:
- Includes all necessary modules and assets
- Sets application icon
- Creates windowed (non-console) executable
- Optimizes with UPX compression

## Project Structure Details

### Authentication Service (`auth/auth_service.py`)
- Handles user registration and login
- Manages JWT tokens
- Validates tokens with the API server
- Persists authentication sessions

### File Server Client (`client/file_server_client.py`)
- Implements `ReliableTransferProtocol` class for sliding window
- Handles socket communication
- Manages file upload/download operations
- Implements retransmission logic

### UI Components
- **AuthTab**: User registration and login interface
- **ConnectionTab**: Server connection management
- **FilesTab**: File operations with grid view
- **LogsTab**: Activity logging and export

## Troubleshooting

### Connection Issues
- Verify the API server is running and accessible
- Check socket server host and port configuration
- Ensure firewall allows connections on configured ports

### Authentication Errors
- Verify API server is running
- Check API host and port in configuration
- Clear saved session: Delete `~/.file_transfer_client/auth_token.json`

### File Transfer Issues
- Check network connectivity
- Verify file permissions
- Review logs tab for detailed error messages
- Ensure sufficient disk space for downloads

### Build Issues
- Ensure all dependencies are installed
- Check PyInstaller version compatibility
- Verify icon file exists at `assets/icons/app_icon.png`

## Development

### Adding New Features

1. **New UI Tab**: Create a new file in `ui/` directory and add to `main.py`
2. **New Protocol**: Extend `ReliableTransferProtocol` class
3. **New API Endpoint**: Update `AuthService` or create new service class

### Code Style
- Follow PEP 8 Python style guide
- Use type hints where possible
- Document classes and functions with docstrings
- Keep UI and business logic separated

## License

[Specify your license here]

## Authors

[Specify authors here]

## Acknowledgments

- Built for Networking Lab project
- Implements sliding window protocol for reliable data transfer
- Uses PyQt5 for cross-platform GUI

## Version

Current Version: 1.0

---

For more information or support, please refer to the project documentation or contact the development team.

