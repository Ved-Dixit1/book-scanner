# Book Reader System

A Python-based desktop application for managing a personal book library and generating quick summaries of book content. The system uses SQLite for local data persistence, TF-IDF-based extractive summarization for content analysis, and Tkinter for the graphical user interface.

## Features

- **Import Books**: Add text files to your personal library with title and author metadata
- **Smart Duplicate Detection**: Automatically prevents importing the same content twice using content hashing
- **Fast Summarization**: Generate comprehensive summaries in seconds using TF-IDF extractive summarization
- **Summary Caching**: Summaries are stored and reused to avoid regeneration
- **Search & Browse**: Case-insensitive search across titles and authors
- **Persistent Storage**: All books and summaries are stored locally in SQLite
- **Clean UI**: Intuitive Tkinter-based interface with tabbed content/summary views
- **Delete Management**: Remove books with automatic cascade deletion of associated summaries

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Dependencies](#dependencies)
- [Testing](#testing)
- [Architecture](#architecture)
- [Development](#development)
- [Troubleshooting](#troubleshooting)

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download the repository:**
   ```bash
   cd book-reader
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Download NLTK data (required for summarization):**
   ```bash
   python3 -c "import nltk; nltk.download('punkt')"
   ```

## Usage

### Starting the Application

Run the application with default settings:
```bash
python3 main.py
```

Specify a custom database location:
```bash
python3 main.py --db-path /path/to/custom/books.db
```

### Using the Application

#### Importing a Book

1. Click **File → Import Book** in the menu bar
2. Select a text file from your computer
3. Enter the book's title and author
4. Click **Import**

The system will validate the file, check for duplicates, and add the book to your library.

#### Viewing Books

- Your book collection appears in the left panel
- Click on any book to view its content in the right panel
- The content is displayed in the "Content" tab

#### Generating Summaries

1. Select a book from the list
2. Switch to the "Summary" tab
3. Click **Generate Summary**
4. The summary will be generated and displayed (typically takes a few seconds)

#### Regenerating Summaries

If you want to create a new summary for a book:
1. Select the book
2. Go to the "Summary" tab
3. Click **Regenerate Summary**

#### Searching Books

1. Enter a search term in the search box at the top of the book list
2. Click **Search**
3. Results will show books matching the title or author (case-insensitive)
4. Clear the search box and search again to see all books

#### Deleting Books

1. Select a book from the list
2. Click the **Delete Book** button
3. Confirm the deletion in the dialog
4. The book and all its summaries will be removed

### Sample Books

A sample book is included in the `sample_books/` directory for testing:
- `short_story.txt` - A short story for quick testing

## Project Structure

```
book-reader/
├── .kiro/
│   └── specs/
│       └── book-reader/          # Specification documents
│           ├── requirements.md   # Feature requirements
│           ├── design.md         # System design
│           └── tasks.md          # Implementation plan
├── src/                          # Source code
│   ├── __init__.py
│   ├── database.py               # SQLite database layer
│   ├── book_manager.py           # Business logic for book operations
│   ├── summarizer.py             # Text summarization engine
│   └── models.py                 # Data models and types
├── tests/
│   ├── unit/                     # Unit tests
│   │   ├── test_database.py
│   │   ├── test_book_manager.py
│   │   ├── test_summarizer.py
│   │   └── test_ui.py
│   ├── property/                 # Property-based tests (Hypothesis)
│   │   ├── test_properties_database.py
│   │   ├── test_properties_business_logic.py
│   │   └── test_properties_summarization.py
│   └── integration/              # Integration tests
│       └── test_end_to_end.py
├── sample_books/                 # Example books for testing
│   └── short_story.txt
├── app.py                        # Tkinter GUI application
├── main.py                       # Application entry point
├── requirements.txt              # Python dependencies
├── pytest.ini                    # Pytest configuration
└── README.md                     # This file
```

## Dependencies

### Core Dependencies

- **hypothesis** (≥6.92.0): Property-based testing framework
- **pytest** (≥7.4.0): Testing framework
- **nltk** (≥3.8.0): Natural Language Toolkit for text processing
- **scikit-learn** (≥1.3.0): Machine learning library (used for TF-IDF)

### Additional Testing Utilities

- **pytest-cov** (≥4.1.0): Code coverage reporting for pytest

### Built-in Libraries (No Installation Required)

- **tkinter**: GUI framework (included with Python)
- **sqlite3**: Database engine (included with Python)
- **hashlib**: Content hashing (included with Python)

## Testing

The Book Reader System uses a comprehensive dual testing approach to ensure correctness:

### Testing Philosophy

1. **Unit Tests**: Verify specific examples, edge cases, and component behavior
2. **Property-Based Tests**: Verify universal properties across randomly generated inputs (100+ iterations per property)
3. **Integration Tests**: Verify end-to-end workflows and component interactions

### Running Tests

Run all tests:
```bash
pytest
```

Run tests with verbose output:
```bash
pytest -v
```

Run tests with coverage report:
```bash
pytest --cov=src --cov-report=html
```

View coverage report:
```bash
open htmlcov/index.html  # On macOS
# or
xdg-open htmlcov/index.html  # On Linux
# or
start htmlcov/index.html  # On Windows
```

Run specific test categories:
```bash
pytest tests/unit/              # Unit tests only
pytest tests/property/          # Property-based tests only
pytest tests/integration/       # Integration tests only
```

Run a specific test file:
```bash
pytest tests/unit/test_database.py
```

### Property-Based Testing

The system includes 22 correctness properties verified using Hypothesis:

**Database Properties:**
- Book storage and retrieval round-trip
- Duplicate content detection
- Cascade deletion of summaries
- Foreign key constraint enforcement
- SQL injection prevention
- Database persistence
- Application restart persistence

**Business Logic Properties:**
- File validation correctness
- Import error messages
- Metadata completeness
- Book list ordering
- Display metadata completeness
- Case-insensitive search
- Deletion state preservation

**Summarization Properties:**
- Complete content processing
- Summary storage and retrieval
- Summary caching
- Summary regeneration

**UI Properties:**
- Book and summary display completeness
- Book switching correctness
- Error message presence

Each property test runs 100+ iterations with randomly generated inputs to find edge cases and verify correctness.

### Test Coverage

The project maintains high test coverage across all components. View the coverage report after running tests with the `--cov` flag.

## Architecture

The system follows a three-tier architecture:

```
┌─────────────────────────────────────┐
│      Presentation Layer             │
│  (Tkinter GUI - app.py)             │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Business Logic Layer           │
│  - Book Manager (book_manager.py)   │
│  - Summarization Engine             │
│    (summarizer.py)                  │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Data Access Layer              │
│  (SQLite - database.py)             │
└─────────────────────────────────────┘
```

### Key Components

- **Database Repository** (`database.py`): Manages SQLite operations, CRUD for books and summaries
- **Book Manager** (`book_manager.py`): Orchestrates book import, validation, and lifecycle operations
- **Summarization Engine** (`summarizer.py`): Generates extractive summaries using TF-IDF sentence scoring
- **Frontend Application** (`app.py`): Tkinter-based GUI for user interaction
- **Data Models** (`models.py`): Type-safe data structures and result types

### Summarization Algorithm

The system uses extractive summarization:
1. Split text into sentences
2. Score sentences using TF-IDF (Term Frequency-Inverse Document Frequency)
3. Select top-scoring sentences (default: 10% of total)
4. Reorder selected sentences to maintain narrative flow
5. Format and return summary

This approach is fast (suitable for the 10-second target) and doesn't require external APIs or ML models.

## Development

### Code Style

The project follows Python best practices:
- Type hints throughout the codebase
- Docstrings for all public functions and classes
- Clear separation of concerns across layers
- Comprehensive error handling

### Adding New Features

1. Update the specification documents in `.kiro/specs/book-reader/`
2. Add corresponding tests (unit and property-based)
3. Implement the feature
4. Verify all tests pass
5. Update documentation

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
```

## Troubleshooting

### Common Issues

**Issue: "ModuleNotFoundError: No module named 'tkinter'"**
- Solution: Install tkinter for your system:
  - Ubuntu/Debian: `sudo apt-get install python3-tk`
  - macOS: Tkinter is included with Python
  - Windows: Tkinter is included with Python

**Issue: "Resource punkt not found"**
- Solution: Download NLTK data:
  ```bash
  python3 -c "import nltk; nltk.download('punkt')"
  ```

**Issue: "Database is locked"**
- Solution: Close any other instances of the application. SQLite allows only one writer at a time.

**Issue: Import fails with "File not found"**
- Solution: Ensure the file path is correct and the file is readable. Check file permissions.

**Issue: Summary generation is slow**
- Solution: This is normal for very large books (>500 pages). The first summary takes longer; subsequent requests use the cached version.

**Issue: Tests fail with Hypothesis errors**
- Solution: Ensure you have the correct version of Hypothesis installed:
  ```bash
  pip install --upgrade hypothesis>=6.92.0
  ```

### Getting Help

For issues or questions:
1. Check the specification documents in `.kiro/specs/book-reader/`
2. Review the test files for usage examples
3. Check the code comments and docstrings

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

## License

TBD
