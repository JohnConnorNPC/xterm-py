"""Sanic application for xterm-py."""

import os
import asyncio
import json
from pathlib import Path
from typing import Optional, Dict, Any

from sanic import Sanic, Request, Websocket
from sanic.response import html, file
from sanic.exceptions import NotFound

from browser.websocket_handler import WebSocketHandler
from common.types import ITerminalOptions


def create_terminal_app(name: str = "xterm-py", 
                       config: Optional[Dict[str, Any]] = None) -> Sanic:
    """
    Create Sanic application for terminal server.
    
    Args:
        name: Application name
        config: Optional configuration
        
    Returns:
        Sanic application
    """
    app = Sanic(name)
    
    # Configure app
    if config:
        app.ctx.config = config
    else:
        app.ctx.config = {
            "host": "0.0.0.0",
            "port": 8000,
            "terminal_options": ITerminalOptions(),
            "pty_command": ["bash"],
            "static_dir": Path(__file__).parent / "static"
        }
    
    # WebSocket handler
    ws_handler = WebSocketHandler(app.ctx.config.get("terminal_options"))
    
    @app.route("/")
    async def index(request: Request):
        """Serve index page."""
        return html("""
<!DOCTYPE html>
<html>
<head>
    <title>XTerm-Py Terminal</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.css" />
    <style>
        body {
            margin: 0;
            padding: 20px;
            background: #1e1e1e;
            font-family: Arial, sans-serif;
        }
        h1 {
            color: #fff;
            text-align: center;
        }
        #terminal {
            margin: 20px auto;
            padding: 10px;
            background: #000;
            border-radius: 8px;
            box-shadow: 0 0 20px rgba(0,0,0,0.5);
            max-width: 800px;
        }
    </style>
</head>
<body>
    <h1>XTerm-Py Terminal</h1>
    <div id="terminal"></div>
    
    <script src="https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/xterm-addon-fit@0.8.0/lib/xterm-addon-fit.js"></script>
    <script>
        const term = new Terminal({
            cursorBlink: true,
            cols: 80,
            rows: 24
        });
        
        const fitAddon = new FitAddon.FitAddon();
        term.loadAddon(fitAddon);
        
        term.open(document.getElementById('terminal'));
        fitAddon.fit();
        
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const ws = new WebSocket(protocol + '//' + window.location.host + '/ws');
        
        ws.onopen = () => {
            term.write('Connected to XTerm-Py\\r\\n');
            
            // Send resize
            ws.send(JSON.stringify({
                type: 'resize',
                cols: term.cols,
                rows: term.rows
            }));
        };
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'output') {
                term.write(data.data);
            }
        };
        
        ws.onclose = () => {
            term.write('\\r\\n\\r\\nConnection closed.');
        };
        
        ws.onerror = (error) => {
            term.write('\\r\\nError: ' + error.message);
        };
        
        term.onData((data) => {
            ws.send(JSON.stringify({
                type: 'input',
                data: data
            }));
        });
        
        term.onResize((size) => {
            fitAddon.fit();
            ws.send(JSON.stringify({
                type: 'resize',
                cols: size.cols,
                rows: size.rows
            }));
        });
        
        window.addEventListener('resize', () => {
            fitAddon.fit();
        });
        
        // Add right-click paste functionality
        term.element.addEventListener('contextmenu', async (e) => {
            e.preventDefault();
            
            try {
                const text = await navigator.clipboard.readText();
                if (text) {
                    ws.send(JSON.stringify({
                        type: 'paste',
                        data: text
                    }));
                }
            } catch (err) {
                console.error('Failed to read clipboard:', err);
                // Fallback: Try using execCommand
                if (document.execCommand) {
                    document.execCommand('paste');
                }
            }
        });
    </script>
</body>
</html>
        """)
    
    @app.websocket("/ws")
    async def terminal_websocket(request: Request, ws: Websocket):
        """Handle WebSocket connections."""
        await ws_handler.handle(request, ws)
    
    @app.exception(NotFound)
    async def handle_404(request: Request, exception):
        """Handle 404 errors."""
        return html("<h1>404 - Page Not Found</h1>", status=404)
    
    return app


def run_terminal_server(host: str = "0.0.0.0", port: int = 8000, 
                       pty_command: Optional[list] = None):
    """
    Run the terminal server.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        pty_command: Command to run in PTY
    """
    config = {
        "host": host,
        "port": port,
        "terminal_options": ITerminalOptions(),
        "pty_command": pty_command or ["bash"]
    }
    
    app = create_terminal_app(config=config)
    app.run(host=host, port=port)


if __name__ == "__main__":
    run_terminal_server()