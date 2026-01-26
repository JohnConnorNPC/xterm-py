"""Input handler for processing terminal input and escape sequences."""

import asyncio
from typing import Optional, Union, Callable, Dict, Any, List
from common.types import (
    IAttributeData, IParams, IFunctionIdentifier, 
    WindowsOptionsReportType, IColorEvent, Event, IEvent,
    Disposable, IDisposable
)
from common.services.buffer_service import BufferService
from common.services.charset_service import CharsetService
from common.services.core_service import CoreService
from common.services.log_service import LogService
from common.services.options_service import OptionsService
from common.services.osc_link_service import OscLinkService
from common.services.unicode_service import UnicodeService
from common.services.core_mouse_service import CoreMouseService


class InputHandler:
    """
    Handles terminal input and escape sequences.
    This is a simplified stub - full implementation would include
    complete escape sequence parsing and handling.
    """
    
    def __init__(self, buffer_service: BufferService, charset_service: CharsetService,
                 core_service: CoreService, log_service: LogService,
                 options_service: OptionsService, osc_link_service: OscLinkService,
                 unicode_service: UnicodeService, core_mouse_service: CoreMouseService):
        """Initialize input handler with services."""
        self._buffer_service = buffer_service
        self._charset_service = charset_service
        self._core_service = core_service
        self._log_service = log_service
        self._options_service = options_service
        self._osc_link_service = osc_link_service
        self._unicode_service = unicode_service
        self._core_mouse_service = core_mouse_service
        
        # Current attributes
        self._cur_attr_data = IAttributeData()
        self._erase_attr_data = IAttributeData()
        
        # Window title
        self._window_title = ""
        self._icon_name = ""
        
        # Events
        self._on_request_bell = Event()
        self._on_request_refresh_rows = Event()
        self._on_request_reset = Event()
        self._on_request_send_focus = Event()
        self._on_request_sync_scroll_bar = Event()
        self._on_request_windows_options_report = Event()
        self._on_a11y_char = Event()
        self._on_a11y_tab = Event()
        self._on_cursor_move = Event()
        self._on_line_feed = Event()
        self._on_scroll = Event()
        self._on_title_change = Event()
        self._on_color = Event()
        
        # Handler registries
        self._esc_handlers: Dict[str, Callable] = {}
        self._csi_handlers: Dict[str, Callable] = {}
        self._dcs_handlers: Dict[str, Callable] = {}
        self._osc_handlers: Dict[int, Callable] = {}
        
        # Register default handlers
        self._register_default_handlers()
    
    @property
    def on_request_bell(self) -> IEvent:
        return self._on_request_bell
    
    @property
    def on_request_refresh_rows(self) -> IEvent:
        return self._on_request_refresh_rows
    
    @property
    def on_request_reset(self) -> IEvent:
        return self._on_request_reset
    
    @property
    def on_cursor_move(self) -> IEvent:
        return self._on_cursor_move
    
    @property
    def on_line_feed(self) -> IEvent:
        return self._on_line_feed
    
    @property
    def on_scroll(self) -> IEvent:
        return self._on_scroll
    
    @property
    def on_title_change(self) -> IEvent:
        return self._on_title_change
    
    def _register_default_handlers(self):
        """Register default escape sequence handlers."""
        # CSI handlers
        self._csi_handlers['H'] = self._cursor_position  # CUP
        self._csi_handlers['J'] = self._erase_in_display  # ED
        self._csi_handlers['K'] = self._erase_in_line  # EL
        self._csi_handlers['m'] = self._char_attributes  # SGR
        
        # Add more handlers as needed...
    
    async def parse(self, data: Union[str, bytes]) -> Optional[bool]:
        """
        Parse input data.
        
        Args:
            data: Input data to parse
            
        Returns:
            True if async handling is needed
        """
        # Convert bytes to string if needed
        if isinstance(data, bytes):
            data = data.decode('utf-8', errors='replace')
        
        # Simple implementation - just print characters
        # Full implementation would parse escape sequences
        for char in data:
            if ord(char) >= 32:  # Printable character
                self._print_char(char)
            elif char == '\n':
                self._line_feed()
            elif char == '\r':
                self._carriage_return()
            elif char == '\x1b':
                # Start of escape sequence
                # TODO: Implement escape sequence parsing
                pass
        
        return None
    
    def _print_char(self, char: str):
        """Print a character at current position."""
        buffer = self._buffer_service.buffer
        
        # Get current line
        if buffer.y < buffer.lines.length:
            line = buffer.lines.get(buffer.y + buffer.ybase)
            if line:
                # Create cell data
                from common.buffer.cell_data import CellData
                cell = CellData()
                cell.content = ord(char) | (1 << 22)  # Width 1
                cell.fg = self._cur_attr_data.fg
                cell.bg = self._cur_attr_data.bg
                
                # Set cell
                line.set(buffer.x, cell)
                
                # Advance cursor
                buffer.x += 1
                if buffer.x >= self._buffer_service.cols:
                    buffer.x = 0
                    self._line_feed()
    
    def _line_feed(self):
        """Handle line feed."""
        buffer = self._buffer_service.buffer
        
        if buffer.y < buffer.scroll_bottom:
            buffer.y += 1
        else:
            # Scroll
            self._scroll()
        
        self._on_line_feed.fire()
    
    def _carriage_return(self):
        """Handle carriage return."""
        self._buffer_service.buffer.x = 0
    
    def _scroll(self):
        """Scroll buffer."""
        # TODO: Implement scrolling
        self._on_scroll.fire(1)
    
    def _cursor_position(self, params: IParams):
        """Handle cursor position (CUP)."""
        row = (params.params[0] or 1) - 1
        col = (params.params[1] or 1) - 1
        
        buffer = self._buffer_service.buffer
        buffer.y = max(0, min(row, self._buffer_service.rows - 1))
        buffer.x = max(0, min(col, self._buffer_service.cols - 1))
        
        self._on_cursor_move.fire()
    
    def _erase_in_display(self, params: IParams):
        """Handle erase in display (ED)."""
        mode = params.params[0] or 0
        # TODO: Implement display erasing
        self._on_request_refresh_rows.fire(None)
    
    def _erase_in_line(self, params: IParams):
        """Handle erase in line (EL)."""
        mode = params.params[0] or 0
        # TODO: Implement line erasing
    
    def _char_attributes(self, params: IParams):
        """Handle character attributes (SGR)."""
        # TODO: Implement SGR handling
        pass
    
    def reset(self):
        """Reset input handler state."""
        self._cur_attr_data = IAttributeData()
        self._erase_attr_data = IAttributeData()
        self._window_title = ""
        self._icon_name = ""
    
    def register_esc_handler(self, id: IFunctionIdentifier, 
                           callback: Callable[[], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register ESC sequence handler."""
        key = self._make_handler_key(id)
        self._esc_handlers[key] = callback
        return Disposable(lambda: self._esc_handlers.pop(key, None))
    
    def register_csi_handler(self, id: IFunctionIdentifier,
                           callback: Callable[[IParams], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register CSI sequence handler."""
        key = self._make_handler_key(id)
        self._csi_handlers[key] = callback
        return Disposable(lambda: self._csi_handlers.pop(key, None))
    
    def register_dcs_handler(self, id: IFunctionIdentifier,
                           callback: Callable[[str, IParams], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register DCS sequence handler."""
        key = self._make_handler_key(id)
        self._dcs_handlers[key] = callback
        return Disposable(lambda: self._dcs_handlers.pop(key, None))
    
    def register_osc_handler(self, ident: int,
                           callback: Callable[[str], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register OSC sequence handler."""
        self._osc_handlers[ident] = callback
        return Disposable(lambda: self._osc_handlers.pop(ident, None))
    
    def _make_handler_key(self, id: IFunctionIdentifier) -> str:
        """Make handler key from function identifier."""
        parts = []
        if id.prefix:
            parts.append(id.prefix)
        if id.intermediates:
            parts.append(id.intermediates)
        parts.append(id.final)
        return ''.join(parts)