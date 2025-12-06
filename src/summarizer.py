"""
Summarization Engine for the Book Reader System.
Generates extractive summaries using TF-IDF sentence scoring.
"""

import re
import math
from typing import List, Dict, Optional
from collections import Counter

from src.database import DatabaseRepository


class SummarizationError(Exception):
    """Summary generation failures."""
    pass


class SummarizationEngine:
    """
    Generates text summaries using extractive summarization with TF-IDF scoring.
    Caches summaries in the database to avoid regeneration.
    """
    
    def __init__(self, db_repository: DatabaseRepository, summary_ratio: float = 0.1):
        """
        Initialize the summarization engine.
        
        Args:
            db_repository: Database repository for summary caching
            summary_ratio: Ratio of sentences to include in summary (default 10%)
        """
        self.db = db_repository
        self.summary_ratio = summary_ratio
    
    def _extract_sentences(self, text: str) -> List[str]:
        """
        Extract sentences from text using regex-based sentence splitting.
        
        Args:
            text: The text to split into sentences
            
        Returns:
            List of sentence strings
        """
        if not text or not text.strip():
            return []
        
        # Split on sentence boundaries (., !, ?)
        # Keep the punctuation with the sentence
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        
        # Filter out empty sentences and strip whitespace
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
    
    def _score_sentences(self, sentences: List[str]) -> Dict[int, float]:
        """
        Score sentences using TF-IDF (Term Frequency-Inverse Document Frequency).
        
        Args:
            sentences: List of sentences to score
            
        Returns:
            Dictionary mapping sentence index to score
        """
        if not sentences:
            return {}
        
        # Tokenize sentences into words (lowercase, alphanumeric only)
        tokenized_sentences = []
        for sentence in sentences:
            words = re.findall(r'\b[a-z0-9]+\b', sentence.lower())
            tokenized_sentences.append(words)
        
        # Calculate term frequency (TF) for each sentence
        tf_scores = []
        for words in tokenized_sentences:
            word_count = len(words)
            if word_count == 0:
                tf_scores.append({})
                continue
            
            word_freq = Counter(words)
            # Normalize by sentence length
            tf = {word: count / word_count for word, count in word_freq.items()}
            tf_scores.append(tf)
        
        # Calculate inverse document frequency (IDF)
        # IDF = log(total_sentences / sentences_containing_term)
        all_words = set()
        for words in tokenized_sentences:
            all_words.update(words)
        
        idf = {}
        total_sentences = len(sentences)
        for word in all_words:
            sentences_with_word = sum(1 for words in tokenized_sentences if word in words)
            idf[word] = math.log(total_sentences / sentences_with_word) if sentences_with_word > 0 else 0
        
        # Calculate TF-IDF score for each sentence
        sentence_scores = {}
        for idx, tf in enumerate(tf_scores):
            if not tf:
                sentence_scores[idx] = 0.0
                continue
            
            # Sum of TF-IDF scores for all words in the sentence
            tfidf_sum = sum(tf_value * idf.get(word, 0) for word, tf_value in tf.items())
            sentence_scores[idx] = tfidf_sum
        
        return sentence_scores
    
    def _select_top_sentences(self, scored_sentences: Dict[int, float], 
                             num_sentences: int) -> List[int]:
        """
        Select top-scoring sentences while maintaining original order.
        
        Args:
            scored_sentences: Dictionary mapping sentence index to score
            num_sentences: Number of sentences to select
            
        Returns:
            List of sentence indices in original order
        """
        if not scored_sentences:
            return []
        
        # Sort by score (descending) and take top N
        sorted_indices = sorted(scored_sentences.keys(), 
                               key=lambda idx: scored_sentences[idx], 
                               reverse=True)
        
        top_indices = sorted_indices[:num_sentences]
        
        # Return in original order to maintain narrative flow
        return sorted(top_indices)
    
    def _format_summary(self, sentences: List[str]) -> str:
        """
        Format selected sentences into a cohesive summary.
        
        Args:
            sentences: List of sentences to format
            
        Returns:
            Formatted summary string
        """
        if not sentences:
            return ""
        
        # Join sentences with spaces
        summary = " ".join(sentences)
        
        return summary.strip()
    
    def generate_summary(self, book_id: int, content: str, 
                        force_regenerate: bool = False) -> str:
        """
        Generate or retrieve a summary for a book.
        
        Checks for cached summary first unless force_regenerate is True.
        Uses extractive summarization with TF-IDF scoring.
        
        Args:
            book_id: The book ID for caching
            content: The book content to summarize
            force_regenerate: If True, regenerate even if cached summary exists
            
        Returns:
            Summary text
            
        Raises:
            SummarizationError: If summarization fails
        """
        # Check for cached summary unless regeneration is forced
        if not force_regenerate:
            try:
                cached_summary = self.db.get_summary(book_id)
                if cached_summary:
                    return cached_summary['summary_text']
            except Exception:
                # If cache check fails, continue with generation
                pass
        
        # Handle empty content
        if not content or not content.strip():
            raise SummarizationError("Cannot summarize empty content")
        
        # Extract sentences
        sentences = self._extract_sentences(content)
        
        # Handle edge cases
        if not sentences:
            raise SummarizationError("No sentences found in content")
        
        if len(sentences) == 1:
            # Single sentence - return as is
            summary_text = sentences[0]
        else:
            # Score sentences
            scores = self._score_sentences(sentences)
            
            # Calculate number of sentences for summary
            num_summary_sentences = max(1, int(len(sentences) * self.summary_ratio))
            
            # Select top sentences
            top_indices = self._select_top_sentences(scores, num_summary_sentences)
            
            # Get selected sentences
            selected_sentences = [sentences[idx] for idx in top_indices]
            
            # Format summary
            summary_text = self._format_summary(selected_sentences)
        
        # Store or update summary in database
        try:
            if force_regenerate:
                self.db.update_summary(book_id, summary_text)
            else:
                # Try to add, if it fails (already exists), update
                try:
                    self.db.add_summary(book_id, summary_text)
                except Exception:
                    self.db.update_summary(book_id, summary_text)
        except Exception as e:
            # Log error but don't fail - we still have the summary
            pass
        
        return summary_text
