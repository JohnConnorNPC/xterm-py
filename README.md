# XTerm-Py

A Python port of xterm.js using Sanic for web-based terminal emulation.

## Overview

XTerm-Py is a comprehensive Python implementation of the popular xterm.js terminal emulator, designed to work with the Sanic async web framework. It provides a full-featured terminal emulator that can be embedded in web applications.

Example Integration:
<img width="988" height="736" alt="image" src="https://github.com/user-attachments/assets/1d1abc95-f867-4f48-9061-9305081b6513" />


## Features

- Full terminal emulation with ANSI escape sequence support
- WebSocket-based communication
- PTY (pseudo-terminal) support
- Buffer management with scrollback
- Input handling and keyboard events
- Color and styling support
- Unicode support
- Async/await architecture

## Installation

```bash
pip install xterm-py
```

## Quick Start

```python
from sanic import Sanic
from xterm_py import create_terminal_app

app = create_terminal_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```

## Architecture

The project maintains the same modular architecture as xterm.js:

- **browser/**: Browser-specific implementations (WebSocket handlers, etc.)
- **common/**: Platform-agnostic terminal core functionality
- **headless/**: Headless terminal implementation

## License

MIT License (same as xterm.js)
