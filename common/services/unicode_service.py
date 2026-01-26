"""Unicode handling service."""

import unicodedata
from typing import Optional, Tuple
from enum import IntEnum


class UnicodeVersion(IntEnum):
    """Supported Unicode versions."""
    V6 = 6
    V11 = 11
    V14 = 14
    V15 = 15


class UnicodeService:
    """
    Service for Unicode character handling.
    Manages character widths, combining characters, etc.
    """
    
    def __init__(self):
        """Initialize Unicode service."""
        self._version = UnicodeVersion.V15
        self._wcwidth_cache: dict[int, int] = {}
    
    @property
    def version(self) -> UnicodeVersion:
        """Get active Unicode version."""
        return self._version
    
    @version.setter
    def version(self, value: UnicodeVersion):
        """Set Unicode version."""
        self._version = value
        # Clear cache when version changes
        self._wcwidth_cache.clear()
    
    def wcwidth(self, char_code: int) -> int:
        """
        Get display width of character.
        
        Args:
            char_code: Unicode code point
            
        Returns:
            Width (0, 1, or 2)
        """
        # Check cache first
        if char_code in self._wcwidth_cache:
            return self._wcwidth_cache[char_code]
        
        # Calculate width
        width = self._calculate_width(char_code)
        
        # Cache result
        self._wcwidth_cache[char_code] = width
        
        return width
    
    def _calculate_width(self, char_code: int) -> int:
        """
        Calculate character width.
        
        Args:
            char_code: Unicode code point
            
        Returns:
            Width (0, 1, or 2)
        """
        # Control characters
        if char_code < 0x20 or (0x7F <= char_code <= 0x9F):
            return 0
        
        # Basic ASCII
        if char_code < 0x7F:
            return 1
        
        try:
            # Get character
            char = chr(char_code)
            
            # Check East Asian width
            ea_width = unicodedata.east_asian_width(char)
            
            # Wide or Fullwidth
            if ea_width in ('W', 'F'):
                return 2
            
            # Zero-width (combining marks, etc)
            category = unicodedata.category(char)
            if category in ('Mn', 'Me', 'Cf'):
                return 0
            
            # Default to narrow
            return 1
            
        except ValueError:
            # Invalid code point
            return 1
    
    def is_combining(self, char_code: int) -> bool:
        """
        Check if character is a combining character.
        
        Args:
            char_code: Unicode code point
            
        Returns:
            True if combining character
        """
        try:
            char = chr(char_code)
            category = unicodedata.category(char)
            # Mn = Nonspacing Mark, Me = Enclosing Mark
            return category in ('Mn', 'Me')
        except ValueError:
            return False
    
    def is_wide(self, char_code: int) -> bool:
        """
        Check if character is wide (2 cells).
        
        Args:
            char_code: Unicode code point
            
        Returns:
            True if wide character
        """
        return self.wcwidth(char_code) == 2
    
    def is_narrow(self, char_code: int) -> bool:
        """
        Check if character is narrow (1 cell).
        
        Args:
            char_code: Unicode code point
            
        Returns:
            True if narrow character
        """
        return self.wcwidth(char_code) == 1
    
    def get_string_cell_width(self, s: str) -> int:
        """
        Get total cell width of string.
        
        Args:
            s: String to measure
            
        Returns:
            Total cell width
        """
        width = 0
        for char in s:
            width += self.wcwidth(ord(char))
        return width
    
    def handle_char(self, char_code: int) -> Tuple[int, int]:
        """
        Handle character for terminal display.
        
        Args:
            char_code: Unicode code point
            
        Returns:
            Tuple of (char_code, width)
        """
        width = self.wcwidth(char_code)
        
        # Ensure minimum width of 1 for visible characters
        if width == 0 and char_code >= 0x20:
            width = 1
        
        return (char_code, width)