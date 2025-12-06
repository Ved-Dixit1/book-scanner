"""
Data models for the Book Reader System.
Defines core data structures and result types.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, TypeVar, Generic


@dataclass
class Book:
    """Complete book data including content."""
    id: int
    title: str
    author: str
    content: str
    content_hash: str
    file_path: Optional[str]
    import_date: datetime


@dataclass
class BookMetadata:
    """Book metadata without full content (for list displays)."""
    id: int
    title: str
    author: str
    import_date: datetime


@dataclass
class Summary:
    """Summary data for a book."""
    id: int
    book_id: int
    summary_text: str
    generated_date: datetime


T = TypeVar('T')
E = TypeVar('E')


@dataclass
class Result(Generic[T, E]):
    """
    Result type for operations that can succeed or fail.
    
    Attributes:
        success: True if operation succeeded, False otherwise
        value: The success value (only valid if success=True)
        error: The error value (only valid if success=False)
    """
    success: bool
    value: Optional[T] = None
    error: Optional[E] = None
    
    @staticmethod
    def ok(value: T) -> 'Result[T, E]':
        """Create a successful result."""
        return Result(success=True, value=value, error=None)
    
    @staticmethod
    def err(error: E) -> 'Result[T, E]':
        """Create an error result."""
        return Result(success=False, value=None, error=error)
