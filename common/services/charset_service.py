"""Character set service."""

from typing import Dict, Optional
from enum import IntEnum


class CharsetIndex(IntEnum):
    """Charset indices."""
    DEFAULT = 0
    G0 = 0
    G1 = 1
    G2 = 2
    G3 = 3


class Charset:
    """Character set mappings."""
    
    # Default charset (ASCII)
    DEFAULT: Dict[int, str] = {}
    
    # DEC Special Graphics
    DEC_SPECIAL_GRAPHICS: Dict[int, str] = {
        0x60: '◆',  # Diamond
        0x61: '▒',  # Checkerboard
        0x62: '␉',  # HT
        0x63: '␌',  # FF
        0x64: '␍',  # CR
        0x65: '␊',  # LF
        0x66: '°',  # Degree
        0x67: '±',  # Plus/minus
        0x68: '␤',  # NL
        0x69: '␋',  # VT
        0x6a: '┘',  # Lower right corner
        0x6b: '┐',  # Upper right corner
        0x6c: '┌',  # Upper left corner
        0x6d: '└',  # Lower left corner
        0x6e: '┼',  # Crossing lines
        0x6f: '⎺',  # Scan line 1
        0x70: '⎻',  # Scan line 3
        0x71: '─',  # Horizontal line
        0x72: '⎼',  # Scan line 5
        0x73: '⎽',  # Scan line 7
        0x74: '├',  # T pointing right
        0x75: '┤',  # T pointing left
        0x76: '┴',  # T pointing up
        0x77: '┬',  # T pointing down
        0x78: '│',  # Vertical line
        0x79: '≤',  # Less than or equal
        0x7a: '≥',  # Greater than or equal
        0x7b: 'π',  # Pi
        0x7c: '≠',  # Not equal
        0x7d: '£',  # UK pound
        0x7e: '·',  # Centered dot
    }
    
    # UK charset
    UK: Dict[int, str] = {
        0x23: '£'  # Pound sign instead of #
    }


class CharsetService:
    """
    Service for managing character sets.
    Handles G0-G3 character set designations and shifts.
    """
    
    def __init__(self):
        """Initialize charset service."""
        self.reset()
    
    def reset(self):
        """Reset charset state."""
        # Character sets G0-G3
        self.charsets: list[Optional[Dict[int, str]]] = [
            None,  # G0 - defaults to ASCII
            None,  # G1
            None,  # G2  
            None   # G3
        ]
        
        # Active charset
        self.active_charset: Optional[int] = None
        
        # Saved charset state
        self.saved_charsets = [None, None, None, None]
        self.saved_active_charset: Optional[int] = None
    
    def set_gcharset(self, g: int, charset: Optional[str]):
        """
        Set character set for G0-G3.
        
        Args:
            g: Charset index (0-3)
            charset: Charset identifier or None for default
        """
        if 0 <= g <= 3:
            if charset == '0':  # DEC Special Graphics
                self.charsets[g] = Charset.DEC_SPECIAL_GRAPHICS
            elif charset == 'A':  # UK
                self.charsets[g] = Charset.UK
            elif charset == 'B' or charset is None:  # US ASCII (default)
                self.charsets[g] = Charset.DEFAULT
            else:
                # Unknown charset, use default
                self.charsets[g] = Charset.DEFAULT
    
    def activate_charset(self, n: Optional[int]):
        """
        Activate charset.
        
        Args:
            n: Charset index (0-3) or None to deactivate
        """
        self.active_charset = n
    
    def save_charsets(self):
        """Save current charset state."""
        self.saved_charsets = self.charsets.copy()
        self.saved_active_charset = self.active_charset
    
    def restore_charsets(self):
        """Restore saved charset state."""
        if self.saved_charsets:
            self.charsets = self.saved_charsets.copy()
            self.active_charset = self.saved_active_charset
    
    def translate(self, char_code: int) -> int:
        """
        Translate character code through active charset.
        
        Args:
            char_code: Original character code
            
        Returns:
            Translated character code
        """
        # Only translate printable ASCII range
        if char_code < 0x20 or char_code > 0x7e:
            return char_code
        
        # Check if we have an active charset
        if self.active_charset is not None and 0 <= self.active_charset <= 3:
            charset = self.charsets[self.active_charset]
            if charset and char_code in charset:
                # Return Unicode codepoint for mapped character
                mapped = charset[char_code]
                if mapped:
                    return ord(mapped)
        
        return char_code