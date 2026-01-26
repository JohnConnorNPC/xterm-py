"""Main entry point for xterm-py."""

import argparse
import logging
from app import run_terminal_server


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="XTerm-Py Terminal Server")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind to (default: 8000)"
    )
    parser.add_argument(
        "--command",
        nargs="+",
        help="Command to run in terminal (default: shell)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run server
    run_terminal_server(
        host=args.host,
        port=args.port,
        pty_command=args.command
    )


if __name__ == "__main__":
    main()