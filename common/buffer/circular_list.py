"""Circular list implementation for buffer lines."""

from typing import TypeVar, Generic, Optional, List, Callable
import array

T = TypeVar('T')


class CircularList(Generic[T]):
    """
    Circular list implementation that allows efficient addition/removal
    at both ends and maintains a maximum length.
    """
    
    def __init__(self, max_length: int, fill_value: Optional[Callable[[], T]] = None):
        """
        Initialize circular list.
        
        Args:
            max_length: Maximum length of list
            fill_value: Function to create fill values
        """
        self._max_length = max_length
        self._fill_value = fill_value
        self._array: List[Optional[T]] = [None] * max_length
        self._start_index = 0
        self._length = 0
    
    @property
    def length(self) -> int:
        """Get current length."""
        return self._length
    
    @property
    def max_length(self) -> int:
        """Get maximum length."""
        return self._max_length
    
    def get(self, index: int) -> Optional[T]:
        """Get item at index."""
        if index < 0 or index >= self._length:
            return None
        
        circular_index = (self._start_index + index) % self._max_length
        return self._array[circular_index]
    
    def set(self, index: int, value: T):
        """Set item at index."""
        if index < 0 or index >= self._length:
            raise IndexError(f"Index {index} out of range")
        
        circular_index = (self._start_index + index) % self._max_length
        self._array[circular_index] = value
    
    def push(self, value: T):
        """Push item to end."""
        if self._length < self._max_length:
            # Room to grow
            self._array[(self._start_index + self._length) % self._max_length] = value
            self._length += 1
        else:
            # Overwrite oldest item
            self._array[self._start_index] = value
            self._start_index = (self._start_index + 1) % self._max_length
    
    def pop(self) -> Optional[T]:
        """Pop item from end."""
        if self._length == 0:
            return None
        
        self._length -= 1
        index = (self._start_index + self._length) % self._max_length
        value = self._array[index]
        self._array[index] = None
        return value
    
    def unshift(self, value: T):
        """Add item to beginning."""
        if self._length < self._max_length:
            # Room to grow
            self._start_index = (self._start_index - 1) % self._max_length
            self._array[self._start_index] = value
            self._length += 1
        else:
            # Overwrite newest item
            self._start_index = (self._start_index - 1) % self._max_length
            end_index = (self._start_index + self._length - 1) % self._max_length
            self._array[end_index] = value
    
    def shift(self) -> Optional[T]:
        """Remove item from beginning."""
        if self._length == 0:
            return None
        
        value = self._array[self._start_index]
        self._array[self._start_index] = None
        self._start_index = (self._start_index + 1) % self._max_length
        self._length -= 1
        return value
    
    def clear(self):
        """Clear all items."""
        for i in range(self._max_length):
            self._array[i] = None
        self._start_index = 0
        self._length = 0
    
    def trim_start(self, count: int):
        """Trim items from start."""
        if count >= self._length:
            self.clear()
            return
        
        for _ in range(count):
            self.shift()
    
    def trim_end(self, count: int):
        """Trim items from end."""
        if count >= self._length:
            self.clear()
            return
        
        for _ in range(count):
            self.pop()
    
    def for_each(self, callback: Callable[[T, int], None]):
        """Iterate over all items."""
        for i in range(self._length):
            item = self.get(i)
            if item is not None:
                callback(item, i)
    
    def get_trimmed_length(self) -> int:
        """Get trimmed length (for wrapped lines)."""
        # TODO: Implement trimming logic for wrapped lines
        return self._length
    
    def __len__(self) -> int:
        """Get length."""
        return self._length
    
    def __getitem__(self, index: int) -> Optional[T]:
        """Get item by index."""
        return self.get(index)
    
    def __setitem__(self, index: int, value: T):
        """Set item by index."""
        self.set(index, value)