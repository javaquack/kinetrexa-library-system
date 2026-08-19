from typing import List, Optional
from sqlalchemy.orm import Session
from core.models import Book
from core.exceptions import EntityNotFoundException, DuplicateEntityException, ValidationException
from core.schemas import BookCreate, BookUpdate
from repository.book_repo import BookRepository

class BookService:
    def __init__(self, db: Session):
        self.book_repo = BookRepository(db)

    def get_book_by_id(self, book_id: int) -> Book:
        book = self.book_repo.get_by_id(book_id)
        if not book:
            raise EntityNotFoundException(f"Book with ID {book_id} not found")
        return book

    def get_book_by_isbn(self, isbn: str) -> Book:
        book = self.book_repo.get_by_isbn(isbn)
        if not book:
            raise EntityNotFoundException(f"Book with ISBN {isbn} not found")
        return book

    def search_books(self, query: str = "", skip: int = 0, limit: int = 100) -> List[Book]:
        return self.book_repo.search_books(query=query, skip=skip, limit=limit)

    def create_book(self, book_in: BookCreate) -> Book:
        existing = self.book_repo.get_by_isbn(book_in.isbn)
        if existing:
            raise DuplicateEntityException(f"Book with ISBN {book_in.isbn} already exists")
        
        book = Book(
            isbn=book_in.isbn,
            title=book_in.title,
            author=book_in.author,
            publisher=book_in.publisher,
            year=book_in.year,
            genre=book_in.genre,
            total_copies=book_in.total_copies,
            available_copies=book_in.total_copies,  # Initially all copies are available
            shelf_location=book_in.shelf_location
        )
        return self.book_repo.create(book)

    def update_book(self, book_id: int, book_in: BookUpdate) -> Book:
        book = self.get_book_by_id(book_id)
        
        update_data = book_in.model_dump(exclude_unset=True)
        
        if "total_copies" in update_data:
            new_total = update_data["total_copies"]
            borrowed_copies = book.total_copies - book.available_copies
            if new_total < borrowed_copies:
                raise ValidationException(
                    f"Cannot reduce total copies to {new_total}. "
                    f"There are currently {borrowed_copies} copies of this book checked out."
                )
            # Adjust available copies based on change in total copies
            book.available_copies = book.available_copies + (new_total - book.total_copies)
            book.total_copies = new_total

        # Apply other updates
        for field, value in update_data.items():
            if field != "total_copies":
                setattr(book, field, value)
                
        return self.book_repo.update(book)

    def delete_book(self, book_id: int) -> None:
        book = self.get_book_by_id(book_id)
        
        # Check if copies are currently borrowed
        borrowed = book.total_copies - book.available_copies
        if borrowed > 0:
            raise ValidationException(
                f"Cannot delete book. There are currently {borrowed} copies checked out."
            )
            
        self.book_repo.delete(book)
