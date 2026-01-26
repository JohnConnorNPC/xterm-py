"""Logging service for terminal."""

import logging
from typing import Optional
from common.types import LogLevel
from common.services.options_service import OptionsService


class LogService:
    """Service for handling terminal logging."""
    
    def __init__(self, options_service: OptionsService):
        """Initialize log service."""
        self._options_service = options_service
        self._logger = logging.getLogger("xterm-py")
        
        # Configure logging based on options
        self._configure_logging()
        
        # Listen for log level changes
        options_service.on_option_change.on(self._handle_option_change)
    
    def _configure_logging(self):
        """Configure logging based on options."""
        log_level_str = self._options_service.get_option("logLevel") or "info"
        log_level = self._get_log_level(log_level_str)
        
        # Set logger level
        self._logger.setLevel(log_level)
        
        # Configure handler if not already configured
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
    
    def _get_log_level(self, level_str: str) -> int:
        """Convert string log level to logging constant."""
        level_map = {
            "debug": logging.DEBUG,
            "info": logging.INFO,
            "warn": logging.WARNING,
            "error": logging.ERROR,
            "off": logging.CRITICAL + 1
        }
        return level_map.get(level_str.lower(), logging.INFO)
    
    def _handle_option_change(self, key: str):
        """Handle option changes."""
        if key == "logLevel":
            self._configure_logging()
    
    def debug(self, message: str, *args):
        """Log debug message."""
        self._logger.debug(message, *args)
    
    def info(self, message: str, *args):
        """Log info message."""
        self._logger.info(message, *args)
    
    def warn(self, message: str, *args):
        """Log warning message."""
        self._logger.warning(message, *args)
    
    def error(self, message: str, *args):
        """Log error message."""
        self._logger.error(message, *args)