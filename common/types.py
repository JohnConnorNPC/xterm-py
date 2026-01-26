"""Common type definitions for xterm-py."""

from typing import Dict, List, Optional, Tuple, Union, Callable, Any, Protocol
from dataclasses import dataclass
from enum import Enum, IntEnum
import asyncio
from pyee import EventEmitter


class IDisposable(Protocol):
    """Interface for disposable resources."""
    def dispose(self) -> None:
        """Dispose of the resource."""
        ...


class Disposable:
    """Basic disposable implementation."""
    def __init__(self, dispose_fn: Callable[[], None]):
        self._dispose_fn = dispose_fn
        self._disposed = False
    
    def dispose(self) -> None:
        if not self._disposed:
            self._disposed = True
            self._dispose_fn()


class IEvent(Protocol):
    """Event interface."""
    def on(self, listener: Callable) -> IDisposable:
        """Subscribe to event."""
        ...


class Event(EventEmitter):
    """Event implementation using pyee."""
    def __init__(self):
        super().__init__()
        self._event_name = "event"
    
    def fire(self, *args, **kwargs):
        """Fire the event."""
        self.emit(self._event_name, *args, **kwargs)
    
    def on(self, listener: Callable) -> IDisposable:
        """Subscribe to event."""
        self.add_listener(self._event_name, listener)
        return Disposable(lambda: self.remove_listener(self._event_name, listener))


@dataclass
class ITerminalOptions:
    """Terminal options."""
    cols: int = 80
    rows: int = 24
    cursorBlink: bool = False
    cursorStyle: str = 'block'
    cursorWidth: int = 1
    bellSound: Optional[str] = None
    bellStyle: str = 'none'
    drawBoldTextInBrightColors: bool = True
    fastScrollModifier: str = 'alt'
    fastScrollSensitivity: int = 5
    fontFamily: str = 'courier-new, courier, monospace'
    fontSize: int = 15
    fontWeight: str = 'normal'
    fontWeightBold: str = 'bold'
    lineHeight: float = 1.0
    letterSpacing: int = 0
    logLevel: str = 'info'
    scrollback: int = 1000
    scrollSensitivity: int = 1
    screenReaderMode: bool = False
    smoothScrollDuration: int = 0
    macOptionIsMeta: bool = False
    macOptionClickForcesSelection: bool = False
    minimumContrastRatio: float = 1.0
    disableStdin: bool = False
    allowProposedApi: bool = False
    allowTransparency: bool = False
    tabStopWidth: int = 8
    theme: Optional[Dict[str, str]] = None
    rightClickSelectsWord: bool = False
    windowOptions: Optional[Dict[str, Any]] = None
    windowsPty: Optional[Dict[str, Any]] = None
    wordSeparator: str = ' ()[]{}\'"'
    overviewRulerWidth: Optional[int] = None
    ignoreBracketedPasteMode: bool = False


@dataclass 
class IBufferRange:
    """Buffer range."""
    start: Tuple[int, int]  # (x, y)
    end: Tuple[int, int]    # (x, y)


class LogLevel(IntEnum):
    """Log levels."""
    DEBUG = 0
    INFO = 1
    WARN = 2
    ERROR = 3
    OFF = 4


@dataclass
class IColorEvent:
    """Color event data."""
    index: int
    color: str


class WindowsOptionsReportType(IntEnum):
    """Windows options report types."""
    GET_WIN_SIZE_PIXELS = 0
    GET_CELL_SIZE_PIXELS = 1


@dataclass
class IParams:
    """CSI/DCS parameters."""
    params: List[int]
    sub_params: List[List[int]]
    
    def __init__(self):
        self.params = []
        self.sub_params = []
    
    @property
    def length(self) -> int:
        return len(self.params)
    
    def has_sub_params(self, index: int) -> bool:
        return index < len(self.sub_params) and len(self.sub_params[index]) > 0
    
    def get_sub_params(self, index: int) -> Optional[List[int]]:
        if index < len(self.sub_params):
            return self.sub_params[index]
        return None


@dataclass
class IFunctionIdentifier:
    """Function identifier for escape sequences."""
    prefix: Optional[str] = None
    intermediates: Optional[str] = None 
    final: str = ""
    
    def __hash__(self):
        return hash((self.prefix, self.intermediates, self.final))


class IAttributeData:
    """Character attribute data."""
    fg: int = 0
    bg: int = 0
    extended: Optional[Any] = None
    
    def __init__(self):
        self.fg = 0
        self.bg = 0
        self.extended = None
    
    def clone(self) -> 'IAttributeData':
        """Clone attribute data."""
        new_attr = IAttributeData()
        new_attr.fg = self.fg
        new_attr.bg = self.bg
        new_attr.extended = self.extended
        return new_attr
    
    def is_inverse(self) -> bool:
        """Check if inverse video."""
        return bool(self.fg & 0x40000000)
    
    def is_bold(self) -> bool:
        """Check if bold."""
        return bool(self.fg & 0x8000000)
    
    def is_underline(self) -> bool:
        """Check if underline."""
        return bool(self.fg & 0x10000000)
    
    def is_blink(self) -> bool:
        """Check if blink."""
        return bool(self.fg & 0x20000000)
    
    def is_invisible(self) -> bool:
        """Check if invisible."""
        return bool(self.fg & 0x80000000)
    
    def is_italic(self) -> bool:
        """Check if italic."""
        return bool(self.bg & 0x4000000)
    
    def is_dim(self) -> bool:
        """Check if dim."""
        return bool(self.bg & 0x8000000)
    
    def is_strikethrough(self) -> bool:
        """Check if strikethrough."""
        return bool(self.bg & 0x10000000)


class ICellData:
    """Cell data interface."""
    content: int = 0
    fg: int = 0
    bg: int = 0
    extended: Optional[Any] = None
    
    def get_width(self) -> int:
        """Get character width."""
        return self.content >> 22
    
    def get_chars(self) -> str:
        """Get character(s)."""
        if self.content & 0x3FFFFF:
            return chr(self.content & 0x3FFFFF)
        return ""
    
    def get_code(self) -> int:
        """Get character code."""
        return self.content & 0x3FFFFF
    
    def set_from_char_data(self, value: List[Union[int, str, None]]):
        """Set from char data array."""
        # [char, width, fg, bg]
        pass
    
    def get_as_char_data(self) -> List[Union[int, str, None]]:
        """Get as char data array."""
        return [self.get_chars(), self.get_width(), self.fg, self.bg]


class IBufferLine:
    """Buffer line interface."""
    def __init__(self, cols: int, fill_cell_data: Optional[ICellData] = None, is_wrapped: bool = False):
        self.length = 0
        self.is_wrapped = is_wrapped
    
    def get(self, index: int) -> ICellData:
        """Get cell at index."""
        raise NotImplementedError
    
    def set(self, index: int, value: ICellData):
        """Set cell at index."""
        raise NotImplementedError
    
    def load_cell(self, index: int, cell: ICellData) -> ICellData:
        """Load cell data into provided cell."""
        raise NotImplementedError
    
    def set_cell(self, index: int, cell: ICellData):
        """Set cell from cell data."""
        raise NotImplementedError
    
    def get_cell(self, index: int) -> Optional[ICellData]:
        """Get cell (may return None)."""
        raise NotImplementedError
    
    def clear_cell(self, index: int):
        """Clear cell at index."""
        raise NotImplementedError
    
    def translate_to_string(self, trim_right: bool = False, start_col: int = 0, 
                          end_col: Optional[int] = None) -> str:
        """Translate line to string."""
        raise NotImplementedError
    
    def add_codepoint_to_cell(self, index: int, codepoint: int):
        """Add codepoint to cell."""
        raise NotImplementedError
    
    def insert_cells(self, pos: int, n: int, fill_cell_data: ICellData, 
                    erase_attr: Optional[IAttributeData] = None):
        """Insert cells."""
        raise NotImplementedError
    
    def delete_cells(self, pos: int, n: int, fill_cell_data: ICellData,
                    erase_attr: Optional[IAttributeData] = None):
        """Delete cells."""
        raise NotImplementedError
    
    def replace_cells(self, start: int, end: int, fill_cell_data: ICellData,
                     erase_attr: Optional[IAttributeData] = None):
        """Replace cells."""
        raise NotImplementedError
    
    def resize(self, cols: int, fill_cell_data: ICellData):
        """Resize line."""
        raise NotImplementedError
    
    def fill(self, fill_cell_data: ICellData, erase_attr: Optional[IAttributeData] = None):
        """Fill line."""
        raise NotImplementedError
    
    def copy_from(self, line: 'IBufferLine'):
        """Copy from another line."""
        raise NotImplementedError
    
    def clone(self) -> 'IBufferLine':
        """Clone line."""
        raise NotImplementedError
    
    def get_trimmed_length(self) -> int:
        """Get trimmed length."""
        raise NotImplementedError
    
    def translate_to_string_2(self, trim_right: bool = False, start_col: int = 0,
                             end_col: Optional[int] = None) -> str:
        """Alternative translate method."""
        return self.translate_to_string(trim_right, start_col, end_col)


class ICharset:
    """Character set interface."""
    pass


class IBuffer:
    """Buffer interface."""
    lines: Any  # CircularList[IBufferLine]
    ydisp: int
    ybase: int  
    y: int
    x: int
    scroll_bottom: int
    scroll_top: int
    tabs: Dict[int, bool]
    saved_y: int
    saved_x: int
    saved_cur_attr_data: IAttributeData
    saved_charset: Optional[ICharset]
    markers: List[Any]  # List[Marker]


class IBufferSet:
    """Buffer set interface."""
    normal: IBuffer
    alt: IBuffer
    active: IBuffer


class IBrowser:
    """Browser detection interface."""
    is_node: bool = False
    is_mac: bool = False
    is_ios: bool = False
    is_windows: bool = False
    is_linux: bool = False
    is_firefox: bool = False
    is_webkit: bool = False


class ILinkifier:
    """Linkifier interface."""
    pass


class ILinkifier2(ILinkifier):
    """Extended linkifier interface."""
    pass


class IViewport:
    """Viewport interface."""
    pass


class ICompositionHelper:
    """Composition helper interface."""
    pass


class IRenderer:
    """Renderer interface."""
    pass


class SelectionModel:
    """Selection model."""
    pass


class IMarker:
    """Marker interface."""
    line: int
    id: int
    is_disposed: bool
    
    def dispose(self):
        """Dispose marker."""
        pass
    
    def on_dispose(self, listener: Callable) -> IDisposable:
        """Listen for disposal."""
        pass


class IDecoration:
    """Decoration interface."""
    pass


class IDecorationOptions:
    """Decoration options."""
    pass


class ILinkProvider:
    """Link provider interface."""
    pass


class CharacterJoinerHandler:
    """Character joiner handler type."""
    pass


class CustomKeyEventHandler:
    """Custom key event handler type."""
    pass


class CustomWheelEventHandler:
    """Custom wheel event handler type."""
    pass


class ITerminal(Protocol):
    """Terminal interface."""
    element: Optional[Any]
    textarea: Optional[Any]
    rows: int
    cols: int
    
    def write(self, data: Union[str, bytes], callback: Optional[Callable] = None):
        """Write data to terminal."""
        ...
    
    def resize(self, cols: int, rows: int):
        """Resize terminal."""
        ...
    
    def refresh(self, start: int, end: int):
        """Refresh terminal."""
        ...


class IModes:
    """Terminal modes."""
    application_cursor_keys: bool = False
    application_keypad: bool = False
    bracketed_paste_mode: bool = False
    insert_mode: bool = False
    mouse_tracking: bool = False
    origin_mode: bool = False
    reverse_wraparound_mode: bool = False
    send_focus: bool = False
    wraparound_mode: bool = True


class ILocalizableStrings:
    """Localizable strings."""
    pass