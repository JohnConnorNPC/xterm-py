"""Buffer set implementation."""

from typing import Optional, Any
from common.types import IBuffer, IBufferSet
from common.buffer.buffer import Buffer
from common.services.options_service import OptionsService


class BufferSet(IBufferSet):
    """
    Manages normal and alternate buffers.
    """
    
    def __init__(self, cols: int, rows: int, scrollback: int,
                 options_service: OptionsService, buffer_service: Any):
        """
        Initialize buffer set.
        
        Args:
            cols: Column count
            rows: Row count
            scrollback: Scrollback lines
            options_service: Options service
            buffer_service: Buffer service
        """
        self._cols = cols
        self._rows = rows
        self._scrollback = scrollback
        self._options_service = options_service
        self._buffer_service = buffer_service
        
        # Create buffers
        self.normal = Buffer(True, options_service, buffer_service)  # Has scrollback
        self.alt = Buffer(False, options_service, buffer_service)    # No scrollback
        self.active = self.normal
        
        # Setup alt buffer
        self._setup_alt_buffer()
    
    def _setup_alt_buffer(self):
        """Setup alternate buffer."""
        # Alt buffer has no scrollback
        self.alt._has_scrollback = False
        # Clear alt buffer
        self.alt.fill_viewport_rows()
    
    def activate_normal_buffer(self):
        """Activate normal buffer."""
        if self.active != self.normal:
            # Save cursor position from alt buffer
            self.alt.saved_x = self.alt.x
            self.alt.saved_y = self.alt.y
            
            # Switch to normal buffer
            self.active = self.normal
            
            # Restore cursor position
            self.normal.x = self.normal.saved_x
            self.normal.y = self.normal.saved_y
    
    def activate_alt_buffer(self):
        """Activate alternate buffer."""
        if self.active != self.alt:
            # Save cursor position from normal buffer
            self.normal.saved_x = self.normal.x
            self.normal.saved_y = self.normal.y
            
            # Clear alt buffer
            self.alt.clear()
            
            # Switch to alt buffer
            self.active = self.alt
            
            # Reset cursor
            self.alt.x = 0
            self.alt.y = 0
    
    def resize(self, cols: int, rows: int):
        """Resize both buffers."""
        self._cols = cols
        self._rows = rows
        
        # Resize both buffers
        self.normal.resize(cols, rows)
        self.alt.resize(cols, rows)
    
    def reset(self):
        """Reset buffer set."""
        # Clear both buffers
        self.normal.clear()
        self.alt.clear()
        
        # Reset to normal buffer
        self.active = self.normal