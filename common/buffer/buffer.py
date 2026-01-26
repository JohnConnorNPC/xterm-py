"""Terminal buffer implementation."""

from typing import Dict, Optional, List, Tuple, Any
import logging
from common.types import IBuffer, IBufferLine, IAttributeData, ICellData, ICharset
from common.buffer.circular_list import CircularList
from common.buffer.buffer_line import BufferLine
from common.buffer.cell_data import NullCellData, WhitespaceCellData
from common.services.options_service import OptionsService


class Marker:
    """Buffer marker."""
    
    def __init__(self, line: int):
        """Initialize marker."""
        self.line = line
        self.id = id(self)
        self.is_disposed = False
        self._on_dispose_callbacks = []
    
    def dispose(self):
        """Dispose marker."""
        if not self.is_disposed:
            self.is_disposed = True
            for callback in self._on_dispose_callbacks:
                callback()
            self._on_dispose_callbacks.clear()
    
    def on_dispose(self, callback):
        """Register dispose callback."""
        self._on_dispose_callbacks.append(callback)


class Buffer(IBuffer):
    """
    Terminal buffer containing lines of text.
    Manages scrollback, cursor position, and markers.
    """
    
    def __init__(self, has_scrollback: bool, options_service: OptionsService, 
                 buffer_service: Any):
        """
        Initialize buffer.
        
        Args:
            has_scrollback: Whether buffer has scrollback
            options_service: Options service
            buffer_service: Buffer service
        """
        self._has_scrollback = has_scrollback
        self._options_service = options_service
        self._buffer_service = buffer_service
        
        # Get dimensions
        self._cols = buffer_service.cols
        self._rows = buffer_service.rows
        
        # Initialize buffer properties
        self.lines: CircularList[IBufferLine] = CircularList(
            self._get_correct_buffer_length(self._rows),
            self._blank_line_factory
        )
        self.ydisp = 0  # Display position
        self.ybase = 0  # Base position (scrollback)
        self.y = 0      # Cursor Y
        self.x = 0      # Cursor X
        self.scroll_bottom = self._rows - 1
        self.scroll_top = 0
        self.tabs: Dict[int, bool] = {}
        self.saved_y = 0
        self.saved_x = 0
        self.saved_cur_attr_data = IAttributeData()
        self.saved_charset: Optional[ICharset] = None
        self.markers: List[Marker] = []
        
        # Cell templates
        self._null_cell = NullCellData()
        self._whitespace_cell = WhitespaceCellData()
        self._is_clearing = False
        
        # Logger
        self._logger = logging.getLogger(__name__)
        
        # Initialize buffer
        self._setup()
    
    def _setup(self):
        """Setup buffer."""
        # Fill with blank lines
        self.fill_viewport_rows()
        
        # Setup default tab stops
        self.setup_tab_stops()
    
    def _blank_line_factory(self) -> IBufferLine:
        """Factory for creating blank lines."""
        return BufferLine(self._cols, self._null_cell)
    
    @property
    def has_scrollback(self) -> bool:
        """Check if buffer has scrollback."""
        return self._has_scrollback and self.ybase > 0
    
    @property
    def is_cursor_in_viewport(self) -> bool:
        """Check if cursor is in viewport."""
        return self.y >= self.ydisp and self.y < self.ydisp + self._rows
    
    def _get_correct_buffer_length(self, rows: int) -> int:
        """Get correct buffer length based on scrollback."""
        if not self._has_scrollback:
            return rows
        
        scrollback = self._options_service.get_option("scrollback") or 1000
        return rows + scrollback
    
    def get_null_cell(self, attr: Optional[IAttributeData] = None) -> ICellData:
        """Get null cell with optional attributes."""
        if attr:
            cell = NullCellData(attr.fg, attr.bg)
            cell.extended = attr.extended
            return cell
        return self._null_cell
    
    def get_whitespace_cell(self, attr: Optional[IAttributeData] = None) -> ICellData:
        """Get whitespace cell with optional attributes."""
        if attr:
            cell = WhitespaceCellData(attr.fg, attr.bg)
            cell.extended = attr.extended
            return cell
        return self._whitespace_cell
    
    def get_blank_line(self, attr: IAttributeData, is_wrapped: bool = False) -> IBufferLine:
        """Get blank line with attributes."""
        return BufferLine(self._cols, self.get_whitespace_cell(attr), is_wrapped)
    
    def fill_viewport_rows(self, fill_attr: Optional[IAttributeData] = None):
        """Fill viewport with blank lines."""
        if self.lines.length == 0:
            if not fill_attr:
                fill_attr = IAttributeData()
            
            for _ in range(self._rows):
                self.lines.push(self.get_blank_line(fill_attr))
    
    def clear(self):
        """Clear buffer."""
        self._is_clearing = True
        
        # Reset positions
        self.ydisp = 0
        self.ybase = 0
        
        # Clear lines
        self.lines.clear()
        self.lines = CircularList(
            self._get_correct_buffer_length(self._rows),
            self._blank_line_factory
        )
        
        # Fill with blank lines
        self.fill_viewport_rows()
        
        # Reset cursor
        self.y = 0
        self.x = 0
        
        # Clear markers
        self.clear_all_markers()
        
        self._is_clearing = False
    
    def resize(self, new_cols: int, new_rows: int):
        """Resize buffer."""
        # Get null cell for filling
        null_cell = self.get_null_cell()
        
        # Don't resize if clearing
        if self._is_clearing:
            return
        
        # Handle column resize
        if new_cols != self._cols:
            # Resize all lines
            for i in range(self.lines.length):
                line = self.lines.get(i)
                if line:
                    line.resize(new_cols, null_cell)
            
            # Update tab stops
            if new_cols > self._cols:
                for i in range(self._cols, new_cols):
                    if i % 8 == 0:
                        self.tabs[i] = True
        
        # Handle row resize
        if new_rows > self._rows:
            # Add new rows
            for _ in range(new_rows - self._rows):
                self.lines.push(self.get_blank_line(IAttributeData()))
        elif new_rows < self._rows:
            # Remove rows
            # TODO: Implement proper reflow logic
            pass
        
        # Update dimensions
        self._cols = new_cols
        self._rows = new_rows
        
        # Update scroll region
        self.scroll_bottom = new_rows - 1
        
        # Ensure cursor is in bounds
        self.x = min(self.x, new_cols - 1)
        self.y = min(self.y, new_rows - 1)
    
    def translate_buffer_line_to_string(self, line_index: int, trim_right: bool,
                                      start_col: int = 0, end_col: Optional[int] = None) -> str:
        """Translate buffer line to string."""
        line = self.lines.get(line_index)
        if line:
            return line.translate_to_string(trim_right, start_col, end_col)
        return ""
    
    def get_wrapped_range_for_line(self, y: int) -> Dict[str, int]:
        """Get wrapped range for line."""
        first = y
        last = y
        
        # Find first line of wrapped sequence
        while first > 0 and self.lines.get(first - 1) and self.lines.get(first - 1).is_wrapped:
            first -= 1
        
        # Find last line of wrapped sequence
        while last < self.lines.length - 1 and self.lines.get(last) and self.lines.get(last).is_wrapped:
            last += 1
        
        return {"first": first, "last": last}
    
    def setup_tab_stops(self, i: Optional[int] = None):
        """Setup tab stops every 8 columns."""
        if i is not None:
            self.tabs[i] = True
        else:
            self.tabs = {}
            for col in range(0, self._cols, 8):
                self.tabs[col] = True
    
    def prev_stop(self, x: Optional[int] = None) -> int:
        """Get previous tab stop."""
        if x is None:
            x = self.x
        
        while x > 0:
            x -= 1
            if self.tabs.get(x, False):
                return x
        
        return 0
    
    def next_stop(self, x: Optional[int] = None) -> int:
        """Get next tab stop."""
        if x is None:
            x = self.x
        
        while x < self._cols - 1:
            x += 1
            if self.tabs.get(x, False):
                return x
        
        return self._cols - 1
    
    def clear_markers(self, y: int):
        """Clear markers on specific line."""
        self.markers = [m for m in self.markers if m.line != y]
    
    def clear_all_markers(self):
        """Clear all markers."""
        for marker in self.markers:
            marker.dispose()
        self.markers.clear()
    
    def add_marker(self, y: int) -> Marker:
        """Add marker at line."""
        marker = Marker(y)
        self.markers.append(marker)
        marker.on_dispose(lambda: self._remove_marker(marker))
        return marker
    
    def _remove_marker(self, marker: Marker):
        """Remove marker from list."""
        try:
            self.markers.remove(marker)
        except ValueError:
            pass