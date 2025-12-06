"""
Unit tests for BookManager business logic.
Tests specific edge cases and error conditions.
"""

import os
import tempfile
import pytest

from src.database import DatabaseRepository
from src.book_manager import BookManager


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    db = DatabaseRepository(db_path)
    yield db
    
    # Cleanup
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def book_manager(temp_db):
    """Create a BookManager instance with temporary database."""
    return BookManager(temp_db)


def test_empty_file_handling(book_manager):
    """Test that empty files are rejected during import."""
    # Create an empty file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("")
        file_path = f.name
    
    try:
        # Attempt to import empty file
        result = book_manager.import_book(file_path, "Test Title", "Test Author")
        
        # Should fail
        assert not result.success, "Empty file should be rejected"
        assert result.error is not None, "Error message should be provided"
        assert "empty" in result.error.lower(), f"Error should mention empty: {result.error}"
    finally:
        os.unlink(file_path)


def test_whitespace_only_file_handling(book_manager):
    """Test that files with only whitespace are rejected during import."""
    # Create a file with only whitespace
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("   \n\t\n   ")
        file_path = f.name
    
    try:
        # Attempt to import whitespace-only file
        result = book_manager.import_book(file_path, "Test Title", "Test Author")
        
        # Should fail
        assert not result.success, "Whitespace-only file should be rejected"
        assert result.error is not None, "Error message should be provided"
        assert "empty" in result.error.lower() or "whitespace" in result.error.lower(), \
            f"Error should mention empty or whitespace: {result.error}"
    finally:
        os.unlink(file_path)


def test_very_large_file_handling(book_manager):
    """Test that very large files can be imported (within reasonable limits)."""
    # Create a large file (1MB of text)
    large_content = "A" * (1024 * 1024)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(large_content)
        file_path = f.name
    
    try:
        # Attempt to import large file
        result = book_manager.import_book(file_path, "Large Book", "Test Author")
        
        # Should succeed (we don't have a size limit currently)
        assert result.success, f"Large file import should succeed: {result.error}"
        assert result.value is not None, "Book ID should be returned"
    finally:
        os.unlink(file_path)


def test_invalid_file_path(book_manager):
    """Test that invalid file paths are handled gracefully."""
    # Test with non-existent path
    result = book_manager.import_book("/nonexistent/path/to/file.txt", "Test", "Author")
    
    assert not result.success, "Non-existent file should fail"
    assert result.error is not None, "Error message should be provided"
    assert "not found" in result.error.lower() or "invalid" in result.error.lower(), \
        f"Error should indicate file not found: {result.error}"


def test_directory_instead_of_file(book_manager):
    """Test that directories are rejected when a file is expected."""
    with tempfile.TemporaryDirectory() as temp_dir:
        result = book_manager.import_book(temp_dir, "Test", "Author")
        
        assert not result.success, "Directory should be rejected"
        assert result.error is not None, "Error message should be provided"
        assert "not a file" in result.error.lower(), \
            f"Error should indicate it's not a file: {result.error}"


def test_get_book_content_nonexistent(book_manager):
    """Test retrieving content for a non-existent book."""
    content = book_manager.get_book_content(99999)
    
    assert content is None, "Non-existent book should return None"


def test_delete_nonexistent_book(book_manager):
    """Test deleting a non-existent book."""
    result = book_manager.delete_book(99999)
    
    assert not result.success, "Deleting non-existent book should fail"
    assert result.error is not None, "Error message should be provided"
    assert "not found" in result.error.lower(), \
        f"Error should indicate book not found: {result.error}"


def test_search_empty_query(book_manager):
    """Test searching with an empty query."""
    # Import a book first
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("Test content")
        file_path = f.name
    
    try:
        book_manager.import_book(file_path, "Test Book", "Test Author")
        
        # Search with empty query
        results = book_manager.search_books("")
        
        # Should return all books (empty query matches everything)
        assert len(results) >= 1, "Empty query should return books"
    finally:
        os.unlink(file_path)


def test_get_book_list_empty_database(book_manager):
    """Test getting book list from empty database."""
    book_list = book_manager.get_book_list()
    
    assert book_list == [], "Empty database should return empty list"
    assert isinstance(book_list, list), "Should return a list"


def test_duplicate_content_detection(book_manager):
    """Test that duplicate content is detected and rejected."""
    content = "This is unique content for testing"
    
    # Create first file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(content)
        file_path1 = f.name
    
    # Create second file with same content
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(content)
        file_path2 = f.name
    
    try:
        # Import first book
        result1 = book_manager.import_book(file_path1, "Book 1", "Author 1")
        assert result1.success, "First import should succeed"
        
        # Attempt to import duplicate content
        result2 = book_manager.import_book(file_path2, "Book 2", "Author 2")
        assert not result2.success, "Duplicate content should be rejected"
        assert "duplicate" in result2.error.lower() or "already exists" in result2.error.lower(), \
            f"Error should mention duplicate: {result2.error}"
    finally:
        os.unlink(file_path1)
        os.unlink(file_path2)
