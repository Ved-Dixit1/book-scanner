# Book Reader System - Design Document

## Overview

The Book Reader System is a desktop application built with Python that enables users to manage a personal book library and generate quick summaries of book content. The system uses SQLite for local data persistence, a text summarization engine for content analysis, and a Python-based GUI framework (Tkinter) for the user interface. The architecture follows a layered approach with clear separation between data storage, business logic, and presentation layers.

## Architecture

The system follows a three-tier architecture:

```
┌─────────────────────────────────────┐
│      Presentation Layer             │
│  (Tkinter GUI - Frontend)           │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Business Logic Layer           │
│  - Book Manager                     │
│  - Summarization Engine             │
│  - Validation Services              │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Data Access Layer              │
│  (SQLite Database Repository)       │
└─────────────────────────────────────┘
```

### Layer Responsibilities

**Presentation Layer:**
- Renders UI components using Tkinter
- Handles user input events
- Displays books, summaries, and feedback messages
- Manages UI state and navigation

**Business Logic Layer:**
- Orchestrates book import and validation
- Coordinates summarization operations
- Implements business rules and validation
- Manages application workflow

**Data Access Layer:**
- Provides CRUD operations for books and summaries
- Manages SQLite connections and transactions
- Enforces data integrity constraints
- Handles database initialization and migrations

## Components and Interfaces

### 1. Database Repository (`database.py`)

**Responsibilities:**
- Initialize SQLite database and schema
- Provide CRUD operations for books and summaries
- Manage database connections and transactions

**Key Methods:**
```python
class DatabaseRepository:
    def initialize_database() -> None
    def add_book(title: str, author: str, content: str, file_path: str) -> int
    def get_book(book_id: int) -> Optional[Book]
    def get_all_books() -> List[Book]
    def search_books(query: str) -> List[Book]
    def delete_book(book_id: int) -> bool
    def add_summary(book_id: int, summary_text: str) -> int
    def get_summary(book_id: int) -> Optional[Summary]
    def update_summary(book_id: int, summary_text: str) -> bool
    def check_duplicate_content(content_hash: str) -> bool
```

### 2. Book Manager (`book_manager.py`)

**Responsibilities:**
- Coordinate book import operations
- Validate file inputs
- Detect duplicate content
- Orchestrate book lifecycle operations

**Key Methods:**
```python
class BookManager:
    def import_book(file_path: str, title: str, author: str) -> Result[int, str]
    def get_book_list() -> List[BookMetadata]
    def get_book_content(book_id: int) -> Optional[str]
    def delete_book(book_id: int) -> Result[bool, str]
    def search_books(query: str) -> List[BookMetadata]
    def _validate_file(file_path: str) -> Result[str, str]
    def _compute_content_hash(content: str) -> str
```

### 3. Summarization Engine (`summarizer.py`)

**Responsibilities:**
- Generate text summaries from book content
- Cache summaries to avoid regeneration
- Implement extractive summarization algorithm

**Key Methods:**
```python
class SummarizationEngine:
    def generate_summary(book_id: int, content: str, force_regenerate: bool = False) -> str
    def _extract_sentences(text: str) -> List[str]
    def _score_sentences(sentences: List[str]) -> Dict[int, float]
    def _select_top_sentences(scored_sentences: Dict[int, float], ratio: float) -> List[str]
    def _format_summary(sentences: List[str]) -> str
```

**Summarization Approach:**
The engine uses extractive summarization based on sentence scoring:
1. Split text into sentences
2. Score sentences using TF-IDF (Term Frequency-Inverse Document Frequency)
3. Select top-scoring sentences (configurable ratio, default 10%)
4. Reorder selected sentences to maintain narrative flow
5. Format and return summary

This approach is fast (suitable for 10-second target) and doesn't require external APIs or ML models.

### 4. Frontend Application (`app.py`)

**Responsibilities:**
- Render main application window
- Handle user interactions
- Display books and summaries
- Provide feedback and error messages

**Key Components:**
```python
class BookReaderApp:
    def __init__(root: tk.Tk)
    def setup_ui() -> None
    def refresh_book_list() -> None
    def on_import_book() -> None
    def on_select_book(book_id: int) -> None
    def on_generate_summary() -> None
    def on_delete_book() -> None
    def on_search() -> None
    def display_book_content(book: Book) -> None
    def display_summary(summary: Summary) -> None
    def show_error(message: str) -> None
    def show_progress(message: str) -> None
```

## Data Models

### Database Schema

```sql
CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    file_path TEXT,
    import_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    summary_text TEXT NOT NULL,
    generated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE INDEX idx_books_title ON books(title);
CREATE INDEX idx_books_author ON books(author);
CREATE INDEX idx_books_content_hash ON books(content_hash);
CREATE INDEX idx_summaries_book_id ON summaries(book_id);
```

### Python Data Classes

```python
@dataclass
class Book:
    id: int
    title: str
    author: str
    content: str
    content_hash: str
    file_path: Optional[str]
    import_date: datetime

@dataclass
class BookMetadata:
    id: int
    title: str
    author: str
    import_date: datetime

@dataclass
class Summary:
    id: int
    book_id: int
    summary_text: str
    generated_date: datetime

@dataclass
class Result[T, E]:
    success: bool
    value: Optional[T]
    error: Optional[E]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: File validation correctness
*For any* file path (valid or invalid), the validation function should correctly identify whether the file exists and is readable, returning success for valid files and appropriate errors for invalid ones.
**Validates: Requirements 1.1**

### Property 2: Book storage and retrieval round-trip
*For any* book with title, author, and content, storing the book in the database and then retrieving it by ID should return a book with identical content and metadata.
**Validates: Requirements 1.2, 2.3**

### Property 3: Metadata completeness
*For any* book stored in the database, retrieving that book should return all required metadata fields (title, author, file_path, import_date) with non-null values where applicable.
**Validates: Requirements 1.3**

### Property 4: Duplicate content detection
*For any* book content, importing it once should succeed, but attempting to import the same content again (even with different metadata) should be rejected as a duplicate.
**Validates: Requirements 1.4**

### Property 5: Import error messages
*For any* invalid file input (non-existent path, unreadable file, corrupted content), the import operation should return a descriptive error message indicating the specific failure reason.
**Validates: Requirements 1.5**

### Property 6: Book list ordering
*For any* set of books with different import dates, retrieving the book list should return books ordered chronologically by import date (oldest to newest or newest to oldest consistently).
**Validates: Requirements 2.1**

### Property 7: Display metadata completeness
*For any* book in the system, the display metadata should include title, author, and import date fields.
**Validates: Requirements 2.2**

### Property 8: Case-insensitive search
*For any* search query and set of books, the search results should include all books whose title or author matches the query case-insensitively, and exclude all non-matching books.
**Validates: Requirements 2.5**

### Property 9: Complete content processing
*For any* book content, the summarization engine should process the entire text without truncation or omission.
**Validates: Requirements 3.1**

### Property 10: Summary storage and retrieval
*For any* generated summary, storing it in the database linked to a book ID and then retrieving it should return the same summary text correctly associated with that book.
**Validates: Requirements 3.3**

### Property 11: Summary caching
*For any* book with an existing summary, requesting the summary multiple times should return the cached version without regenerating, maintaining identical summary text across requests.
**Validates: Requirements 3.4**

### Property 12: Book and summary display completeness
*For any* book with an existing summary, the display function should include both the original book content and the summary text in the output.
**Validates: Requirements 4.1**

### Property 13: Book switching correctness
*For any* sequence of book selections, switching to a book ID should load the content and summary (if exists) for that specific book, not any other book.
**Validates: Requirements 4.4**

### Property 14: Summary regeneration
*For any* book with an existing summary, regenerating the summary should create a new summary that replaces the old one in the database.
**Validates: Requirements 4.5**

### Property 15: Database persistence
*For any* database operation (add, update, delete), the changes should be immediately committed and retrievable in subsequent queries without requiring explicit save operations.
**Validates: Requirements 5.2**

### Property 16: Application restart persistence
*For any* set of books and summaries stored in the database, restarting the application (simulated by closing and reopening the database connection) should restore all data without loss.
**Validates: Requirements 5.3**

### Property 17: Book deletion
*For any* book in the database, deleting it should result in that book no longer appearing in the book list or being retrievable by ID.
**Validates: Requirements 6.1, 6.3**

### Property 18: Cascade deletion of summaries
*For any* book with associated summaries, deleting the book should also remove all its summaries, maintaining referential integrity.
**Validates: Requirements 6.2**

### Property 19: Deletion state preservation on failure
*For any* deletion operation that fails, the database state should remain unchanged with the book and its summaries still present and retrievable.
**Validates: Requirements 6.5**

### Property 20: Error message presence
*For any* error condition in the system, an error message should be generated and returned to the caller.
**Validates: Requirements 7.4**

### Property 21: Foreign key constraint enforcement
*For any* attempt to create a summary with a non-existent book_id, the database should reject the operation and maintain data integrity.
**Validates: Requirements 8.4**

### Property 22: SQL injection prevention
*For any* user input containing SQL special characters or injection attempts, parameterized queries should treat the input as data rather than executable SQL, preventing injection attacks.
**Validates: Requirements 8.5**

## Error Handling

The system implements comprehensive error handling at each layer:

**Data Access Layer:**
- Database connection failures: Retry with exponential backoff, report to upper layers
- Constraint violations: Return specific error codes (duplicate, foreign key, etc.)
- SQL errors: Log full error details, return sanitized messages to users
- Transaction failures: Rollback and maintain consistent state

**Business Logic Layer:**
- File validation errors: Return descriptive messages (file not found, permission denied, invalid format)
- Duplicate detection: Return clear indication that content already exists
- Summarization failures: Fallback to simpler algorithm or return partial results with warning

**Presentation Layer:**
- Display user-friendly error messages in dialog boxes
- Log technical details for debugging
- Prevent UI from entering invalid states
- Provide actionable guidance (e.g., "Check file path and try again")

**Error Types:**
```python
class BookReaderError(Exception):
    """Base exception for all application errors"""
    pass

class DatabaseError(BookReaderError):
    """Database operation failures"""
    pass

class ValidationError(BookReaderError):
    """Input validation failures"""
    pass

class DuplicateContentError(BookReaderError):
    """Duplicate book content detected"""
    pass

class SummarizationError(BookReaderError):
    """Summary generation failures"""
    pass
```

## Testing Strategy

The Book Reader System employs a dual testing approach combining unit tests and property-based tests to ensure comprehensive correctness validation.

### Unit Testing

Unit tests verify specific examples, edge cases, and integration points:

**Database Layer:**
- Empty database initialization
- Single book CRUD operations
- Foreign key cascade behavior
- Database file location verification

**Business Logic:**
- Empty file handling
- Books without summaries
- Non-existent book deletion
- Empty search results

**Summarization:**
- Empty content handling
- Very short texts (< 10 sentences)
- Single-sentence books

**Frontend:**
- Empty library state display
- Error message display
- Progress indicator behavior

### Property-Based Testing

Property-based tests verify universal properties across many randomly generated inputs using the **Hypothesis** library for Python. Each property test should run a minimum of 100 iterations to ensure thorough coverage.

**Configuration:**
```python
from hypothesis import given, settings
import hypothesis.strategies as st

@settings(max_examples=100)
@given(st.text(min_size=1, max_size=10000))
def test_property_example(content):
    # Test implementation
    pass
```

**Test Organization:**
- Each correctness property from this design document must be implemented as a single property-based test
- Each test must include a comment tag referencing the property: `# Feature: book-reader, Property N: <property text>`
- Tests should use appropriate Hypothesis strategies for generating test data:
  - `st.text()` for book content and metadata
  - `st.integers()` for IDs
  - `st.datetimes()` for timestamps
  - `st.lists()` for collections of books
  - Custom strategies for domain-specific data (valid file paths, SQL injection attempts)

**Property Test Coverage:**
- All 22 correctness properties must have corresponding property-based tests
- Tests should generate diverse inputs including edge cases (empty strings, very long texts, special characters)
- Tests should verify both positive cases (valid inputs succeed) and negative cases (invalid inputs fail appropriately)

**Test Execution:**
- Property tests run automatically with the unit test suite
- Hypothesis will generate random inputs and attempt to find counterexamples
- Failed tests will provide minimal failing examples for debugging
- Seed values should be logged for reproducibility

### Integration Testing

While not the primary focus, integration tests verify end-to-end workflows:
- Complete book import → summarization → display flow
- Multi-book library management scenarios
- Application restart and data restoration

### Test Structure

```
tests/
├── unit/
│   ├── test_database.py
│   ├── test_book_manager.py
│   ├── test_summarizer.py
│   └── test_frontend.py
├── property/
│   ├── test_properties_database.py
│   ├── test_properties_business_logic.py
│   └── test_properties_summarization.py
└── integration/
    └── test_end_to_end.py
```

## Implementation Notes

**Technology Stack:**
- Python 3.10+
- SQLite 3 (built-in with Python)
- Tkinter (built-in GUI framework)
- NLTK or scikit-learn for text processing (TF-IDF)
- Hypothesis for property-based testing
- pytest for test execution

**Performance Considerations:**
- Index database columns used in searches (title, author, content_hash)
- Cache TF-IDF models for faster summarization
- Use database connection pooling for concurrent operations
- Implement lazy loading for book content (load on demand, not with list)

**Security Considerations:**
- Always use parameterized SQL queries
- Validate and sanitize file paths to prevent directory traversal
- Limit file size for imports (e.g., 50MB max)
- Hash content using SHA-256 for duplicate detection

**Scalability Considerations:**
- SQLite suitable for personal libraries (thousands of books)
- For larger collections, consider pagination in book list
- Implement background summarization for large books
- Consider chunking very large books for summarization

## Future Enhancements

Potential features for future iterations:
- Support for multiple book formats (PDF, EPUB, DOCX)
- Advanced summarization using transformer models (BERT, GPT)
- Book annotations and highlights
- Export summaries to various formats
- Cloud sync for library backup
- Full-text search within book content
- Reading progress tracking
- Book recommendations based on library
