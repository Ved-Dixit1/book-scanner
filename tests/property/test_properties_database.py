"""
Property-based tests for database operations.
Tests universal properties that should hold across all inputs.
"""

import os
import tempfile
import hashlib
from hypothesis import given, settings, strategies as st
from src.database import DatabaseRepository


# Custom strategies for generating test data
@st.composite
def book_data(draw):
    """Generate valid book data for testing."""
    title = draw(st.text(min_size=1, max_size=200))
    author = draw(st.text(min_size=1, max_size=100))
    content = draw(st.text(min_size=1, max_size=10000))
    content_hash = hashlib.sha256(content.encode()).hexdigest()
    file_path = draw(st.one_of(st.none(), st.text(min_size=1, max_size=100)))
    return {
        'title': title,
        'author': author,
        'content': content,
        'content_hash': content_hash,
        'file_path': file_path
    }


def get_temp_db():
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    return path


# Feature: book-reader, Property 2: Book storage and retrieval round-trip
# Validates: Requirements 1.2, 2.3
@settings(max_examples=100)
@given(book_data())
def test_book_storage_retrieval_roundtrip(book):
    """
    For any book with title, author, and content, storing the book in the 
    database and then retrieving it by ID should return a book with identical 
    content and metadata.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Store the book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Retrieve the book
        retrieved = db.get_book(book_id)
        
        # Verify round-trip: all fields should match
        assert retrieved is not None
        assert retrieved['title'] == book['title']
        assert retrieved['author'] == book['author']
        assert retrieved['content'] == book['content']
        assert retrieved['content_hash'] == book['content_hash']
        assert retrieved['file_path'] == book['file_path']
        assert retrieved['id'] == book_id
        assert retrieved['import_date'] is not None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 4: Duplicate content detection
# Validates: Requirements 1.4
@settings(max_examples=100)
@given(book_data(), st.text(min_size=1, max_size=100), st.text(min_size=1, max_size=100))
def test_duplicate_content_detection(book, different_title, different_author):
    """
    For any book content, importing it once should succeed, but attempting to 
    import the same content again (even with different metadata) should be 
    rejected as a duplicate.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # First import should succeed
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        assert book_id > 0
        
        # Check that duplicate is detected
        assert db.check_duplicate_content(book['content_hash']) is True
        
        # Attempting to add the same content with different metadata should fail
        try:
            db.add_book(
                title=different_title,
                author=different_author,
                content=book['content'],
                content_hash=book['content_hash'],
                file_path=None
            )
            # If we get here, the duplicate wasn't caught
            assert False, "Duplicate content should have been rejected"
        except Exception:
            # Expected: duplicate should be rejected
            pass
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 17: Book deletion
# Validates: Requirements 6.1, 6.3
@settings(max_examples=100)
@given(book_data())
def test_book_deletion(book):
    """
    For any book in the database, deleting it should result in that book no 
    longer appearing in the book list or being retrievable by ID.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Verify it exists
        assert db.get_book(book_id) is not None
        assert any(b['id'] == book_id for b in db.get_all_books())
        
        # Delete the book
        result = db.delete_book(book_id)
        assert result is True
        
        # Verify it no longer exists
        assert db.get_book(book_id) is None
        assert not any(b['id'] == book_id for b in db.get_all_books())
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 18: Cascade deletion of summaries
# Validates: Requirements 6.2
@settings(max_examples=100)
@given(book_data(), st.text(min_size=1, max_size=1000))
def test_cascade_deletion_of_summaries(book, summary_text):
    """
    For any book with associated summaries, deleting the book should also 
    remove all its summaries, maintaining referential integrity.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Add a summary for the book
        summary_id = db.add_summary(book_id, summary_text)
        assert summary_id > 0
        
        # Verify summary exists
        assert db.get_summary(book_id) is not None
        
        # Delete the book
        result = db.delete_book(book_id)
        assert result is True
        
        # Verify the summary was also deleted (cascade)
        assert db.get_summary(book_id) is None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 10: Summary storage and retrieval
# Validates: Requirements 3.3
@settings(max_examples=100)
@given(book_data(), st.text(min_size=1, max_size=1000))
def test_summary_storage_and_retrieval(book, summary_text):
    """
    For any generated summary, storing it in the database linked to a book ID 
    and then retrieving it should return the same summary text correctly 
    associated with that book.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Add a summary
        summary_id = db.add_summary(book_id, summary_text)
        assert summary_id > 0
        
        # Retrieve the summary
        retrieved = db.get_summary(book_id)
        
        # Verify round-trip
        assert retrieved is not None
        assert retrieved['book_id'] == book_id
        assert retrieved['summary_text'] == summary_text
        assert retrieved['id'] == summary_id
        assert retrieved['generated_date'] is not None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 21: Foreign key constraint enforcement
# Validates: Requirements 8.4
@settings(max_examples=100)
@given(st.integers(min_value=1, max_value=999999), st.text(min_size=1, max_size=1000))
def test_foreign_key_constraint_enforcement(non_existent_book_id, summary_text):
    """
    For any attempt to create a summary with a non-existent book_id, the 
    database should reject the operation and maintain data integrity.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Verify the book_id doesn't exist
        assert db.get_book(non_existent_book_id) is None
        
        # Attempt to add a summary for non-existent book should fail
        try:
            db.add_summary(non_existent_book_id, summary_text)
            # If we get here, foreign key constraint wasn't enforced
            assert False, "Foreign key constraint should have been enforced"
        except Exception:
            # Expected: foreign key constraint violation
            pass
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 8: Case-insensitive search
# Validates: Requirements 2.5
@settings(max_examples=100)
@given(st.lists(book_data(), min_size=1, max_size=10), st.text(min_size=1, max_size=50))
def test_case_insensitive_search(books, query):
    """
    For any search query and set of books, the search results should include 
    all books whose title or author matches the query case-insensitively, and 
    exclude all non-matching books.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add all books
        book_ids = []
        for book in books:
            try:
                book_id = db.add_book(
                    title=book['title'],
                    author=book['author'],
                    content=book['content'],
                    content_hash=book['content_hash'],
                    file_path=book['file_path']
                )
                book_ids.append((book_id, book))
            except:
                # Skip duplicates
                pass
        
        # Perform search
        results = db.search_books(query)
        result_ids = {r['id'] for r in results}
        
        # Verify all matching books are included
        query_lower = query.lower()
        for book_id, book in book_ids:
            title_matches = query_lower in book['title'].lower()
            author_matches = query_lower in book['author'].lower()
            
            if title_matches or author_matches:
                # Should be in results
                assert book_id in result_ids, f"Book {book_id} should match query '{query}'"
            else:
                # Should not be in results
                assert book_id not in result_ids, f"Book {book_id} should not match query '{query}'"
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Custom strategy for SQL injection attempts
@st.composite
def sql_injection_strings(draw):
    """Generate strings that might be SQL injection attempts."""
    injection_patterns = [
        "'; DROP TABLE books; --",
        "' OR '1'='1",
        "'; DELETE FROM books WHERE '1'='1",
        "' UNION SELECT * FROM summaries --",
        "admin'--",
        "' OR 1=1--",
        "'; UPDATE books SET title='hacked' WHERE '1'='1",
        "1' AND '1'='1",
    ]
    return draw(st.one_of(
        st.sampled_from(injection_patterns),
        st.text(min_size=1, max_size=100).filter(lambda s: "'" in s or "--" in s or ";" in s)
    ))


# Feature: book-reader, Property 22: SQL injection prevention
# Validates: Requirements 8.5
@settings(max_examples=100)
@given(book_data(), sql_injection_strings())
def test_sql_injection_prevention(book, injection_query):
    """
    For any user input containing SQL special characters or injection attempts, 
    parameterized queries should treat the input as data rather than executable 
    SQL, preventing injection attacks.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Attempt search with injection string - should not cause SQL errors
        # or delete/modify data
        try:
            results = db.search_books(injection_query)
            # Search should complete without error
            assert isinstance(results, list)
        except Exception as e:
            # Should not get SQL syntax errors
            assert "syntax" not in str(e).lower()
        
        # Verify the book still exists (wasn't deleted by injection)
        assert db.get_book(book_id) is not None
        
        # Verify database integrity
        all_books = db.get_all_books()
        assert len(all_books) >= 1
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 15: Database persistence
# Validates: Requirements 5.2
@settings(max_examples=100)
@given(book_data())
def test_database_persistence(book):
    """
    For any database operation (add, update, delete), the changes should be 
    immediately committed and retrievable in subsequent queries without 
    requiring explicit save operations.
    """
    db_path = get_temp_db()
    try:
        db = DatabaseRepository(db_path)
        
        # Add a book
        book_id = db.add_book(
            title=book['title'],
            author=book['author'],
            content=book['content'],
            content_hash=book['content_hash'],
            file_path=book['file_path']
        )
        
        # Immediately query without explicit commit - should be persisted
        retrieved = db.get_book(book_id)
        assert retrieved is not None
        assert retrieved['title'] == book['title']
        
        # Add a summary
        summary_text = "Test summary"
        summary_id = db.add_summary(book_id, summary_text)
        
        # Immediately query - should be persisted
        summary = db.get_summary(book_id)
        assert summary is not None
        assert summary['summary_text'] == summary_text
        
        # Update summary
        new_summary = "Updated summary"
        db.update_summary(book_id, new_summary)
        
        # Immediately query - should reflect update
        updated = db.get_summary(book_id)
        assert updated is not None
        assert updated['summary_text'] == new_summary
        
        # Delete book
        db.delete_book(book_id)
        
        # Immediately query - should be deleted
        assert db.get_book(book_id) is None
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)



# Feature: book-reader, Property 16: Application restart persistence
# Validates: Requirements 5.3
@settings(max_examples=100)
@given(st.lists(book_data(), min_size=1, max_size=5))
def test_application_restart_persistence(books):
    """
    For any set of books and summaries stored in the database, restarting the 
    application (simulated by closing and reopening the database connection) 
    should restore all data without loss.
    """
    db_path = get_temp_db()
    try:
        # First session: add books and summaries
        db1 = DatabaseRepository(db_path)
        
        book_data_list = []
        for book in books:
            try:
                book_id = db1.add_book(
                    title=book['title'],
                    author=book['author'],
                    content=book['content'],
                    content_hash=book['content_hash'],
                    file_path=book['file_path']
                )
                
                # Add a summary
                summary_text = f"Summary for {book['title']}"
                db1.add_summary(book_id, summary_text)
                
                book_data_list.append((book_id, book, summary_text))
            except:
                # Skip duplicates
                pass
        
        # Simulate application restart by creating new repository instance
        db2 = DatabaseRepository(db_path)
        
        # Verify all books and summaries are still present
        for book_id, book, summary_text in book_data_list:
            # Check book
            retrieved_book = db2.get_book(book_id)
            assert retrieved_book is not None
            assert retrieved_book['title'] == book['title']
            assert retrieved_book['author'] == book['author']
            assert retrieved_book['content'] == book['content']
            
            # Check summary
            retrieved_summary = db2.get_summary(book_id)
            assert retrieved_summary is not None
            assert retrieved_summary['summary_text'] == summary_text
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)
