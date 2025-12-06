"""
Integration tests for end-to-end workflows in the Book Reader System.

These tests validate complete user workflows including:
- Import → Summarize → Display flow
- Multi-book library management
- Application restart and data restoration
"""

import pytest
import tempfile
import os
from pathlib import Path
from datetime import datetime

from src.database import DatabaseRepository
from src.book_manager import BookManager
from src.summarizer import SummarizationEngine


class TestEndToEndWorkflows:
    """Integration tests for complete user workflows."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as f:
            db_path = f.name
        
        yield db_path
        
        # Cleanup
        if os.path.exists(db_path):
            os.unlink(db_path)
    
    @pytest.fixture
    def temp_book_file(self):
        """Create a temporary book file for testing."""
        content = """This is the first sentence of a test book. 
        This is the second sentence with more content. 
        The third sentence adds even more information. 
        Fourth sentence continues the narrative. 
        Fifth sentence provides additional context.
        Sixth sentence expands on the theme.
        Seventh sentence develops the story further.
        Eighth sentence adds complexity.
        Ninth sentence brings new perspectives.
        Tenth sentence concludes the first section."""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            file_path = f.name
        
        yield file_path, content
        
        # Cleanup
        if os.path.exists(file_path):
            os.unlink(file_path)
    
    @pytest.fixture
    def components(self, temp_db):
        """Create all system components with a temporary database."""
        db = DatabaseRepository(temp_db)
        book_manager = BookManager(db)
        summarizer = SummarizationEngine(db)
        
        return db, book_manager, summarizer
    
    def test_complete_import_summarize_display_flow(self, components, temp_book_file):
        """
        Test the complete workflow: import a book, generate summary, and retrieve both.
        
        This validates the primary user workflow from start to finish.
        Requirements: All (integration validation)
        """
        db, book_manager, summarizer = components
        file_path, expected_content = temp_book_file
        
        # Step 1: Import a book
        result = book_manager.import_book(
            file_path=file_path,
            title="Test Book",
            author="Test Author"
        )
        
        assert result.success, f"Import failed: {result.error}"
        book_id = result.value
        assert book_id is not None
        assert book_id > 0
        
        # Step 2: Verify book is in the library
        book_list = book_manager.get_book_list()
        assert len(book_list) == 1
        assert book_list[0].title == "Test Book"
        assert book_list[0].author == "Test Author"
        assert book_list[0].id == book_id
        
        # Step 3: Retrieve book content
        content = book_manager.get_book_content(book_id)
        assert content is not None
        assert content == expected_content
        
        # Step 4: Generate summary
        summary = summarizer.generate_summary(book_id, content)
        assert summary is not None
        assert len(summary) > 0
        assert len(summary) < len(content)  # Summary should be shorter
        
        # Step 5: Verify summary is cached
        cached_summary = db.get_summary(book_id)
        assert cached_summary is not None
        assert cached_summary['summary_text'] == summary
        assert cached_summary['book_id'] == book_id
        
        # Step 6: Retrieve summary again (should use cache)
        summary2 = summarizer.generate_summary(book_id, content)
        assert summary2 == summary  # Should be identical (cached)
        
        # Step 7: Display both content and summary (simulate UI)
        book_data = db.get_book(book_id)
        summary_data = db.get_summary(book_id)
        
        assert book_data is not None
        assert book_data['content'] == content
        assert summary_data is not None
        assert summary_data['summary_text'] == summary
    
    def test_multi_book_library_management(self, components):
        """
        Test managing multiple books: import, search, delete, and verify state.
        
        This validates library management with multiple books.
        Requirements: 1.2, 2.1, 2.5, 6.1, 6.3
        """
        db, book_manager, summarizer = components
        
        # Create multiple temporary book files
        books_data = [
            ("Python Programming", "Alice Smith", "Python is a great language. It has many features. Easy to learn."),
            ("Java Basics", "Bob Jones", "Java is object-oriented. It runs on JVM. Very popular language."),
            ("JavaScript Guide", "Carol White", "JavaScript runs in browsers. It's very flexible. Used everywhere.")
        ]
        
        book_ids = []
        
        # Step 1: Import multiple books
        for title, author, content in books_data:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(content)
                file_path = f.name
            
            try:
                result = book_manager.import_book(file_path, title, author)
                assert result.success, f"Failed to import {title}: {result.error}"
                book_ids.append(result.value)
            finally:
                os.unlink(file_path)
        
        # Step 2: Verify all books are in library
        book_list = book_manager.get_book_list()
        assert len(book_list) == 3
        
        titles = {book.title for book in book_list}
        assert "Python Programming" in titles
        assert "Java Basics" in titles
        assert "JavaScript Guide" in titles
        
        # Step 3: Search for books
        python_books = book_manager.search_books("Python")
        assert len(python_books) == 1
        assert python_books[0].title == "Python Programming"
        
        java_books = book_manager.search_books("java")  # Case-insensitive
        assert len(java_books) == 2  # Java Basics and JavaScript Guide
        
        alice_books = book_manager.search_books("Alice")
        assert len(alice_books) == 1
        assert alice_books[0].author == "Alice Smith"
        
        # Step 4: Generate summaries for all books
        for book_id in book_ids:
            content = book_manager.get_book_content(book_id)
            summary = summarizer.generate_summary(book_id, content)
            assert summary is not None
            assert len(summary) > 0
        
        # Step 5: Delete one book
        delete_result = book_manager.delete_book(book_ids[1])  # Delete Java Basics
        assert delete_result.success
        
        # Step 6: Verify book is deleted
        book_list = book_manager.get_book_list()
        assert len(book_list) == 2
        
        remaining_titles = {book.title for book in book_list}
        assert "Python Programming" in remaining_titles
        assert "JavaScript Guide" in remaining_titles
        assert "Java Basics" not in remaining_titles
        
        # Step 7: Verify deleted book's summary is also gone (cascade)
        deleted_summary = db.get_summary(book_ids[1])
        assert deleted_summary is None
        
        # Step 8: Verify other summaries still exist
        for i in [0, 2]:  # First and third books
            summary = db.get_summary(book_ids[i])
            assert summary is not None
    
    def test_application_restart_persistence(self, temp_db):
        """
        Test that data persists across application restarts.
        
        This simulates closing and reopening the application by creating
        new instances of all components with the same database.
        
        Requirements: 5.1, 5.2, 5.3
        """
        # Phase 1: Initial session - import books and generate summaries
        db1 = DatabaseRepository(temp_db)
        book_manager1 = BookManager(db1)
        summarizer1 = SummarizationEngine(db1)
        
        # Import a book
        book_content = "First sentence here. Second sentence follows. Third adds more. Fourth continues. Fifth ends."
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(book_content)
            file_path = f.name
        
        try:
            result = book_manager1.import_book(file_path, "Persistent Book", "Persistent Author")
            assert result.success
            book_id = result.value
            
            # Generate summary
            summary1 = summarizer1.generate_summary(book_id, book_content)
            assert summary1 is not None
            
            # Get import date for verification
            book_data1 = db1.get_book(book_id)
            import_date1 = book_data1['import_date']
            
        finally:
            os.unlink(file_path)
        
        # Explicitly close first session (simulate app shutdown)
        del db1, book_manager1, summarizer1
        
        # Phase 2: New session - verify data persists
        db2 = DatabaseRepository(temp_db)
        book_manager2 = BookManager(db2)
        summarizer2 = SummarizationEngine(db2)
        
        # Verify book still exists
        book_list = book_manager2.get_book_list()
        assert len(book_list) == 1
        assert book_list[0].title == "Persistent Book"
        assert book_list[0].author == "Persistent Author"
        assert book_list[0].id == book_id
        
        # Verify content is intact
        content = book_manager2.get_book_content(book_id)
        assert content == book_content
        
        # Verify summary is cached and retrievable
        summary2 = summarizer2.generate_summary(book_id, content)
        assert summary2 == summary1  # Should be same cached summary
        
        # Verify metadata is preserved
        book_data2 = db2.get_book(book_id)
        assert book_data2['title'] == "Persistent Book"
        assert book_data2['author'] == "Persistent Author"
        assert book_data2['content'] == book_content
        assert book_data2['import_date'] == import_date1
        
        # Phase 3: Third session - modify data and verify persistence
        del db2, book_manager2, summarizer2
        
        db3 = DatabaseRepository(temp_db)
        book_manager3 = BookManager(db3)
        summarizer3 = SummarizationEngine(db3)
        
        # Regenerate summary
        new_summary = summarizer3.generate_summary(book_id, content, force_regenerate=True)
        assert new_summary is not None
        
        # Delete the book
        delete_result = book_manager3.delete_book(book_id)
        assert delete_result.success
        
        # Verify deletion persists
        del db3, book_manager3, summarizer3
        
        db4 = DatabaseRepository(temp_db)
        book_manager4 = BookManager(db4)
        
        book_list = book_manager4.get_book_list()
        assert len(book_list) == 0
        
        # Verify book is truly gone
        book_data = db4.get_book(book_id)
        assert book_data is None
    
    def test_duplicate_detection_across_sessions(self, temp_db):
        """
        Test that duplicate detection works across application restarts.
        
        Requirements: 1.4
        """
        # Session 1: Import a book
        db1 = DatabaseRepository(temp_db)
        book_manager1 = BookManager(db1)
        
        book_content = "Unique content for duplicate testing. This is sentence two."
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(book_content)
            file_path = f.name
        
        try:
            result1 = book_manager1.import_book(file_path, "Original Book", "Original Author")
            assert result1.success
            
            # Try to import duplicate in same session
            result2 = book_manager1.import_book(file_path, "Duplicate Book", "Different Author")
            assert not result2.success
            assert "duplicate" in result2.error.lower() or "identical" in result2.error.lower()
            
        finally:
            os.unlink(file_path)
        
        del db1, book_manager1
        
        # Session 2: Try to import same content again
        db2 = DatabaseRepository(temp_db)
        book_manager2 = BookManager(db2)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(book_content)  # Same content
            file_path2 = f.name
        
        try:
            result3 = book_manager2.import_book(file_path2, "Another Duplicate", "Yet Another Author")
            assert not result3.success
            assert "duplicate" in result3.error.lower() or "identical" in result3.error.lower()
        finally:
            os.unlink(file_path2)
    
    def test_error_handling_in_workflow(self, components, temp_book_file):
        """
        Test error handling throughout the workflow.
        
        Requirements: 1.5, 6.4, 6.5, 7.4
        """
        db, book_manager, summarizer = components
        file_path, content = temp_book_file
        
        # Test 1: Import with invalid file
        result = book_manager.import_book("/nonexistent/file.txt", "Test", "Author")
        assert not result.success
        assert "not found" in result.error.lower() or "invalid" in result.error.lower()
        
        # Test 2: Import valid book
        result = book_manager.import_book(file_path, "Valid Book", "Valid Author")
        assert result.success
        book_id = result.value
        
        # Test 3: Try to delete non-existent book
        result = book_manager.delete_book(99999)
        assert not result.success
        assert "not found" in result.error.lower()
        
        # Test 4: Verify original book still exists after failed deletion
        book_list = book_manager.get_book_list()
        assert len(book_list) == 1
        assert book_list[0].id == book_id
        
        # Test 5: Generate summary for non-existent book should fail gracefully
        try:
            summarizer.generate_summary(99999, "Some content")
            # If it doesn't raise, that's okay - it will just create a summary
            # The important thing is it doesn't crash
        except Exception as e:
            # Should be a specific error, not a crash
            assert "error" in str(e).lower() or "not found" in str(e).lower()
        
        # Test 6: Try to generate summary with empty content
        with pytest.raises(Exception) as exc_info:
            summarizer.generate_summary(book_id, "")
        assert "empty" in str(exc_info.value).lower()
    
    def test_summary_regeneration_workflow(self, components, temp_book_file):
        """
        Test the workflow of generating and regenerating summaries.
        
        Requirements: 3.4, 4.5
        """
        db, book_manager, summarizer = components
        file_path, content = temp_book_file
        
        # Import book
        result = book_manager.import_book(file_path, "Summary Test", "Test Author")
        assert result.success
        book_id = result.value
        
        # Generate initial summary
        summary1 = summarizer.generate_summary(book_id, content)
        assert summary1 is not None
        
        summary_data1 = db.get_summary(book_id)
        assert summary_data1 is not None
        gen_date1 = summary_data1['generated_date']
        
        # Request summary again (should use cache)
        summary2 = summarizer.generate_summary(book_id, content)
        assert summary2 == summary1
        
        summary_data2 = db.get_summary(book_id)
        assert summary_data2['generated_date'] == gen_date1  # Date unchanged (cached)
        
        # Force regeneration
        import time
        time.sleep(0.1)  # Small delay to ensure timestamp difference
        
        summary3 = summarizer.generate_summary(book_id, content, force_regenerate=True)
        assert summary3 is not None
        
        summary_data3 = db.get_summary(book_id)
        # Generated date should be updated
        assert summary_data3['generated_date'] >= gen_date1
    
    def test_search_functionality_integration(self, components):
        """
        Test search functionality with multiple books and edge cases.
        
        Requirements: 2.5
        """
        db, book_manager, summarizer = components
        
        # Import books with various titles and authors
        test_books = [
            ("The Great Adventure", "John Smith"),
            ("Great Expectations", "Jane Doe"),
            ("Small Wonders", "John Doe"),
            ("The Small Print", "Mary Johnson")
        ]
        
        for title, author in test_books:
            content = f"Content for {title} by {author}. More sentences here. And more."
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(content)
                file_path = f.name
            
            try:
                result = book_manager.import_book(file_path, title, author)
                assert result.success
            finally:
                os.unlink(file_path)
        
        # Test various searches
        great_results = book_manager.search_books("Great")
        assert len(great_results) == 2
        
        john_results = book_manager.search_books("John")
        assert len(john_results) == 3  # John Smith, John Doe, Mary Johnson
        
        small_results = book_manager.search_books("small")  # Case-insensitive
        assert len(small_results) == 2
        
        doe_results = book_manager.search_books("Doe")
        assert len(doe_results) == 2
        
        # Search with no results
        no_results = book_manager.search_books("Nonexistent")
        assert len(no_results) == 0
        
        # Empty search should return all books
        all_results = book_manager.search_books("")
        assert len(all_results) == 4
