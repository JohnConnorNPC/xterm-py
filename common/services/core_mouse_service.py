"""Core mouse service."""

from typing import Optional, Tuple
from enum import IntEnum
from common.services.buffer_service import BufferService
from common.services.core_service import CoreService


class MouseButton(IntEnum):
    """Mouse button codes."""
    LEFT = 0
    MIDDLE = 1
    RIGHT = 2
    NONE = 3
    WHEEL_UP = 4
    WHEEL_DOWN = 5
    WHEEL_LEFT = 6
    WHEEL_RIGHT = 7
    AUX8 = 8
    AUX9 = 9
    AUX10 = 10
    AUX11 = 11
    AUX12 = 12
    AUX13 = 13
    AUX14 = 14
    AUX15 = 15


class MouseAction(IntEnum):
    """Mouse action types."""
    UP = 0
    DOWN = 1
    DRAG = 2
    MOVE = 3


class CoreMouseService:
    """
    Core mouse service for handling mouse events.
    """
    
    def __init__(self, buffer_service: BufferService, core_service: CoreService):
        """Initialize core mouse service."""
        self._buffer_service = buffer_service
        self._core_service = core_service
        
        # Mouse tracking modes
        self.active_protocol = ""
        self.active_encoding = ""
        
        # Button state
        self._pressed_button: Optional[MouseButton] = None
        self._last_button: Optional[MouseButton] = None
    
    def add_encoding(self, encoding: str):
        """Add mouse encoding."""
        self.active_encoding = encoding
    
    def add_protocol(self, protocol: str):
        """Add mouse protocol."""
        self.active_protocol = protocol
    
    def reset(self):
        """Reset mouse service."""
        self.active_protocol = ""
        self.active_encoding = ""
        self._pressed_button = None
        self._last_button = None
    
    def get_coordinates(self, x: int, y: int, 
                       page: Optional[bool] = False) -> Tuple[int, int]:
        """
        Get mouse coordinates.
        
        Args:
            x: X coordinate (1-based)
            y: Y coordinate (1-based)
            page: Whether to use page coordinates
            
        Returns:
            Tuple of (x, y) coordinates
        """
        # Adjust for 1-based coordinates
        x = max(0, x - 1)
        y = max(0, y - 1)
        
        # Apply page offset if requested
        if page and self._buffer_service.buffer:
            y += self._buffer_service.buffer.ydisp
        
        return (x, y)
    
    def get_button(self, button: MouseButton, action: MouseAction,
                  shift: bool = False, alt: bool = False, 
                  ctrl: bool = False) -> int:
        """
        Get encoded button value.
        
        Args:
            button: Mouse button
            action: Mouse action
            shift: Shift key pressed
            alt: Alt key pressed
            ctrl: Ctrl key pressed
            
        Returns:
            Encoded button value
        """
        # Base button value
        value = button
        
        # Add modifiers
        if shift:
            value |= 4
        if alt:
            value |= 8
        if ctrl:
            value |= 16
        
        # Add action for some protocols
        if action == MouseAction.DRAG:
            value |= 32
        elif action == MouseAction.UP:
            value |= 3  # Release flag
        
        return value
    
    def trigger_mouse_event(self, params: dict):
        """
        Trigger mouse event.
        
        Args:
            params: Event parameters
        """
        # Extract parameters
        x = params.get('x', 1)
        y = params.get('y', 1) 
        button = params.get('button', MouseButton.NONE)
        action = params.get('action', MouseAction.UP)
        shift = params.get('shift', False)
        alt = params.get('alt', False)
        ctrl = params.get('ctrl', False)
        
        # Update button state
        if action == MouseAction.DOWN:
            self._pressed_button = button
        elif action == MouseAction.UP:
            self._pressed_button = None
        
        self._last_button = button
        
        # Format based on protocol and encoding
        sequence = self._format_sequence(x, y, button, action, shift, alt, ctrl)
        
        if sequence:
            self._core_service.trigger_data_event(sequence)
    
    def _format_sequence(self, x: int, y: int, button: MouseButton,
                        action: MouseAction, shift: bool, alt: bool, 
                        ctrl: bool) -> str:
        """Format mouse sequence based on active protocol."""
        # X10 protocol
        if self.active_protocol == "X10":
            if action == MouseAction.DOWN:
                cb = self.get_button(button, action, shift, alt, ctrl) + 32
                return f"\x1b[M{chr(cb)}{chr(x + 32)}{chr(y + 32)}"
        
        # Normal tracking
        elif self.active_protocol == "NORMAL":
            cb = self.get_button(button, action, shift, alt, ctrl) + 32
            return f"\x1b[M{chr(cb)}{chr(x + 32)}{chr(y + 32)}"
        
        # SGR protocol
        elif self.active_protocol == "SGR":
            cb = self.get_button(button, action, shift, alt, ctrl)
            action_char = 'M' if action != MouseAction.UP else 'm'
            return f"\x1b[<{cb};{x};{y}{action_char}"
        
        return ""