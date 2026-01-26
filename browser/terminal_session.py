"""Terminal session management."""

import asyncio
import os
import pty
import termios
import struct
import fcntl
import signal
from typing import Optional, AsyncGenerator
import logging

from common.types import ITerminalOptions
from common.core_terminal import CoreTerminal


class PtyProcess:
    """
    Manages a pseudo-terminal process.
    """
    
    def __init__(self, command: list = None):
        """
        Initialize PTY process.
        
        Args:
            command: Command to run (default: shell)
        """
        self.command = command or [os.environ.get('SHELL', '/bin/bash')]
        self.pid: Optional[int] = None
        self.fd: Optional[int] = None
        self._logger = logging.getLogger(__name__)
    
    def start(self, cols: int = 80, rows: int = 24):
        """
        Start the PTY process.
        
        Args:
            cols: Terminal columns
            rows: Terminal rows
        """
        # Create PTY
        pid, fd = pty.fork()
        
        if pid == 0:
            # Child process
            os.environ['TERM'] = 'xterm-256color'
            os.environ['LINES'] = str(rows)
            os.environ['COLUMNS'] = str(cols)
            
            # Execute command
            os.execvp(self.command[0], self.command)
        else:
            # Parent process
            self.pid = pid
            self.fd = fd
            
            # Set window size
            self.resize(cols, rows)
            
            # Make non-blocking
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            fcntl.fcntl(fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)
    
    def resize(self, cols: int, rows: int):
        """Resize PTY window."""
        if self.fd is not None:
            # Create winsize structure
            winsize = struct.pack('HHHH', rows, cols, 0, 0)
            fcntl.ioctl(self.fd, termios.TIOCSWINSZ, winsize)
    
    def write(self, data: bytes):
        """Write data to PTY."""
        if self.fd is not None:
            try:
                os.write(self.fd, data)
            except OSError as e:
                self._logger.error(f"PTY write error: {e}")
    
    def read(self) -> Optional[bytes]:
        """Read data from PTY."""
        if self.fd is not None:
            try:
                return os.read(self.fd, 4096)
            except OSError:
                return None
        return None
    
    def stop(self):
        """Stop the PTY process."""
        if self.pid:
            try:
                os.kill(self.pid, signal.SIGTERM)
                os.waitpid(self.pid, 0)
            except OSError:
                pass
        
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
        
        self.pid = None
        self.fd = None


class TerminalSession:
    """
    Manages a terminal session with PTY backend.
    """
    
    def __init__(self, options: ITerminalOptions):
        """
        Initialize terminal session.
        
        Args:
            options: Terminal options
        """
        self._options = options
        self._terminal = CoreTerminal(options)
        self._pty: Optional[PtyProcess] = None
        self._output_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._logger = logging.getLogger(__name__)
        
        # Connect terminal events
        self._setup_terminal_events()
    
    def _setup_terminal_events(self):
        """Setup terminal event handlers."""
        # When terminal sends data (e.g., from keyboard input)
        self._terminal.on_data.on(self._handle_terminal_data)
    
    def _handle_terminal_data(self, data: str):
        """Handle data from terminal to PTY."""
        if self._pty:
            self._pty.write(data.encode('utf-8'))
    
    async def start(self, command: list = None):
        """
        Start the terminal session.
        
        Args:
            command: Command to run
        """
        # Start PTY
        self._pty = PtyProcess(command)
        self._pty.start(self._options.cols, self._options.rows)
        
        # Start reading from PTY
        self._running = True
        asyncio.create_task(self._read_pty_loop())
        
        self._logger.info("Terminal session started")
    
    async def stop(self):
        """Stop the terminal session."""
        self._running = False
        
        if self._pty:
            self._pty.stop()
            self._pty = None
        
        self._logger.info("Terminal session stopped")
    
    async def write(self, data: str):
        """
        Write data to terminal.
        
        Args:
            data: Input data
        """
        # Send input through terminal (will trigger event to PTY)
        self._terminal.input(data)
    
    async def resize(self, cols: int, rows: int):
        """
        Resize terminal.
        
        Args:
            cols: New columns
            rows: New rows
        """
        self._terminal.resize(cols, rows)
        
        if self._pty:
            self._pty.resize(cols, rows)
    
    async def read_output(self) -> AsyncGenerator[str, None]:
        """
        Read output from terminal.
        
        Yields:
            Output strings
        """
        while self._running:
            try:
                output = await asyncio.wait_for(
                    self._output_queue.get(),
                    timeout=0.1
                )
                yield output
            except asyncio.TimeoutError:
                continue
    
    async def _read_pty_loop(self):
        """Read loop for PTY output."""
        while self._running and self._pty:
            try:
                # Read from PTY
                data = await asyncio.get_event_loop().run_in_executor(
                    None, self._pty.read
                )
                
                if data:
                    # Decode and write to terminal
                    text = data.decode('utf-8', errors='replace')
                    self._terminal.write(text)
                    
                    # Queue output for WebSocket
                    await self._output_queue.put(text)
                else:
                    # Small delay if no data
                    await asyncio.sleep(0.01)
                    
            except Exception as e:
                self._logger.error(f"PTY read error: {e}")
                break
        
        self._logger.info("PTY read loop ended")