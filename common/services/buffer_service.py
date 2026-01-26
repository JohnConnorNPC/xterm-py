"""Buffer service for managing terminal buffers."""

from typing import Optional, Dict, Any
from common.types import IBuffer, IBufferSet, Event, IEvent, IAttributeData
from common.buffer.buffer import Buffer
from common.buffer.buffer_set import BufferSet
from common.services.options_service import OptionsService


class BufferService:
    """Service for managing terminal buffers."""
    
    def __init__(self, options_service: OptionsService):
        """Initialize buffer service."""
        self._options_service = options_service
        self._buffers: Optional[BufferSet] = None
        self._cols: int = 0
        self._rows: int = 0
        self._on_resize = Event()
        self._on_buffer_activate = Event()
        
        # Initialize buffers
        self._create_buffers()
    
    @property
    def buffers(self) -> IBufferSet:
        """Get buffer set."""
        if not self._buffers:
            self._create_buffers()
        return self._buffers
    
    @property
    def buffer(self) -> IBuffer:
        """Get active buffer."""
        return self.buffers.active
    
    @property
    def cols(self) -> int:
        """Get column count."""
        return self._cols
    
    @property
    def rows(self) -> int:
        """Get row count."""
        return self._rows
    
    @property
    def on_resize(self) -> IEvent:
        """Event fired on resize."""
        return self._on_resize
    
    @property
    def on_buffer_activate(self) -> IEvent:
        """Event fired when buffer is activated."""
        return self._on_buffer_activate
    
    def resize(self, cols: int, rows: int):
        """Resize buffers."""
        if self._cols == cols and self._rows == rows:
            return
        
        self._cols = cols
        self._rows = rows
        
        # Resize all buffers
        if self._buffers:
            self._buffers.resize(cols, rows)
        
        # Fire resize event
        self._on_resize.fire({"cols": cols, "rows": rows})
    
    def reset(self):
        """Reset buffer service."""
        self._create_buffers()
        self._on_buffer_activate.fire({"activeBuffer": self.buffer, "inactiveBuffer": None})
    
    def set_buffer(self, buffer_type: str):
        """
        Set active buffer.
        
        Args:
            buffer_type: 'normal' or 'alternate'
        """
        if self._buffers:
            old_buffer = self.buffer
            
            if buffer_type == "alternate":
                self._buffers.activate_alt_buffer()
            else:
                self._buffers.activate_normal_buffer()
            
            if old_buffer != self.buffer:
                self._on_buffer_activate.fire({
                    "activeBuffer": self.buffer,
                    "inactiveBuffer": old_buffer
                })
    
    def _create_buffers(self):
        """Create buffer set."""
        cols = self._options_service.get_option("cols") or 80
        rows = self._options_service.get_option("rows") or 24
        scrollback = self._options_service.get_option("scrollback") or 1000
        
        self._cols = cols
        self._rows = rows
        
        self._buffers = BufferSet(
            cols=cols,
            rows=rows,
            scrollback=scrollback,
            options_service=self._options_service,
            buffer_service=self
        )