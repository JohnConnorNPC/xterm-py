"""Buffer line implementation."""

from typing import Optional, List
import array
from common.types import IBufferLine, ICellData, IAttributeData
from common.buffer.cell_data import CellData, NullCellData


class BufferLine(IBufferLine):
    """
    Represents a single line in the terminal buffer.
    Stores an array of cells.
    """
    
    def __init__(self, cols: int, fill_cell_data: Optional[ICellData] = None, is_wrapped: bool = False):
        """
        Initialize buffer line.
        
        Args:
            cols: Number of columns
            fill_cell_data: Cell data to fill with
            is_wrapped: Whether line is wrapped
        """
        self._cols = cols
        self.is_wrapped = is_wrapped
        self.length = 0
        
        # Store cells as list of CellData objects
        self._cells: List[CellData] = []
        
        # Initialize cells
        if fill_cell_data is None:
            fill_cell_data = NullCellData()
        
        for _ in range(cols):
            self._cells.append(fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData())
    
    def get(self, index: int) -> ICellData:
        """Get cell at index."""
        if 0 <= index < len(self._cells):
            return self._cells[index]
        return NullCellData()
    
    def set(self, index: int, value: ICellData):
        """Set cell at index."""
        if 0 <= index < len(self._cells):
            self._cells[index] = value.clone() if hasattr(value, 'clone') else value
            # Update length
            if index >= self.length:
                self.length = index + 1
    
    def load_cell(self, index: int, cell: ICellData) -> ICellData:
        """Load cell data into provided cell."""
        if 0 <= index < len(self._cells):
            source = self._cells[index]
            cell.content = source.content
            cell.fg = source.fg
            cell.bg = source.bg
            cell.extended = source.extended
        return cell
    
    def set_cell(self, index: int, cell: ICellData):
        """Set cell from cell data."""
        self.set(index, cell)
    
    def get_cell(self, index: int) -> Optional[ICellData]:
        """Get cell (may return None)."""
        if 0 <= index < len(self._cells):
            return self._cells[index]
        return None
    
    def clear_cell(self, index: int):
        """Clear cell at index."""
        if 0 <= index < len(self._cells):
            self._cells[index] = NullCellData()
    
    def translate_to_string(self, trim_right: bool = False, start_col: int = 0, 
                          end_col: Optional[int] = None) -> str:
        """Translate line to string."""
        if end_col is None:
            end_col = self.length
        
        if trim_right:
            end_col = min(end_col, self.get_trimmed_length())
        
        result = []
        for i in range(start_col, min(end_col, len(self._cells))):
            cell = self._cells[i]
            chars = cell.get_chars()
            if chars:
                result.append(chars)
            else:
                result.append(' ')
        
        return ''.join(result)
    
    def add_codepoint_to_cell(self, index: int, codepoint: int):
        """Add codepoint to cell."""
        # TODO: Implement combined character support
        pass
    
    def insert_cells(self, pos: int, n: int, fill_cell_data: ICellData, 
                    erase_attr: Optional[IAttributeData] = None):
        """Insert cells at position."""
        if pos >= self._cols:
            return
        
        # Limit number of cells to insert
        n = min(n, self._cols - pos)
        
        # Move existing cells to the right
        for i in range(self._cols - 1, pos + n - 1, -1):
            if i - n >= 0:
                self._cells[i] = self._cells[i - n].clone()
        
        # Fill inserted cells
        for i in range(pos, pos + n):
            self._cells[i] = fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData()
            if erase_attr:
                self._cells[i].fg = erase_attr.fg
                self._cells[i].bg = erase_attr.bg
    
    def delete_cells(self, pos: int, n: int, fill_cell_data: ICellData,
                    erase_attr: Optional[IAttributeData] = None):
        """Delete cells at position."""
        if pos >= self._cols:
            return
        
        # Limit number of cells to delete
        n = min(n, self._cols - pos)
        
        # Move cells to the left
        for i in range(pos, self._cols - n):
            if i + n < self._cols:
                self._cells[i] = self._cells[i + n].clone()
        
        # Fill vacated cells
        for i in range(self._cols - n, self._cols):
            self._cells[i] = fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData()
            if erase_attr:
                self._cells[i].fg = erase_attr.fg
                self._cells[i].bg = erase_attr.bg
    
    def replace_cells(self, start: int, end: int, fill_cell_data: ICellData,
                     erase_attr: Optional[IAttributeData] = None):
        """Replace cells in range."""
        start = max(0, start)
        end = min(end, self._cols)
        
        for i in range(start, end):
            self._cells[i] = fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData()
            if erase_attr:
                self._cells[i].fg = erase_attr.fg
                self._cells[i].bg = erase_attr.bg
    
    def resize(self, cols: int, fill_cell_data: ICellData):
        """Resize line to new column count."""
        if cols == self._cols:
            return
        
        if cols > self._cols:
            # Extend line
            for _ in range(cols - self._cols):
                self._cells.append(fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData())
        else:
            # Truncate line
            self._cells = self._cells[:cols]
            self.length = min(self.length, cols)
        
        self._cols = cols
    
    def fill(self, fill_cell_data: ICellData, erase_attr: Optional[IAttributeData] = None):
        """Fill entire line."""
        for i in range(self._cols):
            self._cells[i] = fill_cell_data.clone() if hasattr(fill_cell_data, 'clone') else CellData()
            if erase_attr:
                self._cells[i].fg = erase_attr.fg
                self._cells[i].bg = erase_attr.bg
        self.length = 0
    
    def copy_from(self, line: 'IBufferLine'):
        """Copy from another line."""
        # Copy cells
        self._cells = []
        for i in range(min(self._cols, line.length)):
            cell = line.get(i)
            if cell:
                self._cells.append(cell.clone() if hasattr(cell, 'clone') else CellData())
            else:
                self._cells.append(NullCellData())
        
        # Fill remaining cells
        while len(self._cells) < self._cols:
            self._cells.append(NullCellData())
        
        self.length = line.length
        self.is_wrapped = line.is_wrapped
    
    def clone(self) -> 'BufferLine':
        """Clone line."""
        new_line = BufferLine(self._cols)
        new_line.copy_from(self)
        return new_line
    
    def get_trimmed_length(self) -> int:
        """Get trimmed length (excluding trailing whitespace)."""
        for i in range(self.length - 1, -1, -1):
            cell = self._cells[i]
            if cell.get_code() != 0 and cell.get_code() != 32:  # Not null or space
                return i + 1
        return 0
    
    def translate_to_string_2(self, trim_right: bool = False, start_col: int = 0,
                             end_col: Optional[int] = None) -> str:
        """Alternative translate method."""
        return self.translate_to_string(trim_right, start_col, end_col)