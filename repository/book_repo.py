from typing import List, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session
from core.models import Book
from repository.base import BaseRepository

class BookRepository(BaseRepository[Book]):
    def __init__(self, db: Session):
        super().__init__(Book, db)

    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        return self.db.query(Book).filter(Book.isbn == isbn).first()

    def search_books(self, query: str, skip: int = 0, limit: int = 100) -> List[Book]:
        if not query:
            return self.get_all(skip, limit)
        search_pattern = f"%{query}%"
        return (
            self.db.query(Book)
            .filter(
                or_(
                    Book.title.like(search_pattern),
                    Book.author.like(search_pattern),
                    Book.isbn.like(search_pattern),
                    Book.genre.like(search_pattern),
                )
            )
            .offset(skip)
            .limit(limit)
            .all()
        )
