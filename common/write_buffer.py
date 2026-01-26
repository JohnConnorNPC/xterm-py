"""Write buffer for managing terminal writes."""

import asyncio
from typing import Optional, Union, Callable, List, Tuple
from collections import deque
import logging


class WriteBuffer:
    """
    Manages writes to the terminal with async processing.
    Buffers writes and processes them in order.
    """
    
    def __init__(self, max_buffer_size: int = 10000):
        """
        Initialize write buffer.
        
        Args:
            max_buffer_size: Maximum buffer size before blocking
        """
        self._buffer: asyncio.Queue = asyncio.Queue(maxsize=max_buffer_size)
        self._callbacks: deque[Optional[Callable[[], None]]] = deque()
        self._logger = logging.getLogger(__name__)
        self._processing = False
    
    def write(self, data: Union[str, bytes], callback: Optional[Callable[[], None]] = None):
        """
        Write data to buffer.
        
        Args:
            data: Data to write
            callback: Optional callback when write is complete
        """
        try:
            # Convert bytes to string if needed
            if isinstance(data, bytes):
                data = data.decode('utf-8', errors='replace')
            
            # Add to buffer (non-blocking)
            self._buffer.put_nowait((data, callback))
        except asyncio.QueueFull:
            self._logger.error("Write buffer full, dropping write")
    
    async def get(self) -> Optional[Tuple[str, Optional[Callable[[], None]]]]:
        """
        Get next data from buffer.
        
        Returns:
            Tuple of (data, callback) or None
        """
        try:
            return await self._buffer.get()
        except asyncio.CancelledError:
            return None
    
    def clear(self):
        """Clear the write buffer."""
        # Clear the queue
        while not self._buffer.empty():
            try:
                self._buffer.get_nowait()
            except asyncio.QueueEmpty:
                break
        
        # Clear callbacks
        self._callbacks.clear()
        
        self._logger.debug("Write buffer cleared")
    
    @property
    def size(self) -> int:
        """Get current buffer size."""
        return self._buffer.qsize()
    
    @property
    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        return self._buffer.empty()
    
    def write_sync(self, data: Union[str, bytes]):
        """
        Write data synchronously (blocks if buffer full).
        
        Args:
            data: Data to write
        """
        # Convert bytes to string if needed
        if isinstance(data, bytes):
            data = data.decode('utf-8', errors='replace')
        
        # Create future for sync write
        loop = asyncio.get_event_loop()
        future = asyncio.ensure_future(self._buffer.put((data, None)))
        
        # Wait for write to complete
        if not loop.is_running():
            loop.run_until_complete(future)
        else:
            # If loop is already running, schedule as task
            asyncio.create_task(self._buffer.put((data, None)))