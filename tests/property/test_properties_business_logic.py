"""
Property-based tests for Book Manager business logic.
Tests universal properties using Hypothesis.
"""

import os
import tempfile
from pathlib import Path
from hypothesis import given, settings, strategies as st, HealthCheck
import pytest

from src.database import DatabaseRepository
from src.book_manager import BookManager


def create_temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    return DatabaseRepository(db_path), db_path


def cleanup_db(db_path):
    """Clean up temporary database."""
    try:
        os.unlink(db_path)
    except:
        pass


# Feature: book-reader, Property 1: File validation correctness
# Validates: Requirements 1.1
@settings(max_examples=100)
@given(
    content=st.text(min_size=1, max_size=1000)
)
def test_property_file_validation_valid_files(content):
    """
    Property 1: File validation correctness
    For any valid file with readable content, validation should succeed.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create a valid file with the generated content
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8', newline='') as f:
        f.write(content)
        file_path = f.name
    
    try:
        # Read back what was actually written (to handle line ending normalization)
        with open(file_path, 'r', encoding='utf-8') as f:
            expected_content = f.read()
        
        # Validate the file
        result = book_manager._validate_file(file_path)
        
        # Should succeed for valid files
        assert result.success, f"Valid file should pass validation: {result.error}"
        assert result.value == expected_content, "Content should match what was read from file"
    finally:
        # Cleanup
        try:
            os.unlink(file_path)
        except:
            pass
        cleanup_db(db_path)


# Feature: book-reader, Property 1: File validation correctness
# Validates: Requirements 1.1
@settings(max_examples=100)
@given(
    invalid_path=st.text(min_size=1, max_size=100).filter(
        lambda x: not Path(x).exists() and '/' not in x and '\\' not in x
    )
)
def test_property_file_validation_nonexistent_files(invalid_path):
    """
    Property 1: File validation correctness
    For any non-existent file path, validation should fail with appropriate error.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    try:
        # Ensure the path doesn't exist
        full_path = f"/nonexistent/path/{invalid_path}"
        
        # Validate the non-existent file
        result = book_manager._validate_file(full_path)
        
        # Should fail for non-existent files
        assert not result.success, "Non-existent file should fail validation"
        assert result.error is not None, "Error message should be provided"
        assert "not found" in result.error.lower() or "invalid" in result.error.lower(), \
            f"Error should indicate file not found: {result.error}"
    finally:
        cleanup_db(db_path)


# Feature: book-reader, Property 1: File validation correctness
# Validates: Requirements 1.1
def test_property_file_validation_directory():
    """
    Property 1: File validation correctness
    For any directory path, validation should fail (not a file).
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Validate a directory instead of a file
            result = book_manager._validate_file(temp_dir)
            
            # Should fail for directories
            assert not result.success, "Directory should fail validation"
            assert result.error is not None, "Error message should be provided"
            assert "not a file" in result.error.lower(), \
                f"Error should indicate it's not a file: {result.error}"
    finally:
        cleanup_db(db_path)



# Feature: book-reader, Property 5: Import error messages
# Validates: Requirements 1.5
@settings(max_examples=100)
@given(
    invalid_path=st.text(min_size=1, max_size=100).filter(
        lambda x: not Path(x).exists() and '/' not in x and '\\' not in x
    ),
    title=st.text(min_size=1, max_size=100),
    author=st.text(min_size=1, max_size=100)
)
def test_property_import_error_messages_nonexistent_file(invalid_path, title, author):
    """
    Property 5: Import error messages
    For any invalid file input, the import operation should return a descriptive error message.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    try:
        # Attempt to import from non-existent file
        full_path = f"/nonexistent/path/{invalid_path}"
        result = book_manager.import_book(full_path, title, author)
        
        # Should fail with descriptive error
        assert not result.success, "Import should fail for non-existent file"
        assert result.error is not None, "Error message should be provided"
        assert len(result.error) > 0, "Error message should not be empty"
        assert "not found" in result.error.lower() or "invalid" in result.error.lower(), \
            f"Error should be descriptive: {result.error}"
    finally:
        cleanup_db(db_path)


# Feature: book-reader, Property 5: Import error messages
# Validates: Requirements 1.5
def test_property_import_error_messages_empty_file():
    """
    Property 5: Import error messages
    For any empty file, the import operation should return a descriptive error message.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create an empty file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("")
        file_path = f.name
    
    try:
        # Attempt to import empty file
        result = book_manager.import_book(file_path, "Test Title", "Test Author")
        
        # Should fail with descriptive error
        assert not result.success, "Import should fail for empty file"
        assert result.error is not None, "Error message should be provided"
        assert len(result.error) > 0, "Error message should not be empty"
        assert "empty" in result.error.lower(), \
            f"Error should indicate file is empty: {result.error}"
    finally:
        try:
            os.unlink(file_path)
        except:
            pass
        cleanup_db(db_path)


# Feature: book-reader, Property 5: Import error messages
# Validates: Requirements 1.5
def test_property_import_error_messages_directory():
    """
    Property 5: Import error messages
    For any directory path, the import operation should return a descriptive error message.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Attempt to import a directory
            result = book_manager.import_book(temp_dir, "Test Title", "Test Author")
            
            # Should fail with descriptive error
            assert not result.success, "Import should fail for directory"
            assert result.error is not None, "Error message should be provided"
            assert len(result.error) > 0, "Error message should not be empty"
            assert "not a file" in result.error.lower(), \
                f"Error should indicate it's not a file: {result.error}"
    finally:
        cleanup_db(db_path)



# Feature: book-reader, Property 3: Metadata completeness
# Validates: Requirements 1.3
@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=100),
    author=st.text(min_size=1, max_size=100),
    content=st.text(min_size=1, max_size=1000)
)
def test_property_metadata_completeness(title, author, content):
    """
    Property 3: Metadata completeness
    For any book stored in the database, retrieving that book should return all required 
    metadata fields (title, author, file_path, import_date) with non-null values where applicable.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create a temporary file with content
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8', newline='') as f:
        f.write(content)
        file_path = f.name
    
    try:
        # Import the book
        result = book_manager.import_book(file_path, title, author)
        
        # If import succeeded, verify metadata completeness
        if result.success:
            book_id = result.value
            
            # Retrieve the book from database
            book_data = db.get_book(book_id)
            
            # Verify all required metadata fields are present and non-null
            assert book_data is not None, "Book should be retrievable"
            assert 'id' in book_data, "Book should have id field"
            assert 'title' in book_data, "Book should have title field"
            assert 'author' in book_data, "Book should have author field"
            assert 'content' in book_data, "Book should have content field"
            assert 'content_hash' in book_data, "Book should have content_hash field"
            assert 'file_path' in book_data, "Book should have file_path field"
            assert 'import_date' in book_data, "Book should have import_date field"
            
            # Verify non-null values for required fields
            assert book_data['id'] is not None, "ID should not be null"
            assert book_data['title'] is not None, "Title should not be null"
            assert book_data['author'] is not None, "Author should not be null"
            assert book_data['content'] is not None, "Content should not be null"
            assert book_data['content_hash'] is not None, "Content hash should not be null"
            assert book_data['import_date'] is not None, "Import date should not be null"
            
            # file_path can be null but should be present in the dict
            assert 'file_path' in book_data, "File path field should be present"
            
            # Verify values match what was imported
            assert book_data['title'] == title, "Title should match"
            assert book_data['author'] == author, "Author should match"
    finally:
        try:
            os.unlink(file_path)
        except:
            pass
        cleanup_db(db_path)



# Feature: book-reader, Property 6: Book list ordering
# Validates: Requirements 2.1
@settings(max_examples=100)
@given(
    books=st.lists(
        st.tuples(
            st.text(min_size=1, max_size=50),  # title
            st.text(min_size=1, max_size=50),  # author
            st.text(min_size=1, max_size=100)  # content
        ),
        min_size=2,
        max_size=10,
        unique_by=lambda x: x[2]  # unique by content
    )
)
def test_property_book_list_ordering(books):
    """
    Property 6: Book list ordering
    For any set of books with different import dates, retrieving the book list should 
    return books ordered chronologically by import date (newest first).
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create temporary files and import books
    file_paths = []
    book_ids = []
    
    try:
        for title, author, content in books:
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                            encoding='utf-8', newline='') as f:
                f.write(content)
                file_path = f.name
                file_paths.append(file_path)
            
            # Import book
            result = book_manager.import_book(file_path, title, author)
            if result.success:
                book_ids.append(result.value)
        
        # Get book list
        book_list = book_manager.get_book_list()
        
        # Verify ordering: books should be ordered by import_date (newest first)
        if len(book_list) >= 2:
            for i in range(len(book_list) - 1):
                # Each book should have import_date >= next book's import_date (descending order)
                assert book_list[i].import_date >= book_list[i + 1].import_date, \
                    f"Books should be ordered by import date (newest first)"
    finally:
        # Cleanup
        for file_path in file_paths:
            try:
                os.unlink(file_path)
            except:
                pass
        cleanup_db(db_path)



# Feature: book-reader, Property 7: Display metadata completeness
# Validates: Requirements 2.2
@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=100),
    author=st.text(min_size=1, max_size=100),
    content=st.text(min_size=1, max_size=1000)
)
def test_property_display_metadata_completeness(title, author, content):
    """
    Property 7: Display metadata completeness
    For any book in the system, the display metadata should include title, author, 
    and import_date fields.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                    encoding='utf-8', newline='') as f:
        f.write(content)
        file_path = f.name
    
    try:
        # Import book
        result = book_manager.import_book(file_path, title, author)
        
        if result.success:
            # Get book list
            book_list = book_manager.get_book_list()
            
            # Find our book in the list
            our_book = None
            for book_metadata in book_list:
                if book_metadata.id == result.value:
                    our_book = book_metadata
                    break
            
            # Verify display metadata completeness
            assert our_book is not None, "Book should be in the list"
            assert hasattr(our_book, 'id'), "BookMetadata should have id field"
            assert hasattr(our_book, 'title'), "BookMetadata should have title field"
            assert hasattr(our_book, 'author'), "BookMetadata should have author field"
            assert hasattr(our_book, 'import_date'), "BookMetadata should have import_date field"
            
            # Verify values are not None
            assert our_book.id is not None, "ID should not be None"
            assert our_book.title is not None, "Title should not be None"
            assert our_book.author is not None, "Author should not be None"
            assert our_book.import_date is not None, "Import date should not be None"
            
            # Verify values match
            assert our_book.title == title, "Title should match"
            assert our_book.author == author, "Author should match"
    finally:
        try:
            os.unlink(file_path)
        except:
            pass
        cleanup_db(db_path)



# Feature: book-reader, Property 19: Deletion state preservation on failure
# Validates: Requirements 6.5
@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=100),
    author=st.text(min_size=1, max_size=100),
    content=st.text(min_size=1, max_size=1000),
    nonexistent_id=st.integers(min_value=10000, max_value=99999)
)
def test_property_deletion_state_preservation_on_failure(title, author, content, nonexistent_id):
    """
    Property 19: Deletion state preservation on failure
    For any deletion operation that fails, the database state should remain unchanged 
    with the book and its summaries still present and retrievable.
    """
    # Create temporary database and book manager
    db, db_path = create_temp_db()
    book_manager = BookManager(db)
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                    encoding='utf-8', newline='') as f:
        f.write(content)
        file_path = f.name
    
    try:
        # Import a book
        result = book_manager.import_book(file_path, title, author)
        
        if result.success:
            book_id = result.value
            
            # Get initial state
            initial_book = db.get_book(book_id)
            initial_book_list = book_manager.get_book_list()
            initial_count = len(initial_book_list)
            
            # Attempt to delete a non-existent book (should fail)
            delete_result = book_manager.delete_book(nonexistent_id)
            
            # Deletion should fail
            assert not delete_result.success, "Deletion of non-existent book should fail"
            
            # Verify original book is still present and unchanged
            current_book = db.get_book(book_id)
            assert current_book is not None, "Original book should still exist"
            assert current_book['id'] == initial_book['id'], "Book ID should be unchanged"
            assert current_book['title'] == initial_book['title'], "Book title should be unchanged"
            assert current_book['author'] == initial_book['author'], "Book author should be unchanged"
            assert current_book['content'] == initial_book['content'], "Book content should be unchanged"
            
            # Verify book list count is unchanged
            current_book_list = book_manager.get_book_list()
            assert len(current_book_list) == initial_count, \
                "Book list count should be unchanged after failed deletion"
    finally:
        try:
            os.unlink(file_path)
        except:
            pass
        cleanup_db(db_path)
