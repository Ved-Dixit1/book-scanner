"""
Unit tests for database edge cases.
Tests specific examples and boundary conditions.
"""

import os
import tempfile
import pytest
from src.database import DatabaseRepository


def get_temp_db():
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    return path


def test_empty_database_initialization():
    """Test that a new database initializes correctly with empty tables."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Verify database file was created
        assert os.path.exists(db_path)
        
        # Verify tables are empty
        books = db.get_all_books()
        assert books == []
        assert len(books) == 0
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_database_file_location_verification():
    """Test that database is created at the specified location."""
    db_path = get_temp_db()
    try:
        # Create database at specific path
        db = DatabaseRepository(db_path)
        
        # Verify file exists at expected location
        assert os.path.exists(db_path)
        assert db.db_path == db_path
        
        # Verify it's a valid SQLite database by performing an operation
        book_id = db.add_book(
            title="Test Book",
            author="Test Author",
            content="Test content",
            content_hash="abc123",
            file_path=None
        )
        assert book_id > 0
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_non_existent_book_deletion():
    """Test that deleting a non-existent book is handled gracefully."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Try to delete a book that doesn't exist
        result = db.delete_book(99999)
        
        # Should return False (not found) rather than raising an error
        assert result is False
        
        # Database should still be functional
        books = db.get_all_books()
        assert books == []
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_get_non_existent_book():
    """Test that retrieving a non-existent book returns None."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Try to get a book that doesn't exist
        book = db.get_book(99999)
        
        # Should return None
        assert book is None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_get_summary_for_book_without_summary():
    """Test that getting a summary for a book without one returns None."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book without a summary
        book_id = db.add_book(
            title="Test Book",
            author="Test Author",
            content="Test content",
            content_hash="abc123",
            file_path=None
        )
        
        # Try to get summary
        summary = db.get_summary(book_id)
        
        # Should return None
        assert summary is None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_search_with_no_results():
    """Test that searching with no matches returns empty list."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        db.add_book(
            title="Python Programming",
            author="John Doe",
            content="Content about Python",
            content_hash="abc123",
            file_path=None
        )
        
        # Search for something that doesn't match
        results = db.search_books("JavaScript")
        
        # Should return empty list
        assert results == []
        assert len(results) == 0
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_empty_search_query():
    """Test that an empty search query returns all books."""
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add some books
        db.add_book(
            title="Book 1",
            author="Author 1",
            content="Content 1",
            content_hash="hash1",
            file_path=None
        )
        db.add_book(
            title="Book 2",
            author="Author 2",
            content="Content 2",
            content_hash="hash2",
            file_path=None
        )
        
        # Search with empty string
        results = db.search_books("")
        
        # Should return all books (empty string matches everything)
        assert len(results) == 2
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)
