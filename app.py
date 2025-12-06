"""
Book Reader Application - Tkinter Frontend

This module implements the graphical user interface for the Book Reader System
using Tkinter. It provides functionality for importing, viewing, searching,
and summarizing books.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from typing import Optional, List
from datetime import datetime

from src.database import DatabaseRepository
from src.book_manager import BookManager
from src.summarizer import SummarizationEngine
from src.models import BookMetadata


class BookReaderApp:
    """
    Main application class for the Book Reader GUI.
    
    Provides a user interface for managing books, generating summaries,
    and searching the library.
    """
    
    def __init__(self, root: tk.Tk, db_path: str = "books.db"):
        """
        Initialize the Book Reader application.
        
        Args:
            root: The Tkinter root window
            db_path: Path to the SQLite database file
        """
        self.root = root
        self.root.title("Book Reader")
        self.root.geometry("1200x700")
        
        # Initialize backend components
        self.db = DatabaseRepository(db_path)
        self.book_manager = BookManager(self.db)
        self.summarizer = SummarizationEngine(self.db)
        
        # Track current selection
        self.current_book_id: Optional[int] = None
        
        # Setup UI
        self.setup_ui()
        
        # Load initial book list
        self.refresh_book_list()
    
    def setup_ui(self) -> None:
        """
        Set up the main user interface layout.
        
        Creates menu bar, book list panel, and content display panel.
        """
        # Create menu bar
        self._create_menu_bar()
        
        # Create main container with two panels
        main_container = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left panel: Book list
        left_panel = self._create_book_list_panel()
        main_container.add(left_panel, weight=1)
        
        # Right panel: Content display
        right_panel = self._create_content_panel()
        main_container.add(right_panel, weight=3)
    
    def _create_menu_bar(self) -> None:
        """Create the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Import Book", command=self.on_import_book)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
    
    def _create_book_list_panel(self) -> ttk.Frame:
        """
        Create the left panel with book list and search functionality.
        
        Returns:
            Frame containing the book list panel
        """
        panel = ttk.Frame(self.root)
        
        # Title
        title_label = ttk.Label(panel, text="My Library", font=("Arial", 14, "bold"))
        title_label.pack(pady=(5, 10))
        
        # Search frame
        search_frame = ttk.Frame(panel)
        search_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.search_entry = ttk.Entry(search_frame)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.search_entry.bind('<Return>', lambda e: self.on_search())
        
        search_button = ttk.Button(search_frame, text="Search", command=self.on_search)
        search_button.pack(side=tk.LEFT)
        
        clear_button = ttk.Button(search_frame, text="Clear", 
                                  command=lambda: self._clear_search())
        clear_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # Book list with scrollbar
        list_frame = ttk.Frame(panel)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.book_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                                       font=("Arial", 10))
        self.book_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.book_listbox.bind('<<ListboxSelect>>', self._on_listbox_select)
        
        scrollbar.config(command=self.book_listbox.yview)
        
        # Store book IDs corresponding to listbox items
        self.book_ids: List[int] = []
        
        # Button frame for actions
        button_frame = ttk.Frame(panel)
        button_frame.pack(pady=5, fill=tk.X, padx=5)
        
        # Import button
        import_button = ttk.Button(button_frame, text="Import Book", command=self.on_import_book)
        import_button.pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        
        # Delete button
        delete_button = ttk.Button(button_frame, text="Delete Book", command=self.on_delete_book)
        delete_button.pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        
        return panel
    
    def _create_content_panel(self) -> ttk.Frame:
        """
        Create the right panel with tabbed content and summary display.
        
        Returns:
            Frame containing the content panel
        """
        panel = ttk.Frame(self.root)
        
        # Book title label
        self.book_title_label = ttk.Label(panel, text="Select a book to view",
                                         font=("Arial", 16, "bold"), wraplength=700)
        self.book_title_label.pack(pady=10)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(panel)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Content tab
        content_frame = ttk.Frame(self.notebook)
        self.notebook.add(content_frame, text="Content")
        
        self.content_text = scrolledtext.ScrolledText(content_frame, wrap=tk.WORD,
                                                      font=("Arial", 11), state=tk.DISABLED)
        self.content_text.pack(fill=tk.BOTH, expand=True)
        
        # Summary tab
        summary_frame = ttk.Frame(self.notebook)
        self.notebook.add(summary_frame, text="Summary")
        
        # Summary controls
        summary_controls = ttk.Frame(summary_frame)
        summary_controls.pack(fill=tk.X, padx=5, pady=5)
        
        self.generate_summary_button = ttk.Button(summary_controls, 
                                                  text="Generate Summary",
                                                  command=self.on_generate_summary)
        self.generate_summary_button.pack(side=tk.LEFT, padx=5)
        
        self.regenerate_summary_button = ttk.Button(summary_controls,
                                                    text="Regenerate Summary",
                                                    command=self.on_regenerate_summary)
        self.regenerate_summary_button.pack(side=tk.LEFT, padx=5)
        
        # Summary text
        self.summary_text = scrolledtext.ScrolledText(summary_frame, wrap=tk.WORD,
                                                      font=("Arial", 11), state=tk.DISABLED)
        self.summary_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        return panel
    
    def refresh_book_list(self, books: Optional[List[BookMetadata]] = None) -> None:
        """
        Refresh the book list display.
        
        Args:
            books: Optional list of books to display. If None, fetches all books.
        """
        # Clear current list
        self.book_listbox.delete(0, tk.END)
        self.book_ids.clear()
        
        # Get books if not provided
        if books is None:
            books = self.book_manager.get_book_list()
        
        # Check for empty library
        if not books:
            self.book_listbox.insert(tk.END, "No books in library")
            self.book_listbox.config(state=tk.DISABLED)
            return
        
        self.book_listbox.config(state=tk.NORMAL)
        
        # Populate list
        for book in books:
            display_text = f"{book.title} - {book.author}"
            self.book_listbox.insert(tk.END, display_text)
            self.book_ids.append(book.id)
    
    def _on_listbox_select(self, event) -> None:
        """Handle book selection from listbox."""
        selection = self.book_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(self.book_ids):
                book_id = self.book_ids[index]
                self.on_select_book(book_id)
    
    def on_select_book(self, book_id: int) -> None:
        """
        Handle book selection event.
        
        Loads and displays the selected book's content and summary.
        
        Args:
            book_id: The ID of the selected book
        """
        self.current_book_id = book_id
        
        # Get book data
        book_data = self.db.get_book(book_id)
        if not book_data:
            self.show_error("Book not found")
            return
        
        # Update title
        self.book_title_label.config(text=f"{book_data['title']} by {book_data['author']}")
        
        # Display content
        self.display_book_content(book_data['content'])
        
        # Display summary if exists
        summary_data = self.db.get_summary(book_id)
        if summary_data:
            self.display_summary(summary_data['summary_text'])
        else:
            self._clear_summary_display()
    
    def display_book_content(self, content: str) -> None:
        """
        Display book content in the content tab.
        
        Args:
            content: The book content to display
        """
        self.content_text.config(state=tk.NORMAL)
        self.content_text.delete(1.0, tk.END)
        self.content_text.insert(1.0, content)
        self.content_text.config(state=tk.DISABLED)
    
    def display_summary(self, summary: str) -> None:
        """
        Display summary in the summary tab.
        
        Args:
            summary: The summary text to display
        """
        self.summary_text.config(state=tk.NORMAL)
        self.summary_text.delete(1.0, tk.END)
        self.summary_text.insert(1.0, summary)
        self.summary_text.config(state=tk.DISABLED)
    
    def _clear_summary_display(self) -> None:
        """Clear the summary display and show placeholder text."""
        self.summary_text.config(state=tk.NORMAL)
        self.summary_text.delete(1.0, tk.END)
        self.summary_text.insert(1.0, "No summary available. Click 'Generate Summary' to create one.")
        self.summary_text.config(state=tk.DISABLED)
    
    def on_import_book(self) -> None:
        """
        Handle book import action.
        
        Opens a dialog for selecting a file and entering metadata,
        then imports the book into the library.
        """
        # Create import dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Import Book")
        dialog.geometry("500x250")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # File selection
        file_frame = ttk.Frame(dialog)
        file_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(file_frame, text="File:").pack(side=tk.LEFT)
        file_path_var = tk.StringVar()
        file_entry = ttk.Entry(file_frame, textvariable=file_path_var, width=40)
        file_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        def browse_file():
            filename = filedialog.askopenfilename(
                title="Select Book File",
                filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
            )
            if filename:
                file_path_var.set(filename)
        
        ttk.Button(file_frame, text="Browse", command=browse_file).pack(side=tk.LEFT)
        
        # Title input
        title_frame = ttk.Frame(dialog)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(title_frame, text="Title:").pack(side=tk.LEFT)
        title_var = tk.StringVar()
        title_entry = ttk.Entry(title_frame, textvariable=title_var, width=50)
        title_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # Author input
        author_frame = ttk.Frame(dialog)
        author_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(author_frame, text="Author:").pack(side=tk.LEFT)
        author_var = tk.StringVar()
        author_entry = ttk.Entry(author_frame, textvariable=author_var, width=50)
        author_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # Progress label
        progress_label = ttk.Label(dialog, text="", foreground="blue")
        progress_label.pack(pady=5)
        
        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=20)
        
        def do_import():
            file_path = file_path_var.get()
            title = title_var.get().strip()
            author = author_var.get().strip()
            
            # Validate inputs
            if not file_path:
                messagebox.showerror("Error", "Please select a file", parent=dialog)
                return
            
            if not title:
                messagebox.showerror("Error", "Please enter a title", parent=dialog)
                return
            
            if not author:
                messagebox.showerror("Error", "Please enter an author", parent=dialog)
                return
            
            # Show progress
            self.show_progress("Importing book...", progress_label)
            dialog.update()
            
            # Import book
            result = self.book_manager.import_book(file_path, title, author)
            
            if result.success:
                messagebox.showinfo("Success", 
                                   f"Book '{title}' imported successfully!",
                                   parent=dialog)
                dialog.destroy()
                self.refresh_book_list()
            else:
                progress_label.config(text="")
                self.show_error(f"Import failed: {result.error}", parent=dialog)
        
        ttk.Button(button_frame, text="Import", command=do_import).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def on_generate_summary(self) -> None:
        """
        Handle summary generation action.
        
        Generates a summary for the currently selected book.
        """
        if self.current_book_id is None:
            self.show_error("Please select a book first")
            return
        
        # Get book content
        content = self.book_manager.get_book_content(self.current_book_id)
        if not content:
            self.show_error("Could not load book content")
            return
        
        # Show progress
        self.show_progress("Generating summary...")
        self.root.update()
        
        try:
            # Generate summary
            summary = self.summarizer.generate_summary(self.current_book_id, content)
            
            # Display summary
            self.display_summary(summary)
            
            # Switch to summary tab
            self.notebook.select(1)
            
            messagebox.showinfo("Success", "Summary generated successfully!")
        except Exception as e:
            self.show_error(f"Failed to generate summary: {str(e)}")
    
    def on_regenerate_summary(self) -> None:
        """
        Handle summary regeneration action.
        
        Regenerates the summary for the currently selected book.
        """
        if self.current_book_id is None:
            self.show_error("Please select a book first")
            return
        
        # Get book content
        content = self.book_manager.get_book_content(self.current_book_id)
        if not content:
            self.show_error("Could not load book content")
            return
        
        # Show progress
        self.show_progress("Regenerating summary...")
        self.root.update()
        
        try:
            # Regenerate summary
            summary = self.summarizer.generate_summary(
                self.current_book_id, content, force_regenerate=True
            )
            
            # Display summary
            self.display_summary(summary)
            
            # Switch to summary tab
            self.notebook.select(1)
            
            messagebox.showinfo("Success", "Summary regenerated successfully!")
        except Exception as e:
            self.show_error(f"Failed to regenerate summary: {str(e)}")
    
    def on_delete_book(self) -> None:
        """
        Handle book deletion action.
        
        Deletes the currently selected book after confirmation.
        """
        if self.current_book_id is None:
            self.show_error("Please select a book first")
            return
        
        # Get book info for confirmation
        book_data = self.db.get_book(self.current_book_id)
        if not book_data:
            self.show_error("Book not found")
            return
        
        # Confirm deletion
        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to delete '{book_data['title']}' by {book_data['author']}?\n\n"
            "This will also delete any associated summaries."
        )
        
        if not confirm:
            return
        
        # Delete book
        result = self.book_manager.delete_book(self.current_book_id)
        
        if result.success:
            messagebox.showinfo("Success", "Book deleted successfully!")
            self.current_book_id = None
            self.book_title_label.config(text="Select a book to view")
            self.content_text.config(state=tk.NORMAL)
            self.content_text.delete(1.0, tk.END)
            self.content_text.config(state=tk.DISABLED)
            self._clear_summary_display()
            self.refresh_book_list()
        else:
            self.show_error(f"Failed to delete book: {result.error}")
    
    def on_search(self) -> None:
        """
        Handle search action.
        
        Searches for books matching the query and updates the book list.
        """
        query = self.search_entry.get().strip()
        
        if not query:
            # Empty query - show all books
            self.refresh_book_list()
            return
        
        # Search books
        results = self.book_manager.search_books(query)
        
        if not results:
            # Show "no results" message
            self.book_listbox.delete(0, tk.END)
            self.book_ids.clear()
            self.book_listbox.insert(tk.END, f"No results found for '{query}'")
            self.book_listbox.config(state=tk.DISABLED)
        else:
            # Display results
            self.refresh_book_list(results)
    
    def _clear_search(self) -> None:
        """Clear the search field and refresh the full book list."""
        self.search_entry.delete(0, tk.END)
        self.refresh_book_list()
    
    def show_error(self, message: str, parent=None) -> None:
        """
        Display an error message dialog.
        
        Args:
            message: The error message to display
            parent: Optional parent window for the dialog
        """
        if parent is None:
            parent = self.root
        messagebox.showerror("Error", message, parent=parent)
    
    def show_progress(self, message: str, label: Optional[ttk.Label] = None) -> None:
        """
        Display a progress indicator message.
        
        Args:
            message: The progress message to display
            label: Optional label widget to update. If None, shows in status area.
        """
        if label:
            label.config(text=message)
        else:
            # Could implement a status bar here
            # For now, just update the window title temporarily
            original_title = self.root.title()
            self.root.title(f"{original_title} - {message}")
            self.root.after(2000, lambda: self.root.title(original_title))


def run_app(db_path: str = "books.db"):
    """
    Run the Book Reader application.
    
    Args:
        db_path: Path to the SQLite database file
    """
    root = tk.Tk()
    app = BookReaderApp(root, db_path)
    root.mainloop()


if __name__ == "__main__":
    run_app()
