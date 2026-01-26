"""Cell data implementation."""

from typing import Optional, Union, List
from common.types import ICellData, IAttributeData


class CellData(ICellData):
    """
    Represents a single cell in the terminal buffer.
    Stores character, width, and attributes.
    """
    
    # Bit layout for content:
    # 0-21: Unicode codepoint (22 bits)
    # 22-23: Width (2 bits)
    # 24-31: Unused
    
    CODEPOINT_MASK = 0x3FFFFF  # 22 bits
    WIDTH_MASK = 0xC00000      # 2 bits at position 22
    WIDTH_SHIFT = 22
    
    def __init__(self):
        """Initialize cell data."""
        self.content = 0  # Character + width
        self.fg = 0       # Foreground color/attributes
        self.bg = 0       # Background color/attributes
        self.extended = None  # Extended attributes
    
    def get_width(self) -> int:
        """Get character width (0-3)."""
        return (self.content & self.WIDTH_MASK) >> self.WIDTH_SHIFT
    
    def get_chars(self) -> str:
        """Get character string."""
        code = self.content & self.CODEPOINT_MASK
        if code == 0:
            return ""
        try:
            return chr(code)
        except ValueError:
            return ""
    
    def get_code(self) -> int:
        """Get character code."""
        return self.content & self.CODEPOINT_MASK
    
    def set_from_char_data(self, value: List[Union[int, str, None]]):
        """
        Set from char data array.
        
        Args:
            value: [char, width, fg, bg]
        """
        if len(value) >= 2:
            # Set character
            char = value[0]
            if isinstance(char, str) and char:
                code = ord(char[0])
            elif isinstance(char, int):
                code = char
            else:
                code = 0
            
            # Set width
            width = value[1] if value[1] is not None else 1
            if isinstance(width, int):
                width = max(0, min(3, width))
            else:
                width = 1
            
            self.content = (code & self.CODEPOINT_MASK) | ((width << self.WIDTH_SHIFT) & self.WIDTH_MASK)
        
        if len(value) >= 3 and value[2] is not None:
            self.fg = int(value[2])
        
        if len(value) >= 4 and value[3] is not None:
            self.bg = int(value[3])
    
    def get_as_char_data(self) -> List[Union[int, str, None]]:
        """Get as char data array."""
        return [
            self.get_chars(),
            self.get_width(),
            self.fg,
            self.bg
        ]
    
    def is_combined(self) -> int:
        """Get combined state (0 if not combined)."""
        # TODO: Implement combined character support
        return 0
    
    def get_combined_data(self) -> str:
        """Get combined character data."""
        # TODO: Implement combined character support
        return ""
    
    def set_combined_data(self, value: str):
        """Set combined character data."""
        # TODO: Implement combined character support
        pass
    
    def clone(self) -> 'CellData':
        """Clone cell data."""
        cell = CellData()
        cell.content = self.content
        cell.fg = self.fg
        cell.bg = self.bg
        cell.extended = self.extended
        return cell


class NullCellData(CellData):
    """Null cell data (empty cell)."""
    
    def __init__(self, fg: int = 0, bg: int = 0):
        """Initialize null cell."""
        super().__init__()
        self.content = 0  # NULL character, width 1
        self.fg = fg
        self.bg = bg


class WhitespaceCellData(CellData):
    """Whitespace cell data."""
    
    def __init__(self, fg: int = 0, bg: int = 0):
        """Initialize whitespace cell."""
        super().__init__()
        # Space character (32), width 1
        self.content = 32 | (1 << self.WIDTH_SHIFT)
        self.fg = fg
        self.bg = bg