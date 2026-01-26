"""OSC link service for handling hyperlinks."""

from typing import Dict, Optional, List
from dataclasses import dataclass
import time


@dataclass
class OscLink:
    """OSC hyperlink data."""
    id: str
    uri: str
    params: Dict[str, str]
    
    
class OscLinkService:
    """
    Service for managing OSC 8 hyperlinks.
    """
    
    def __init__(self):
        """Initialize OSC link service."""
        self._links: Dict[str, OscLink] = {}
        self._next_id = 1
    
    def register_link(self, params: str, uri: str) -> str:
        """
        Register a new link.
        
        Args:
            params: Link parameters (id:value pairs)
            uri: Link URI
            
        Returns:
            Link ID
        """
        # Parse parameters
        parsed_params = self._parse_params(params)
        
        # Get or generate ID
        link_id = parsed_params.get('id')
        if not link_id:
            link_id = f"auto-{self._next_id}"
            self._next_id += 1
        
        # Create link
        link = OscLink(
            id=link_id,
            uri=uri,
            params=parsed_params
        )
        
        self._links[link_id] = link
        
        return link_id
    
    def get_link(self, link_id: str) -> Optional[OscLink]:
        """
        Get link by ID.
        
        Args:
            link_id: Link ID
            
        Returns:
            Link or None
        """
        return self._links.get(link_id)
    
    def unregister_link(self, link_id: str):
        """
        Unregister a link.
        
        Args:
            link_id: Link ID
        """
        self._links.pop(link_id, None)
    
    def clear(self):
        """Clear all links."""
        self._links.clear()
        self._next_id = 1
    
    def _parse_params(self, params: str) -> Dict[str, str]:
        """
        Parse link parameters.
        
        Args:
            params: Parameter string (key=value:key=value)
            
        Returns:
            Parsed parameters
        """
        result = {}
        
        if not params:
            return result
        
        # Split by colon
        pairs = params.split(':')
        for pair in pairs:
            if '=' in pair:
                key, value = pair.split('=', 1)
                result[key.strip()] = value.strip()
        
        return result