"""Core terminal implementation."""

import asyncio
from typing import Optional, Union, Callable, Dict, Any, List
from abc import ABC, abstractmethod
import logging

from common.types import (
    ITerminalOptions, IDisposable, Event, IEvent, Disposable,
    IAttributeData, IBuffer, IBufferSet, IFunctionIdentifier,
    IParams, WindowsOptionsReportType, IColorEvent
)
from common.services.buffer_service import BufferService
from common.services.options_service import OptionsService
from common.services.log_service import LogService
from common.services.core_service import CoreService
from common.services.charset_service import CharsetService
from common.services.unicode_service import UnicodeService
from common.services.core_mouse_service import CoreMouseService
from common.services.osc_link_service import OscLinkService
from common.services.instantiation_service import InstantiationService
from common.input_handler import InputHandler
from common.write_buffer import WriteBuffer


class CoreTerminal(ABC):
    """
    Abstract base class for terminal implementation.
    Provides core terminal functionality without browser dependencies.
    """
    
    def __init__(self, options: Optional[ITerminalOptions] = None):
        """Initialize core terminal with services."""
        # Initialize options
        if options is None:
            options = ITerminalOptions()
        
        # Services
        self._instantiation_service = InstantiationService()
        self.options_service = OptionsService(options)
        self._log_service = LogService(self.options_service)
        self._buffer_service = BufferService(self.options_service)
        self.core_service = CoreService(self._buffer_service, self._log_service, self.options_service)
        self._charset_service = CharsetService()
        self.unicode_service = UnicodeService()
        self.core_mouse_service = CoreMouseService(self._buffer_service, self.core_service)
        self._osc_link_service = OscLinkService()
        
        # Input handler
        self._input_handler: Optional[InputHandler] = None
        
        # Write buffer for managing writes
        self._write_buffer = WriteBuffer()
        
        # Events
        self._on_binary = Event()
        self._on_data = Event()
        self._on_line_feed = Event()
        self._on_resize = Event()
        self._on_write_parsed = Event()
        self._on_scroll = Event()
        
        # Windows mode handling
        self._windows_mode: Optional[Any] = None
        
        # Logger
        self._logger = logging.getLogger(__name__)
        
        # Setup terminal
        self._setup()
    
    @property
    def on_binary(self) -> IEvent:
        """Event fired when binary data is received."""
        return self._on_binary
    
    @property
    def on_data(self) -> IEvent:
        """Event fired when data is sent from terminal."""
        return self._on_data
    
    @property
    def on_line_feed(self) -> IEvent:
        """Event fired on line feed."""
        return self._on_line_feed
    
    @property
    def on_resize(self) -> IEvent:
        """Event fired when terminal is resized."""
        return self._on_resize
    
    @property
    def on_write_parsed(self) -> IEvent:
        """Event fired when write data has been parsed."""
        return self._on_write_parsed
    
    @property
    def on_scroll(self) -> IEvent:
        """Event fired when terminal scrolls."""
        return self._on_scroll
    
    @property
    def cols(self) -> int:
        """Get number of columns."""
        return self._buffer_service.cols
    
    @property
    def rows(self) -> int:
        """Get number of rows."""
        return self._buffer_service.rows
    
    @property
    def buffers(self) -> IBufferSet:
        """Get buffer set."""
        return self._buffer_service.buffers
    
    @property
    def options(self) -> ITerminalOptions:
        """Get terminal options."""
        return self.options_service.options
    
    def _setup(self):
        """Setup terminal."""
        # Create input handler
        self._input_handler = InputHandler(
            self._buffer_service,
            self._charset_service,
            self.core_service,
            self._log_service,
            self.options_service,
            self._osc_link_service,
            self.unicode_service,
            self.core_mouse_service
        )
        
        # Register for option changes
        self.options_service.on_option_change.on(self._handle_options_change)
        
        # Setup write buffer processing
        self._setup_write_processing()
        
        self._logger.info("Terminal setup complete")
    
    def _setup_write_processing(self):
        """Setup write buffer processing."""
        # Process writes asynchronously
        async def process_writes():
            while True:
                result = await self._write_buffer.get()
                if result is not None:
                    data, callback = result
                    await self._process_write_data(data)
                    if callback:
                        callback()
        
        # Start write processing task
        asyncio.create_task(process_writes())
    
    async def _process_write_data(self, data: Union[str, bytes]):
        """Process write data."""
        if self._input_handler:
            # Parse the data
            await self._input_handler.parse(data)
            
            # Fire write parsed event
            self._on_write_parsed.fire()
    
    def _handle_options_change(self, key: str):
        """Handle option changes."""
        if key == "windowsPty":
            self._handle_windows_pty_option_change()
    
    def _handle_windows_pty_option_change(self):
        """Handle Windows PTY option change."""
        # Enable/disable Windows-specific handling
        windows_pty = self.options_service.raw_options.get("windowsPty")
        if windows_pty:
            self._enable_windows_wrapping_heuristics()
        else:
            self._disable_windows_mode()
    
    def _enable_windows_wrapping_heuristics(self):
        """Enable Windows wrapping heuristics."""
        # TODO: Implement Windows-specific wrapping behavior
        self._logger.debug("Windows wrapping heuristics enabled")
    
    def _disable_windows_mode(self):
        """Disable Windows mode."""
        if self._windows_mode:
            self._windows_mode = None
            self._logger.debug("Windows mode disabled")
    
    def write(self, data: Union[str, bytes], callback: Optional[Callable[[], None]] = None):
        """
        Write data to the terminal.
        
        Args:
            data: String or bytes to write
            callback: Optional callback when write is complete
        """
        # Add to write buffer
        self._write_buffer.write(data, callback)
    
    def write_sync(self, data: Union[str, bytes], max_subsequent_calls: Optional[int] = None):
        """
        Write data synchronously (deprecated).
        
        Args:
            data: String or bytes to write
            max_subsequent_calls: Maximum subsequent calls
        """
        self._logger.warning("writeSync is deprecated, use write() instead")
        self.write(data)
    
    def input(self, data: str, was_user_input: bool = True):
        """
        Input data to terminal (from user).
        
        Args:
            data: Input string
            was_user_input: Whether this was user input
        """
        # Fire data event
        self._on_data.fire(data)
        
        # Process through core service if user input
        if was_user_input and self.core_service.decode_private_modes:
            # Handle any private mode decoding
            pass
    
    def resize(self, cols: int, rows: int):
        """
        Resize the terminal.
        
        Args:
            cols: New column count
            rows: New row count
        """
        if cols == self.cols and rows == self.rows:
            return
        
        # Resize buffer service
        self._buffer_service.resize(cols, rows)
        
        # Fire resize event
        self._on_resize.fire({"cols": cols, "rows": rows})
        
        self._logger.info(f"Terminal resized to {cols}x{rows}")
    
    def scroll(self, erase_attr: IAttributeData, is_wrapped: bool = False):
        """
        Scroll terminal down by 1 row.
        
        Args:
            erase_attr: Attributes for erased line
            is_wrapped: Whether line is wrapped
        """
        buffer = self._buffer_service.buffer
        
        # Scroll the buffer
        new_line = buffer.get_blank_line(erase_attr, is_wrapped)
        buffer.lines.push(new_line)
        buffer.ybase += 1
        
        # Fire scroll event
        self._on_scroll.fire(1)
    
    def scroll_lines(self, disp: int, suppress_scroll_event: bool = False):
        """
        Scroll by specified number of lines.
        
        Args:
            disp: Number of lines to scroll (negative scrolls up)
            suppress_scroll_event: Whether to suppress scroll event
        """
        buffer = self._buffer_service.buffer
        
        # Update display position
        buffer.ydisp += disp
        
        # Clamp to valid range
        buffer.ydisp = max(0, min(buffer.ydisp, buffer.ybase))
        
        if not suppress_scroll_event:
            self._on_scroll.fire(disp)
    
    def scroll_pages(self, page_count: int):
        """
        Scroll by pages.
        
        Args:
            page_count: Number of pages to scroll
        """
        self.scroll_lines(page_count * self.rows)
    
    def scroll_to_top(self):
        """Scroll to top of buffer."""
        buffer = self._buffer_service.buffer
        buffer.ydisp = 0
        self._on_scroll.fire(-buffer.ybase)
    
    def scroll_to_bottom(self):
        """Scroll to bottom of buffer."""
        buffer = self._buffer_service.buffer
        old_ydisp = buffer.ydisp
        buffer.ydisp = buffer.ybase
        
        if old_ydisp != buffer.ydisp:
            self._on_scroll.fire(buffer.ydisp - old_ydisp)
    
    def scroll_to_line(self, line: int):
        """
        Scroll to specific line.
        
        Args:
            line: Line number to scroll to
        """
        buffer = self._buffer_service.buffer
        old_ydisp = buffer.ydisp
        buffer.ydisp = max(0, min(line, buffer.ybase))
        
        if old_ydisp != buffer.ydisp:
            self._on_scroll.fire(buffer.ydisp - old_ydisp)
    
    def reset(self):
        """Reset terminal to initial state."""
        # Reset options
        self.options_service.reset()
        
        # Reset buffer service
        self._buffer_service.reset()
        
        # Reset core service  
        self.core_service.reset()
        
        # Reset charset service
        self._charset_service.reset()
        
        # Reset input handler
        if self._input_handler:
            self._input_handler.reset()
        
        # Clear write buffer
        self._write_buffer.clear()
        
        self._logger.info("Terminal reset")
    
    def register_esc_handler(self, id: IFunctionIdentifier, 
                           callback: Callable[[], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register ESC sequence handler."""
        if self._input_handler:
            return self._input_handler.register_esc_handler(id, callback)
        return Disposable(lambda: None)
    
    def register_dcs_handler(self, id: IFunctionIdentifier,
                           callback: Callable[[str, IParams], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register DCS sequence handler."""
        if self._input_handler:
            return self._input_handler.register_dcs_handler(id, callback)
        return Disposable(lambda: None)
    
    def register_csi_handler(self, id: IFunctionIdentifier,
                           callback: Callable[[IParams], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register CSI sequence handler."""
        if self._input_handler:
            return self._input_handler.register_csi_handler(id, callback)
        return Disposable(lambda: None)
    
    def register_osc_handler(self, ident: int,
                           callback: Callable[[str], Union[bool, asyncio.Future]]) -> IDisposable:
        """Register OSC sequence handler."""
        if self._input_handler:
            return self._input_handler.register_osc_handler(ident, callback)
        return Disposable(lambda: None)