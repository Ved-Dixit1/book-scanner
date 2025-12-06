"""
Database layer for the Book Reader System.
Provides SQLite-based persistence for books and summaries.
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple
from contextlib import contextmanager


class DatabaseError(Exception):
    """Database operation failures"""
    pass


class DatabaseRepository:
    """Repository for managing book and summary data in SQLite."""
    
    def __init__(self, db_path: str = "book_reader.db"):
        """
        Initialize the database repository.
        
        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path
        self.initialize_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # Enable foreign key constraints
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise DatabaseError(f"Database operation failed: {e}") from e
        finally:
            conn.close()
    
    def initialize_database(self) -> None:
        """
        Initialize the database schema.
        Creates tables and indexes if they don't exist.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create books table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    file_path TEXT,
                    import_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create summaries table with foreign key
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    summary_text TEXT NOT NULL,
                    generated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                )
            """)
            
            # Create indexes for performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_books_title 
                ON books(title)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_books_author 
                ON books(author)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_books_content_hash 
                ON books(content_hash)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_summaries_book_id 
                ON summaries(book_id)
            """)
    
    def add_book(self, title: str, author: str, content: str, 
                 content_hash: str, file_path: Optional[str] = None) -> int:
        """
        Add a new book to the database.
        
        Args:
            title: Book title
            author: Book author
            content: Full book content
            content_hash: SHA-256 hash of content for duplicate detection
            file_path: Optional path to source file
            
        Returns:
            The ID of the newly created book
            
        Raises:
            DatabaseError: If the operation fails (e.g., duplicate content)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO books (title, author, content, content_hash, file_path)
                VALUES (?, ?, ?, ?, ?)
            """, (title, author, content, content_hash, file_path))
            return cursor.lastrowid
    
    def get_book(self, book_id: int) -> Optional[dict]:
        """
        Retrieve a book by ID.
        
        Args:
            book_id: The book ID
            
        Returns:
            Dictionary with book data or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, title, author, content, content_hash, file_path, import_date
                FROM books
                WHERE id = ?
            """, (book_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_books(self) -> List[dict]:
        """
        Retrieve all books ordered by import date.
        
        Returns:
            List of dictionaries containing book data
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, title, author, content, content_hash, file_path, import_date
                FROM books
                ORDER BY import_date DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    def delete_book(self, book_id: int) -> bool:
        """
        Delete a book and its associated summaries (cascade).
        
        Args:
            book_id: The book ID to delete
            
        Returns:
            True if a book was deleted, False if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
            return cursor.rowcount > 0
    
    def check_duplicate_content(self, content_hash: str) -> bool:
        """
        Check if content with the given hash already exists.
        
        Args:
            content_hash: SHA-256 hash of content
            
        Returns:
            True if duplicate exists, False otherwise
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM books
                WHERE content_hash = ?
            """, (content_hash,))
            result = cursor.fetchone()
            return result['count'] > 0

    def add_summary(self, book_id: int, summary_text: str) -> int:
        """
        Add a summary for a book.
        
        Args:
            book_id: The book ID this summary belongs to
            summary_text: The summary content
            
        Returns:
            The ID of the newly created summary
            
        Raises:
            DatabaseError: If the operation fails (e.g., invalid book_id)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO summaries (book_id, summary_text)
                VALUES (?, ?)
            """, (book_id, summary_text))
            return cursor.lastrowid
    
    def get_summary(self, book_id: int) -> Optional[dict]:
        """
        Retrieve the most recent summary for a book.
        
        Args:
            book_id: The book ID
            
        Returns:
            Dictionary with summary data or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, book_id, summary_text, generated_date
                FROM summaries
                WHERE book_id = ?
                ORDER BY generated_date DESC
                LIMIT 1
            """, (book_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_summary(self, book_id: int, summary_text: str) -> bool:
        """
        Update or create a summary for a book.
        
        Args:
            book_id: The book ID
            summary_text: The new summary content
            
        Returns:
            True if successful
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Check if summary exists
            cursor.execute("""
                SELECT id FROM summaries WHERE book_id = ?
                ORDER BY generated_date DESC LIMIT 1
            """, (book_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing summary
                cursor.execute("""
                    UPDATE summaries
                    SET summary_text = ?, generated_date = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (summary_text, existing['id']))
            else:
                # Create new summary
                cursor.execute("""
                    INSERT INTO summaries (book_id, summary_text)
                    VALUES (?, ?)
                """, (book_id, summary_text))
            
            return True
    
    def search_books(self, query: str) -> List[dict]:
        """
        Search for books by title or author (case-insensitive).
        
        Args:
            query: Search query string
            
        Returns:
            List of dictionaries containing matching book data
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            search_pattern = f"%{query}%"
            cursor.execute("""
                SELECT id, title, author, content, content_hash, file_path, import_date
                FROM books
                WHERE title LIKE ? OR author LIKE ?
                ORDER BY import_date DESC
            """, (search_pattern, search_pattern))
            return [dict(row) for row in cursor.fetchall()]
