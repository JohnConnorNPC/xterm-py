"""Browser terminal implementation."""

from typing import Optional, Dict, Any
import asyncio
import logging

from common.core_terminal import CoreTerminal
from common.types import ITerminalOptions, Event, IEvent


class Terminal(CoreTerminal):
    """
    Browser terminal implementation.
    Extends CoreTerminal with browser-specific functionality.
    """
    
    def __init__(self, options: Optional[ITerminalOptions] = None):
        """Initialize browser terminal."""
        super().__init__(options)
        
        # Additional browser events
        self._on_cursor_move = Event()
        self._on_key = Event()
        self._on_render = Event()
        self._on_selection_change = Event()
        self._on_title_change = Event()
        self._on_bell = Event()
        self._on_focus = Event()
        self._on_blur = Event()
        
        # Browser state
        self._is_focused = False
        self._has_selection = False
        self._selection_start: Optional[tuple] = None
        self._selection_end: Optional[tuple] = None
        
        # Title
        self._title = ""
        
        # Logger
        self._logger = logging.getLogger(__name__)
        
        # Connect input handler events
        self._setup_input_handler_events()
    
    def _setup_input_handler_events(self):
        """Setup input handler event connections."""
        if self._input_handler:
            self._input_handler.on_cursor_move.on(lambda: self._on_cursor_move.fire())
            self._input_handler.on_title_change.on(self._handle_title_change)
            self._input_handler.on_request_bell.on(lambda: self._on_bell.fire())
    
    @property
    def on_cursor_move(self) -> IEvent:
        """Event fired when cursor moves."""
        return self._on_cursor_move
    
    @property
    def on_key(self) -> IEvent:
        """Event fired on key press."""
        return self._on_key
    
    @property
    def on_render(self) -> IEvent:
        """Event fired on render."""
        return self._on_render
    
    @property
    def on_selection_change(self) -> IEvent:
        """Event fired when selection changes."""
        return self._on_selection_change
    
    @property
    def on_title_change(self) -> IEvent:
        """Event fired when title changes."""
        return self._on_title_change
    
    @property
    def on_bell(self) -> IEvent:
        """Event fired on bell."""
        return self._on_bell
    
    @property
    def on_focus(self) -> IEvent:
        """Event fired on focus."""
        return self._on_focus
    
    @property
    def on_blur(self) -> IEvent:
        """Event fired on blur."""
        return self._on_blur
    
    @property
    def title(self) -> str:
        """Get terminal title."""
        return self._title
    
    def _handle_title_change(self, title: str):
        """Handle title change from input handler."""
        self._title = title
        self._on_title_change.fire(title)
    
    def focus(self):
        """Focus terminal."""
        if not self._is_focused:
            self._is_focused = True
            self._on_focus.fire()
    
    def blur(self):
        """Blur terminal."""
        if self._is_focused:
            self._is_focused = False
            self._on_blur.fire()
    
    def has_selection(self) -> bool:
        """Check if terminal has selection."""
        return self._has_selection
    
    def select(self, start_col: int, start_row: int, end_col: int, end_row: int):
        """
        Select text in terminal.
        
        Args:
            start_col: Start column
            start_row: Start row
            end_col: End column
            end_row: End row
        """
        self._selection_start = (start_col, start_row)
        self._selection_end = (end_col, end_row)
        self._has_selection = True
        self._on_selection_change.fire()
    
    def get_selection(self) -> str:
        """Get selected text."""
        if not self._has_selection or not self._selection_start or not self._selection_end:
            return ""
        
        # Extract text from buffer
        buffer = self._buffer_service.buffer
        result = []
        
        start_col, start_row = self._selection_start
        end_col, end_row = self._selection_end
        
        # Ensure start is before end
        if start_row > end_row or (start_row == end_row and start_col > end_col):
            start_col, start_row, end_col, end_row = end_col, end_row, start_col, start_row
        
        # Extract text line by line
        for row in range(start_row, end_row + 1):
            line = buffer.lines.get(row + buffer.ybase)
            if line:
                if row == start_row and row == end_row:
                    # Single line selection
                    text = line.translate_to_string(True, start_col, end_col)
                elif row == start_row:
                    # First line
                    text = line.translate_to_string(True, start_col)
                elif row == end_row:
                    # Last line
                    text = line.translate_to_string(True, 0, end_col)
                else:
                    # Middle lines
                    text = line.translate_to_string(True)
                
                result.append(text)
        
        return '\n'.join(result)
    
    def clear_selection(self):
        """Clear selection."""
        if self._has_selection:
            self._has_selection = False
            self._selection_start = None
            self._selection_end = None
            self._on_selection_change.fire()
    
    def select_all(self):
        """Select all text."""
        buffer = self._buffer_service.buffer
        
        # Find first non-empty line
        first_line = 0
        for i in range(buffer.lines.length):
            line = buffer.lines.get(i)
            if line and line.get_trimmed_length() > 0:
                first_line = i
                break
        
        # Find last non-empty line
        last_line = buffer.lines.length - 1
        for i in range(buffer.lines.length - 1, -1, -1):
            line = buffer.lines.get(i)
            if line and line.get_trimmed_length() > 0:
                last_line = i
                break
        
        if last_line >= first_line:
            last_line_obj = buffer.lines.get(last_line)
            last_col = last_line_obj.get_trimmed_length() if last_line_obj else 0
            
            self.select(0, first_line - buffer.ybase, last_col, last_line - buffer.ybase)
    
    def refresh(self, start: int, end: int):
        """
        Refresh terminal rows.
        
        Args:
            start: Start row
            end: End row
        """
        # Fire render event
        self._on_render.fire({"start": start, "end": end})
    
    def clear(self):
        """Clear terminal buffer."""
        self._buffer_service.buffer.clear()
        self.refresh(0, self.rows - 1)