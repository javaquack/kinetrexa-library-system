import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=50)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    status: str
    joined_date: datetime.datetime

    class Config:
        from_attributes = True


class BookCreate(BaseModel):
    isbn: str = Field(..., min_length=10, max_length=17)
    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    publisher: Optional[str] = Field(None, max_length=255)
    year: Optional[int] = Field(None, ge=0, le=datetime.datetime.now().year + 1)
    genre: Optional[str] = Field(None, max_length=100)
    total_copies: int = Field(1, ge=1)
    shelf_location: Optional[str] = Field(None, max_length=50)

    @field_validator("isbn")
    @classmethod
    def validate_isbn(cls, v: str) -> str:
        # Strip dashes and spaces
        clean_isbn = "".join(v.split()).replace("-", "")
        if not (len(clean_isbn) == 10 or len(clean_isbn) == 13):
            raise ValueError("ISBN must be 10 or 13 digits (excluding dashes and spaces)")
        if not clean_isbn.isdigit() and not (len(clean_isbn) == 10 and clean_isbn[-1].upper() == "X"):
            raise ValueError("ISBN must contain only digits (or end with X for ISBN-10)")
        return clean_isbn

class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    author: Optional[str] = Field(None, min_length=1, max_length=255)
    publisher: Optional[str] = Field(None, max_length=255)
    year: Optional[int] = Field(None, ge=0, le=datetime.datetime.now().year + 1)
    genre: Optional[str] = Field(None, max_length=100)
    total_copies: Optional[int] = Field(None, ge=1)
    shelf_location: Optional[str] = Field(None, max_length=50)

class BookResponse(BaseModel):
    id: int
    isbn: str
    title: str
    author: str
    publisher: Optional[str]
    year: Optional[int]
    genre: Optional[str]
    total_copies: int
    available_copies: int
    shelf_location: Optional[str]

    class Config:
        from_attributes = True


class FineResponse(BaseModel):
    id: int
    transaction_id: int
    amount: float
    paid_status: str
    created_date: datetime.datetime
    book_title: Optional[str] = None
    user_email: Optional[str] = None

    class Config:
        from_attributes = True


class TransactionResponse(BaseModel):
    id: int
    user_id: int
    book_id: int
    borrow_date: datetime.datetime
    due_date: datetime.datetime
    return_date: Optional[datetime.datetime]
    status: str
    book_title: Optional[str] = None
    book_isbn: Optional[str] = None
    user_email: Optional[str] = None
    fine: Optional[FineResponse] = None

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_books: int
    available_books: int
    total_members: int
    active_borrows: int
    overdue_loans: int
    total_unpaid_fines: float
