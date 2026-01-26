"""Options service for managing terminal options."""

from typing import Dict, Any, Optional
import copy
from common.types import ITerminalOptions, Event, IEvent


class OptionsService:
    """Service for managing terminal options."""
    
    DEFAULT_OPTIONS = ITerminalOptions()
    
    def __init__(self, options: Optional[ITerminalOptions] = None):
        """Initialize options service."""
        self._raw_options: Dict[str, Any] = {}
        self._options = copy.deepcopy(self.DEFAULT_OPTIONS) if options is None else options
        self._on_option_change = Event()
        
        # Convert options to dict for raw access
        self._update_raw_options()
    
    @property
    def options(self) -> ITerminalOptions:
        """Get terminal options."""
        return self._options
    
    @property
    def raw_options(self) -> Dict[str, Any]:
        """Get raw options dict."""
        return self._raw_options
    
    @property
    def on_option_change(self) -> IEvent:
        """Event fired when option changes."""
        return self._on_option_change
    
    def set_option(self, key: str, value: Any):
        """Set option value."""
        if hasattr(self._options, key):
            old_value = getattr(self._options, key)
            if old_value != value:
                setattr(self._options, key, value)
                self._raw_options[key] = value
                self._on_option_change.fire(key)
    
    def get_option(self, key: str) -> Any:
        """Get option value."""
        return getattr(self._options, key, None)
    
    def reset(self):
        """Reset options to defaults."""
        self._options = copy.deepcopy(self.DEFAULT_OPTIONS)
        self._update_raw_options()
        self._on_option_change.fire("*")
    
    def _update_raw_options(self):
        """Update raw options from dataclass."""
        self._raw_options = {
            k: v for k, v in self._options.__dict__.items()
            if not k.startswith('_')
        }