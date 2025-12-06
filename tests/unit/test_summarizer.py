"""
Unit tests for Summarization Engine edge cases.
"""

import os
import tempfile
import pytest

from src.database import DatabaseRepository
from src.summarizer import SummarizationEngine, SummarizationError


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


def test_empty_content_handling():
    """Test that empty content raises appropriate error."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Add a book with empty content
        book_id = db.add_book(
            title="Empty Book",
            author="Test Author",
            content="",
            content_hash="empty_hash"
        )
        
        # Attempting to summarize empty content should raise error
        with pytest.raises(SummarizationError) as exc_info:
            summarizer.generate_summary(book_id, "")
        
        assert "empty" in str(exc_info.value).lower()
    
    finally:
        cleanup_db(db_path)


def test_whitespace_only_content():
    """Test that whitespace-only content raises appropriate error."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Add a book with whitespace-only content
        whitespace_content = "   \n\t  \n  "
        book_id = db.add_book(
            title="Whitespace Book",
            author="Test Author",
            content=whitespace_content,
            content_hash="whitespace_hash"
        )
        
        # Attempting to summarize whitespace-only content should raise error
        with pytest.raises(SummarizationError) as exc_info:
            summarizer.generate_summary(book_id, whitespace_content)
        
        assert "empty" in str(exc_info.value).lower()
    
    finally:
        cleanup_db(db_path)


def test_very_short_text():
    """Test summarization of very short texts (< 10 sentences)."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Create content with 5 sentences
        content = "This is sentence one. This is sentence two. This is sentence three. " \
                 "This is sentence four. This is sentence five."
        
        book_id = db.add_book(
            title="Short Book",
            author="Test Author",
            content=content,
            content_hash="short_hash"
        )
        
        # Should successfully generate summary
        summary = summarizer.generate_summary(book_id, content)
        
        # Summary should not be empty
        assert summary is not None
        assert len(summary) > 0
        
        # Summary should be shorter than or equal to original
        assert len(summary) <= len(content)
        
        # Summary should contain at least one sentence
        assert any(c in summary for c in '.!?')
    
    finally:
        cleanup_db(db_path)


def test_single_sentence_book():
    """Test summarization of single-sentence books."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Create content with just one sentence
        content = "This is the only sentence in this entire book."
        
        book_id = db.add_book(
            title="One Sentence Book",
            author="Test Author",
            content=content,
            content_hash="single_hash"
        )
        
        # Should successfully generate summary
        summary = summarizer.generate_summary(book_id, content)
        
        # Summary should be the same as the original (only one sentence)
        assert summary == content
    
    finally:
        cleanup_db(db_path)


def test_two_sentence_book():
    """Test summarization of two-sentence books."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Create content with two sentences
        content = "This is the first sentence. This is the second sentence."
        
        book_id = db.add_book(
            title="Two Sentence Book",
            author="Test Author",
            content=content,
            content_hash="two_hash"
        )
        
        # Should successfully generate summary
        summary = summarizer.generate_summary(book_id, content)
        
        # Summary should not be empty
        assert summary is not None
        assert len(summary) > 0
        
        # Summary should contain at least one of the sentences
        assert "first sentence" in summary or "second sentence" in summary
    
    finally:
        cleanup_db(db_path)


def test_content_without_sentence_terminators():
    """Test content that has no sentence terminators is treated as single sentence."""
    db, db_path = create_temp_db()
    summarizer = SummarizationEngine(db)
    
    try:
        # Create content without proper sentence terminators
        content = "This is some text without proper punctuation"
        
        book_id = db.add_book(
            title="No Punctuation Book",
            author="Test Author",
            content=content,
            content_hash="no_punct_hash"
        )
        
        # Extract sentences - should treat entire text as one sentence
        sentences = summarizer._extract_sentences(content)
        assert len(sentences) == 1, "Text without terminators should be treated as single sentence"
        
        # Should successfully generate summary (returns the single sentence)
        summary = summarizer.generate_summary(book_id, content)
        
        # Summary should be the same as original (only one sentence)
        assert summary == content
    
    finally:
        cleanup_db(db_path)


def test_summary_ratio_configuration():
    """Test that summary ratio can be configured."""
    db, db_path = create_temp_db()
    
    try:
        # Create content with 10 sentences
        sentences = [f"This is sentence number {i}." for i in range(1, 11)]
        content = " ".join(sentences)
        
        book_id = db.add_book(
            title="Ten Sentence Book",
            author="Test Author",
            content=content,
            content_hash="ten_hash"
        )
        
        # Test with 20% ratio (should select 2 sentences)
        summarizer_20 = SummarizationEngine(db, summary_ratio=0.2)
        summary_20 = summarizer_20.generate_summary(book_id, content)
        
        # Count sentences in summary
        summary_sentences_20 = summarizer_20._extract_sentences(summary_20)
        
        # Should have approximately 2 sentences (20% of 10)
        assert len(summary_sentences_20) == 2
    
    finally:
        cleanup_db(db_path)
