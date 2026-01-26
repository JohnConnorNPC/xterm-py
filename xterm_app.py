"""Simple Sanic app for xterm-py."""

from sanic import Sanic, Request, Websocket
from sanic.response import html
import json
import asyncio

from browser.websocket_handler import WebSocketHandler
from common.types import ITerminalOptions

app = Sanic("xterm-py")

# Configure app
app.ctx.ws_handler = WebSocketHandler(ITerminalOptions())

HTML_CONTENT = """<!DOCTYPE html>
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
</html>"""

@app.route("/")
async def index(request: Request):
    """Serve index page."""
    return html(HTML_CONTENT)

@app.websocket("/ws")
async def terminal_websocket(request: Request, ws: Websocket):
    """Handle WebSocket connections."""
    await app.ctx.ws_handler.handle(request, ws)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)