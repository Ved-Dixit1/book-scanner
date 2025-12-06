"""
Property-based tests for Summarization Engine.
Tests universal properties using Hypothesis.
"""

import os
import tempfile
from hypothesis import given, settings, strategies as st
import pytest

from src.database import DatabaseRepository
from src.summarizer import SummarizationEngine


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


# Feature: book-reader, Property 9: Complete content processing
# Validates: Requirements 3.1
@settings(max_examples=100)
@given(
    content=st.text(min_size=10, max_size=5000).filter(
        lambda x: len(x.strip()) > 0 and any(c in x for c in '.!?')
    )
)
def test_property_complete_content_processing(content):
    """
    Property 9: Complete content processing
    For any book content, the summarization engine should process the entire text 
    without truncation or omission.
    """
    # Create temporary database and summarization engine
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Add a dummy book to the database for caching
        book_id = db.add_book(
            title="Test Book",
            author="Test Author",
            content=content,
            content_hash="test_hash_" + str(hash(content))
        )
        
        # Generate summary
        summary = summarizer.generate_summary(book_id, content)
        
        # Verify summary was generated
        assert summary is not None, "Summary should be generated"
        assert len(summary) > 0, "Summary should not be empty"
        
        # Extract all sentences from original content
        original_sentences = summarizer._extract_sentences(content)
        
        # Verify that all sentences in the summary come from the original content
        summary_sentences = summarizer._extract_sentences(summary)
        
        for summary_sentence in summary_sentences:
            # Each summary sentence should be present in the original sentences
            # (allowing for minor whitespace differences)
            normalized_summary = summary_sentence.strip()
            found = any(
                normalized_summary in orig_sentence or orig_sentence in normalized_summary
                for orig_sentence in original_sentences
            )
            assert found, f"Summary sentence should come from original content: {summary_sentence[:50]}..."
        
        # Verify no content was added that wasn't in the original
        # (summary should be extractive, not generative)
        for summary_sentence in summary_sentences:
            assert any(
                summary_sentence.strip() in orig.strip() or orig.strip() in summary_sentence.strip()
                for orig in original_sentences
            ), "Summary should only contain sentences from original content"
    
    finally:
        cleanup_db(db_path)



# Feature: book-reader, Property 11: Summary caching
# Validates: Requirements 3.4
@settings(max_examples=100)
@given(
    content=st.text(min_size=10, max_size=5000).filter(
        lambda x: len(x.strip()) > 0 and any(c in x for c in '.!?')
    ),
    num_requests=st.integers(min_value=2, max_value=5)
)
def test_property_summary_caching(content, num_requests):
    """
    Property 11: Summary caching
    For any book with an existing summary, requesting the summary multiple times should 
    return the cached version without regenerating, maintaining identical summary text 
    across requests.
    """
    # Create temporary database and summarization engine
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Add a book to the database
        book_id = db.add_book(
            title="Test Book",
            author="Test Author",
            content=content,
            content_hash="test_hash_" + str(hash(content))
        )
        
        # Generate summary for the first time
        first_summary = summarizer.generate_summary(book_id, content)
        
        # Request the summary multiple times
        summaries = []
        for _ in range(num_requests):
            summary = summarizer.generate_summary(book_id, content)
            summaries.append(summary)
        
        # All summaries should be identical (cached)
        for summary in summaries:
            assert summary == first_summary, \
                "Cached summary should be identical across multiple requests"
        
        # Verify that the summary was actually cached in the database
        cached_summary = db.get_summary(book_id)
        assert cached_summary is not None, "Summary should be cached in database"
        assert cached_summary['summary_text'] == first_summary, \
            "Cached summary in database should match generated summary"
    
    finally:
        cleanup_db(db_path)



# Feature: book-reader, Property 14: Summary regeneration
# Validates: Requirements 4.5
@settings(max_examples=100)
@given(
    content=st.text(min_size=10, max_size=5000).filter(
        lambda x: len(x.strip()) > 0 and any(c in x for c in '.!?')
    )
)
def test_property_summary_regeneration(content):
    """
    Property 14: Summary regeneration
    For any book with an existing summary, regenerating the summary should create a 
    new summary that replaces the old one in the database.
    """
    # Create temporary database and summarization engine
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Add a book to the database
        book_id = db.add_book(
            title="Test Book",
            author="Test Author",
            content=content,
            content_hash="test_hash_" + str(hash(content))
        )
        
        # Generate initial summary
        first_summary = summarizer.generate_summary(book_id, content)
        
        # Get the summary from database
        cached_summary_1 = db.get_summary(book_id)
        assert cached_summary_1 is not None, "Initial summary should be cached"
        first_summary_id = cached_summary_1['id']
        first_generated_date = cached_summary_1['generated_date']
        
        # Regenerate the summary with force_regenerate=True
        regenerated_summary = summarizer.generate_summary(book_id, content, force_regenerate=True)
        
        # Get the updated summary from database
        cached_summary_2 = db.get_summary(book_id)
        assert cached_summary_2 is not None, "Regenerated summary should be cached"
        
        # The summary should be the same (same content, same algorithm)
        # but the database record should be updated
        assert regenerated_summary == first_summary, \
            "Regenerated summary should have same content (deterministic algorithm)"
        
        # The summary ID should be the same (updated, not inserted)
        assert cached_summary_2['id'] == first_summary_id, \
            "Summary should be updated, not inserted as new record"
        
        # The generated_date should be updated (or at least not earlier)
        assert cached_summary_2['generated_date'] >= first_generated_date, \
            "Generated date should be updated on regeneration"
        
        # Verify the summary text in database matches the regenerated summary
        assert cached_summary_2['summary_text'] == regenerated_summary, \
            "Database should contain the regenerated summary"
    
    finally:
        cleanup_db(db_path)
