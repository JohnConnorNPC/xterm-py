"""WebSocket handler for terminal connections."""

import asyncio
import json
import logging
from typing import Optional, Dict, Any

from sanic import Request, Websocket

from common.types import ITerminalOptions
from browser.terminal_session import TerminalSession


class WebSocketHandler:
    """
    Handles WebSocket connections for terminal sessions.
    """
    
    def __init__(self, terminal_options: Optional[ITerminalOptions] = None):
        """
        Initialize WebSocket handler.
        
        Args:
            terminal_options: Default terminal options
        """
        self._terminal_options = terminal_options or ITerminalOptions()
        self._sessions: Dict[str, TerminalSession] = {}
        self._logger = logging.getLogger(__name__)
    
    async def handle(self, request: Request, ws: Websocket):
        """
        Handle WebSocket connection.
        
        Args:
            request: Sanic request
            ws: WebSocket connection
        """
        session_id = id(ws)
        session = None
        
        try:
            # Create terminal session
            session = TerminalSession(self._terminal_options)
            self._sessions[session_id] = session
            
            # Start the session
            await session.start()
            
            # Handle messages
            await self._handle_messages(session, ws)
            
        except Exception as e:
            self._logger.error(f"WebSocket error: {e}")
        finally:
            # Clean up
            if session:
                await session.stop()
            self._sessions.pop(session_id, None)
            await ws.close()
    
    async def _handle_messages(self, session: TerminalSession, ws: Websocket):
        """
        Handle WebSocket messages.
        
        Args:
            session: Terminal session
            ws: WebSocket connection
        """
        # Start output task
        output_task = asyncio.create_task(self._handle_output(session, ws))
        
        try:
            # Handle input messages
            async for message in ws:
                if isinstance(message, str):
                    try:
                        data = json.loads(message)
                        await self._process_message(session, data)
                    except json.JSONDecodeError:
                        self._logger.error(f"Invalid JSON: {message}")
                elif isinstance(message, bytes):
                    # Handle binary data
                    await session.write(message)
        finally:
            # Cancel output task
            output_task.cancel()
            try:
                await output_task
            except asyncio.CancelledError:
                pass
    
    async def _handle_output(self, session: TerminalSession, ws: Websocket):
        """
        Handle terminal output.
        
        Args:
            session: Terminal session
            ws: WebSocket connection
        """
        try:
            async for output in session.read_output():
                # Send output to client
                message = json.dumps({
                    "type": "output",
                    "data": output
                })
                await ws.send(message)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self._logger.error(f"Output error: {e}")
    
    async def _process_message(self, session: TerminalSession, data: Dict[str, Any]):
        """
        Process incoming message.
        
        Args:
            session: Terminal session
            data: Message data
        """
        msg_type = data.get("type")
        
        if msg_type == "input":
            # Handle input
            input_data = data.get("data", "")
            await session.write(input_data)
        
        elif msg_type == "resize":
            # Handle resize
            cols = data.get("cols", 80)
            rows = data.get("rows", 24)
            await session.resize(cols, rows)
        
        elif msg_type == "paste":
            # Handle paste
            paste_data = data.get("data", "")
            await session.write(paste_data)
        
        elif msg_type == "mouse":
            # Handle mouse events
            button = data.get("button")
            x = data.get("x", 0)
            y = data.get("y", 0)
            
            # Right click (button 2) triggers paste
            if button == 2:
                # Send paste request back to client
                message = json.dumps({
                    "type": "request_paste"
                })
                # Note: We need to send this through the websocket in _handle_output
                # For now, log the event
                self._logger.debug(f"Right click at ({x}, {y}) - paste requested")
        
        else:
            self._logger.warning(f"Unknown message type: {msg_type}")