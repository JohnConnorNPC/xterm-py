"""Core terminal service."""

from typing import Optional, Dict, Any
from common.types import Event, IEvent, IModes
from common.services.buffer_service import BufferService
from common.services.log_service import LogService
from common.services.options_service import OptionsService


class CoreService:
    """
    Core terminal service managing terminal state and modes.
    """
    
    def __init__(self, buffer_service: BufferService, log_service: LogService,
                 options_service: OptionsService):
        """Initialize core service."""
        self._buffer_service = buffer_service
        self._log_service = log_service
        self._options_service = options_service
        
        # Terminal modes
        self.modes = IModes()
        
        # Events
        self._on_data = Event()
        self._on_user_input = Event()
        
        # Decoding state
        self.decode_private_modes = True
        
        # Is cursor initialized
        self.is_cursor_initialized = False
        
        # Is cursor hidden
        self.is_cursor_hidden = False
    
    @property
    def on_data(self) -> IEvent:
        """Event fired when data is sent."""
        return self._on_data
    
    @property 
    def on_user_input(self) -> IEvent:
        """Event fired on user input."""
        return self._on_user_input
    
    def reset(self):
        """Reset core service state."""
        # Reset modes to defaults
        self.modes = IModes()
        
        # Reset cursor state
        self.is_cursor_initialized = False
        self.is_cursor_hidden = False
        
        self._log_service.info("Core service reset")
    
    def trigger_data_event(self, data: str):
        """Trigger data event."""
        self._on_data.fire(data)
    
    def trigger_user_input_event(self):
        """Trigger user input event."""
        self._on_user_input.fire()