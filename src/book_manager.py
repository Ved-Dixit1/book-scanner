"""
Book Manager - Business logic layer for the Book Reader System.
Orchestrates book import, validation, and management operations.
"""

import hashlib
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from src.database import DatabaseRepository, DatabaseError
from src.models import Book, BookMetadata, Result


class ValidationError(Exception):
    """Input validation failures."""
    pass


class DuplicateContentError(Exception):
    """Duplicate book content detected."""
    pass


class BookManager:
    """
    Manages book lifecycle operations including import, retrieval, and deletion.
    Coordinates between file system, validation, and database layers.
    """
    
    def __init__(self, db_repository: DatabaseRepository):
        """
        Initialize the book manager.
        
        Args:
            db_repository: Database repository for persistence
        """
        self.db = db_repository
    
    def _validate_file(self, file_path: str) -> Result[str, str]:
        """
        Validate that a file exists and is readable.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            Result with file content on success, error message on failure
        """
        try:
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                return Result.err(f"File not found: {file_path}")
            
            # Check if it's a file (not a directory)
            if not path.is_file():
                return Result.err(f"Path is not a file: {file_path}")
            
            # Try to read the file
            try:
                content = path.read_text(encoding='utf-8')
                return Result.ok(content)
            except PermissionError:
                return Result.err(f"Permission denied: {file_path}")
            except UnicodeDecodeError:
                return Result.err(f"File is not valid UTF-8 text: {file_path}")
            except Exception as e:
                return Result.err(f"Error reading file: {str(e)}")
                
        except Exception as e:
            return Result.err(f"Invalid file path: {str(e)}")
    
    def _compute_content_hash(self, content: str) -> str:
        """
        Compute SHA-256 hash of content for duplicate detection.
        
        Args:
            content: The text content to hash
            
        Returns:
            Hexadecimal string representation of the SHA-256 hash
        """
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def import_book(self, file_path: str, title: str, author: str) -> Result[int, str]:
        """
        Import a book from a file into the database.
        
        Orchestrates validation, duplicate detection, hashing, and storage.
        
        Args:
            file_path: Path to the text file containing the book
            title: Book title
            author: Book author
            
        Returns:
            Result with book ID on success, error message on failure
        """
        # Validate file and read content
        validation_result = self._validate_file(file_path)
        if not validation_result.success:
            return Result.err(validation_result.error)
        
        content = validation_result.value
        
        # Check for empty content
        if not content or not content.strip():
            return Result.err("File is empty or contains only whitespace")
        
        # Compute content hash for duplicate detection
        content_hash = self._compute_content_hash(content)
        
        # Check for duplicate content
        if self.db.check_duplicate_content(content_hash):
            return Result.err("A book with identical content already exists in the library")
        
        # Store book in database
        try:
            book_id = self.db.add_book(
                title=title,
                author=author,
                content=content,
                content_hash=content_hash,
                file_path=file_path
            )
            return Result.ok(book_id)
        except DatabaseError as e:
            return Result.err(f"Database error: {str(e)}")
        except Exception as e:
            return Result.err(f"Unexpected error during import: {str(e)}")
    
    def get_book_list(self) -> List[BookMetadata]:
        """
        Retrieve list of all books with metadata only (no content).
        
        Returns:
            List of BookMetadata objects ordered by import date
        """
        try:
            books = self.db.get_all_books()
            return [
                BookMetadata(
                    id=book['id'],
                    title=book['title'],
                    author=book['author'],
                    import_date=datetime.fromisoformat(book['import_date'])
                )
                for book in books
            ]
        except Exception as e:
            # Return empty list on error rather than crashing
            return []
    
    def get_book_content(self, book_id: int) -> Optional[str]:
        """
        Retrieve the full content of a book.
        
        Args:
            book_id: The book ID
            
        Returns:
            Book content string or None if not found
        """
        try:
            book = self.db.get_book(book_id)
            return book['content'] if book else None
        except Exception:
            return None
    
    def delete_book(self, book_id: int) -> Result[bool, str]:
        """
        Delete a book from the database.
        
        Args:
            book_id: The book ID to delete
            
        Returns:
            Result with True on success, error message on failure
        """
        try:
            deleted = self.db.delete_book(book_id)
            if deleted:
                return Result.ok(True)
            else:
                return Result.err(f"Book with ID {book_id} not found")
        except DatabaseError as e:
            return Result.err(f"Database error: {str(e)}")
        except Exception as e:
            return Result.err(f"Unexpected error during deletion: {str(e)}")
    
    def search_books(self, query: str) -> List[BookMetadata]:
        """
        Search for books by title or author.
        
        Args:
            query: Search query string
            
        Returns:
            List of matching BookMetadata objects
        """
        try:
            books = self.db.search_books(query)
            return [
                BookMetadata(
                    id=book['id'],
                    title=book['title'],
                    author=book['author'],
                    import_date=datetime.fromisoformat(book['import_date'])
                )
                for book in books
            ]
        except Exception:
            return []
