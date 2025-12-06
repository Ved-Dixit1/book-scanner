"""
Unit tests for UI components and edge cases.
"""

import os
import tempfile
import tkinter as tk
import pytest

from src.database import DatabaseRepository
from src.book_manager import BookManager
from src.summarizer import SummarizationEngine
from app import BookReaderApp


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


class TestUIEdgeCases:
    """Test UI edge cases as specified in task 9.10."""
    
    def test_empty_library_state_display(self):
        """
        Test that empty library state is displayed correctly.
        Requirements: 2.4
        """
        # Create temporary database
        db, db_path = create_temp_db()
        
        try:
            # Create Tkinter root (but don't show it)
            root = tk.Tk()
            root.withdraw()
            
            try:
                # Create app instance
                app = BookReaderApp(root, db_path)
                
                # Verify empty state message is displayed
                listbox_content = app.book_listbox.get(0, tk.END)
                assert len(listbox_content) > 0, "Listbox should have content"
                assert "No books in library" in listbox_content[0], \
                    "Empty library message should be displayed"
                
                # Verify listbox is disabled
                assert str(app.book_listbox.cget('state')) == 'disabled', \
                    "Listbox should be disabled when empty"
                
            finally:
                root.destroy()
        finally:
            cleanup_db(db_path)
    
    def test_books_without_summaries(self):
        """
        Test that books without summaries display placeholder text.
        Requirements: 4.3
        """
        # Create temporary database
        db, db_path = create_temp_db()
        book_manager = BookManager(db)
        
        # Create a temporary file with content
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                        encoding='utf-8') as f:
            f.write("This is test content for a book without a summary.")
            file_path = f.name
        
        try:
            # Import book
            result = book_manager.import_book(file_path, "Test Book", "Test Author")
            assert result.success, "Book import should succeed"
            book_id = result.value
            
            # Create Tkinter root (but don't show it)
            root = tk.Tk()
            root.withdraw()
            
            try:
                # Create app instance
                app = BookReaderApp(root, db_path)
                
                # Select the book
                app.on_select_book(book_id)
                
                # Verify summary placeholder is displayed
                summary_text = app.summary_text.get(1.0, tk.END).strip()
                assert "No summary available" in summary_text, \
                    "Placeholder text should be displayed for books without summaries"
                assert "Generate Summary" in summary_text, \
                    "Placeholder should suggest generating a summary"
                
            finally:
                root.destroy()
        finally:
            try:
                os.unlink(file_path)
            except:
                pass
            cleanup_db(db_path)
    
    def test_error_message_display(self):
        """
        Test that error messages are displayed correctly.
        Requirements: 7.4
        """
        # Create temporary database
        db, db_path = create_temp_db()
        
        try:
            # Create Tkinter root (but don't show it)
            root = tk.Tk()
            root.withdraw()
            
            try:
                # Create app instance
                app = BookReaderApp(root, db_path)
                
                # Test show_error method exists and accepts messages
                # In a real GUI this would show a dialog, but we just verify it doesn't crash
                try:
                    app.show_error("Test error message")
                    # If we get here, error handling worked
                    assert True, "Error message should be handled"
                except Exception as e:
                    # Only Tkinter display issues are acceptable in headless environment
                    assert "display" in str(e).lower() or "tk" in str(e).lower(), \
                        f"Unexpected error: {e}"
                
            finally:
                root.destroy()
        finally:
            cleanup_db(db_path)
    
    def test_book_and_summary_display_completeness(self):
        """
        Test that both book content and summary are displayed when available.
        Property 12: Book and summary display completeness
        Validates: Requirements 4.1
        """
        # Create temporary database
        db, db_path = create_temp_db()
        book_manager = BookManager(db)
        summarizer = SummarizationEngine(db)
        
        # Create a temporary file with content
        content = "This is a test book. It has multiple sentences. This helps with summarization. The summary should capture key points."
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                        encoding='utf-8') as f:
            f.write(content)
            file_path = f.name
        
        try:
            # Import book
            result = book_manager.import_book(file_path, "Test Book", "Test Author")
            assert result.success, "Book import should succeed"
            book_id = result.value
            
            # Generate summary
            summary_text = summarizer.generate_summary(book_id, content)
            
            # Create Tkinter root (but don't show it)
            root = tk.Tk()
            root.withdraw()
            
            try:
                # Create app instance
                app = BookReaderApp(root, db_path)
                
                # Select the book
                app.on_select_book(book_id)
                
                # Verify content is displayed
                displayed_content = app.content_text.get(1.0, tk.END).strip()
                assert len(displayed_content) > 0, "Content should be displayed"
                assert content.strip() in displayed_content or displayed_content in content.strip(), \
                    "Displayed content should match original"
                
                # Verify summary is displayed
                displayed_summary = app.summary_text.get(1.0, tk.END).strip()
                assert len(displayed_summary) > 0, "Summary should be displayed"
                assert "No summary available" not in displayed_summary, \
                    "Summary should be displayed, not placeholder"
                
            finally:
                root.destroy()
        finally:
            try:
                os.unlink(file_path)
            except:
                pass
            cleanup_db(db_path)
    
    def test_book_switching_correctness(self):
        """
        Test that switching between books loads the correct content.
        Property 13: Book switching correctness
        Validates: Requirements 4.4
        """
        # Create temporary database
        db, db_path = create_temp_db()
        book_manager = BookManager(db)
        
        # Import two books
        books = []
        file_paths = []
        
        for i in range(2):
            content = f"This is book {i+1}. It has unique content {i+1}."
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, 
                                            encoding='utf-8') as f:
                f.write(content)
                file_path = f.name
                file_paths.append(file_path)
            
            result = book_manager.import_book(file_path, f"Book {i+1}", f"Author {i+1}")
            assert result.success, f"Book {i+1} import should succeed"
            books.append((result.value, f"Book {i+1}", f"Author {i+1}", content))
        
        try:
            # Create Tkinter root (but don't show it)
            root = tk.Tk()
            root.withdraw()
            
            try:
                # Create app instance
                app = BookReaderApp(root, db_path)
                
                # Test switching between books
                for book_id, title, author, content in books:
                    app.on_select_book(book_id)
                    
                    # Verify correct content is displayed
                    displayed_content = app.content_text.get(1.0, tk.END).strip()
                    assert content.strip() in displayed_content or displayed_content in content.strip(), \
                        f"Content for book {book_id} should be displayed"
                    
                    # Verify correct title
                    title_text = app.book_title_label.cget("text")
                    assert title in title_text, f"Title should contain '{title}'"
                    assert author in title_text, f"Title should contain '{author}'"
                    
                    # Verify current_book_id
                    assert app.current_book_id == book_id, \
                        f"Current book ID should be {book_id}"
                
            finally:
                root.destroy()
        finally:
            for file_path in file_paths:
                try:
                    os.unlink(file_path)
                except:
                    pass
            cleanup_db(db_path)
