"""
Book Reader System - Main Entry Point

This module serves as the entry point for the Book Reader application.
It initializes the database and launches the GUI application.
"""

import sys
import argparse
from pathlib import Path

from app import run_app


def main():
    """
    Main entry point for the Book Reader application.
    
    Initializes the database and starts the GUI application.
    Handles command-line arguments for optional configuration.
    """
    parser = argparse.ArgumentParser(
        description="Book Reader - Manage and summarize your book collection"
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default="books.db",
        help="Path to the SQLite database file (default: books.db)"
    )
    
    args = parser.parse_args()
    
    try:
        print(f"Book Reader System starting...")
        print(f"Database path: {args.db_path}")
        
        # Run the application
        run_app(args.db_path)
        
    except Exception as e:
        print(f"Error starting application: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
