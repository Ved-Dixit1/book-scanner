# Implementation Plan

- [x] 1. Set up project structure and dependencies
  - Create directory structure (src/, tests/unit/, tests/property/, tests/integration/)
  - Create requirements.txt with dependencies (hypothesis, pytest, nltk/scikit-learn)
  - Create main entry point (main.py)
  - Set up pytest configuration
  - _Requirements: 8.1, 8.2_

- [x] 2. Implement database layer with schema and core operations
  - Create database.py with DatabaseRepository class
  - Implement database initialization and schema creation (books and summaries tables)
  - Implement indexes for performance (title, author, content_hash)
  - Implement foreign key constraint enforcement
  - _Requirements: 8.1, 8.2, 8.4_

- [x] 2.1 Implement book CRUD operations
  - Implement add_book() with parameterized queries
  - Implement get_book() and get_all_books()
  - Implement delete_book() with cascade deletion
  - Implement check_duplicate_content() using content hash
  - _Requirements: 1.2, 1.4, 6.1, 6.2_

- [x] 2.2 Write property test for book storage round-trip
  - **Property 2: Book storage and retrieval round-trip**
  - **Validates: Requirements 1.2, 2.3**

- [x] 2.3 Write property test for duplicate detection
  - **Property 4: Duplicate content detection**
  - **Validates: Requirements 1.4**

- [x] 2.4 Write property test for book deletion
  - **Property 17: Book deletion**
  - **Validates: Requirements 6.1, 6.3**

- [x] 2.5 Write property test for cascade deletion
  - **Property 18: Cascade deletion of summaries**
  - **Validates: Requirements 6.2**

- [x] 2.6 Implement summary CRUD operations
  - Implement add_summary() with foreign key reference
  - Implement get_summary() for retrieval
  - Implement update_summary() for regeneration
  - _Requirements: 3.3, 4.5_

- [x] 2.7 Write property test for summary storage
  - **Property 10: Summary storage and retrieval**
  - **Validates: Requirements 3.3**

- [x] 2.8 Write property test for foreign key enforcement
  - **Property 21: Foreign key constraint enforcement**
  - **Validates: Requirements 8.4**

- [x] 2.9 Implement search functionality
  - Implement search_books() with case-insensitive matching
  - Use parameterized queries for SQL injection prevention
  - _Requirements: 2.5, 8.5_

- [x] 2.10 Write property test for case-insensitive search
  - **Property 8: Case-insensitive search**
  - **Validates: Requirements 2.5**

- [x] 2.11 Write property test for SQL injection prevention
  - **Property 22: SQL injection prevention**
  - **Validates: Requirements 8.5**

- [x] 2.12 Write property test for database persistence
  - **Property 15: Database persistence**
  - **Validates: Requirements 5.2**

- [x] 2.13 Write property test for application restart persistence
  - **Property 16: Application restart persistence**
  - **Validates: Requirements 5.3**

- [x] 2.14 Write unit tests for database edge cases
  - Test empty database initialization
  - Test database file location verification
  - Test non-existent book deletion
  - _Requirements: 5.1, 6.4, 8.2_

- [x] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 4. Implement book manager business logic
  - Create book_manager.py with BookManager class
  - Implement file validation (_validate_file method)
  - Implement content hashing (_compute_content_hash using SHA-256)
  - Create custom exception classes (ValidationError, DuplicateContentError)
  - _Requirements: 1.1, 1.4_

- [x] 4.1 Implement book import workflow
  - Implement import_book() orchestrating validation, hashing, and storage
  - Handle file reading and error cases
  - Return Result type with success/error information
  - _Requirements: 1.1, 1.2, 1.3, 1.5_

- [x] 4.2 Write property test for file validation
  - **Property 1: File validation correctness**
  - **Validates: Requirements 1.1**

- [x] 4.3 Write property test for import error messages
  - **Property 5: Import error messages**
  - **Validates: Requirements 1.5**

- [x] 4.4 Write property test for metadata completeness
  - **Property 3: Metadata completeness**
  - **Validates: Requirements 1.3**

- [x] 4.5 Implement book retrieval and management operations
  - Implement get_book_list() returning BookMetadata
  - Implement get_book_content() for full content retrieval
  - Implement delete_book() with error handling
  - Implement search_books() delegating to database layer
  - _Requirements: 2.1, 2.2, 2.3, 2.5, 6.1_

- [x] 4.6 Write property test for book list ordering
  - **Property 6: Book list ordering**
  - **Validates: Requirements 2.1**

- [x] 4.7 Write property test for display metadata completeness
  - **Property 7: Display metadata completeness**
  - **Validates: Requirements 2.2**

- [x] 4.8 Write property test for deletion state preservation
  - **Property 19: Deletion state preservation on failure**
  - **Validates: Requirements 6.5**

- [x] 4.9 Write unit tests for business logic edge cases
  - Test empty file handling
  - Test very large file handling
  - Test invalid file paths
  - _Requirements: 1.1, 1.5_

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Implement summarization engine
  - Create summarizer.py with SummarizationEngine class
  - Implement sentence extraction (_extract_sentences using NLTK or regex)
  - Implement TF-IDF sentence scoring (_score_sentences)
  - Implement top sentence selection (_select_top_sentences with configurable ratio)
  - Implement summary formatting (_format_summary)
  - _Requirements: 3.1, 3.5_

- [x] 6.1 Implement summary generation with caching
  - Implement generate_summary() with database integration
  - Check for existing summaries and return cached version
  - Support force_regenerate flag for regeneration
  - Handle empty content and edge cases
  - _Requirements: 3.1, 3.3, 3.4, 4.5_

- [x] 6.2 Write property test for complete content processing
  - **Property 9: Complete content processing**
  - **Validates: Requirements 3.1**

- [x] 6.3 Write property test for summary caching
  - **Property 11: Summary caching**
  - **Validates: Requirements 3.4**

- [x] 6.4 Write property test for summary regeneration
  - **Property 14: Summary regeneration**
  - **Validates: Requirements 4.5**

- [x] 6.5 Write unit tests for summarization edge cases
  - Test empty content handling
  - Test very short texts (< 10 sentences)
  - Test single-sentence books
  - _Requirements: 3.1_

- [x] 7. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement data models and result types
  - Create models.py with dataclasses (Book, BookMetadata, Summary)
  - Implement Result[T, E] type for error handling
  - Add type hints throughout
  - _Requirements: All (supporting infrastructure)_

- [ ] 9. Implement Tkinter frontend application
  - Create app.py with BookReaderApp class
  - Initialize Tkinter root window and main layout
  - Create menu bar with File menu (Import, Exit)
  - _Requirements: 7.1, 7.5_

- [x] 9.1 Implement book list panel
  - Create left panel with scrollable book list (Listbox widget)
  - Implement refresh_book_list() to populate from database
  - Bind selection event to on_select_book()
  - Add search entry field and button
  - _Requirements: 2.1, 2.2, 2.5_

- [x] 9.2 Implement book content display panel
  - Create right panel with tabs for "Content" and "Summary"
  - Implement display_book_content() using Text widget
  - Implement display_summary() in summary tab
  - Add "Generate Summary" button
  - Add "Regenerate Summary" button
  - _Requirements: 2.3, 4.1, 4.3, 4.5_

- [x] 9.3 Write property test for book and summary display
  - **Property 12: Book and summary display completeness**
  - **Validates: Requirements 4.1**

- [x] 9.4 Write property test for book switching
  - **Property 13: Book switching correctness**
  - **Validates: Requirements 4.4**

- [x] 9.5 Implement book import dialog
  - Create import dialog with file picker
  - Add title and author input fields
  - Implement on_import_book() handler
  - Show progress indicator during import
  - Display success/error messages
  - _Requirements: 1.1, 1.2, 1.3, 7.3, 7.4_

- [x] 9.6 Implement book deletion functionality
  - Add "Delete Book" button to UI
  - Implement on_delete_book() with confirmation dialog
  - Update book list after deletion
  - Handle errors gracefully
  - _Requirements: 6.1, 6.3, 6.5_

- [x] 9.7 Implement search functionality in UI
  - Implement on_search() handler
  - Filter book list based on search query
  - Show "No results" message when appropriate
  - _Requirements: 2.5_

- [x] 9.8 Implement error handling and user feedback
  - Create show_error() method for error dialogs
  - Create show_progress() method for progress indicators
  - Implement error message display for all operations
  - Handle empty library state display
  - _Requirements: 1.5, 2.4, 7.2, 7.3, 7.4_

- [x] 9.9 Write property test for error message presence
  - **Property 20: Error message presence**
  - **Validates: Requirements 7.4**

- [x] 9.10 Write unit tests for UI edge cases
  - Test empty library state display
  - Test books without summaries
  - Test error message display
  - _Requirements: 2.4, 4.3, 7.4_

- [x] 10. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 11. Implement main application entry point
  - Create main.py to initialize and run application
  - Initialize database on startup
  - Create and run BookReaderApp
  - Add command-line argument parsing (optional: database path)
  - Handle startup errors gracefully
  - _Requirements: 5.1, 7.1_

- [x] 12. Create example books for testing
  - Create sample_books/ directory with example text files
  - Add 3-5 sample books with varying lengths
  - Include README with attribution/sources
  - _Requirements: Supporting infrastructure_

- [x] 13. Write integration tests for end-to-end workflows
  - Test complete import → summarize → display flow
  - Test multi-book library management
  - Test application restart and data restoration
  - _Requirements: All (integration validation)_

- [x] 14. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 15. Create documentation
  - Create README.md with installation and usage instructions
  - Document dependencies and setup process
  - Add screenshots or usage examples
  - Document testing approach
  - _Requirements: Supporting infrastructure_
