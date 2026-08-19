from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.connection import get_db
from core.models import User
from core.schemas import BookCreate, BookUpdate, BookResponse
from services.book_service import BookService
from ui.web.api.deps import get_current_librarian, get_current_user

router = APIRouter(prefix="/api/books", tags=["Books"])

@router.get("", response_model=List[BookResponse])
def get_books(
    q: Optional[str] = "",
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    book_service = BookService(db)
    return book_service.search_books(query=q, skip=skip, limit=limit)


@router.get("/{book_id}", response_model=BookResponse)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book_service = BookService(db)
    return book_service.get_book_by_id(book_id)


@router.post("", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(
    book_in: BookCreate,
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    book_service = BookService(db)
    return book_service.create_book(book_in)


@router.put("/{book_id}", response_model=BookResponse)
def update_book(
    book_id: int,
    book_in: BookUpdate,
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    book_service = BookService(db)
    return book_service.update_book(book_id, book_in)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    book_service = BookService(db)
    book_service.delete_book(book_id)
    return None
