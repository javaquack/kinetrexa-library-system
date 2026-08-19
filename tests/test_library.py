import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.base import Base
from core.models import User, Book, Transaction, Fine, UserRole, UserStatus, TransactionStatus, FineStatus
from core.exceptions import (
    AccountSuspendedException, BookNotAvailableException,
    BorrowLimitExceededException, ActiveFinesException,
    ValidationException, EntityNotFoundException
)
from services.auth_service import AuthService
from services.book_service import BookService
from services.library_service import LibraryService
from core.schemas import BookCreate, BookUpdate

@pytest.fixture(name="db")
def db_fixture():
    """Create an in-memory database and session for testing."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionClass = sessionmaker(bind=engine)
    session = SessionClass()
    try:
        yield session
    finally:
        session.close()

def test_password_hashing():
    """Verify password hashing and verification match."""
    password = "secretpassword123"
    hashed = AuthService.hash_password(password)
    
    assert hashed != password
    assert AuthService.verify_password(password, hashed) is True
    assert AuthService.verify_password("wrongpassword", hashed) is False

def test_book_crud(db):
    """Test Book registration and update constraints."""
    book_service = BookService(db)
    
    # 1. Create
    book_in = BookCreate(
        isbn="978-0132350884",
        title="Clean Code",
        author="Robert C. Martin",
        publisher="Prentice Hall",
        year=2008,
        genre="Software Engineering",
        total_copies=3,
        shelf_location="A-12"
    )
    book = book_service.create_book(book_in)
    
    assert book.id is not None
    assert book.isbn == "9780132350884"  # Check validator stripped dashes
    assert book.available_copies == 3
    
    # 2. Update copies
    update_in = BookUpdate(total_copies=5)
    updated_book = book_service.update_book(book.id, update_in)
    assert updated_book.total_copies == 5
    assert updated_book.available_copies == 5
    
    # 3. Retrieve
    retrieved = book_service.get_book_by_id(book.id)
    assert retrieved.title == "Clean Code"

def test_borrow_limits_and_rules(db):
    """Verify borrowing check policies (available stock, duplicate block, limits)."""
    # Setup user and book
    user = User(
        name="John Doe",
        email="john@library.com",
        password_hash="somehash",
        role=UserRole.MEMBER,
        status=UserStatus.ACTIVE
    )
    db.add(user)
    
    book = Book(
        isbn="9780132350884",
        title="Clean Code",
        author="Robert C. Martin",
        total_copies=1,
        available_copies=1
    )
    db.add(book)
    db.commit()
    
    lib_service = LibraryService(db)
    
    # 1. Successful borrow
    tx = lib_service.borrow_book(user.id, book.id)
    assert tx.id is not None
    assert book.available_copies == 0
    assert tx.status == TransactionStatus.BORROWED
    
    # 2. Try to borrow same book again (Duplicate check)
    with pytest.raises(ValidationException):
        lib_service.borrow_book(user.id, book.id)
        
    # 3. Try to borrow when stock is 0
    book2 = Book(
        isbn="9780132350885",
        title="Refactoring",
        author="Martin Fowler",
        total_copies=0,
        available_copies=0
    )
    db.add(book2)
    db.commit()
    
    with pytest.raises(BookNotAvailableException):
        lib_service.borrow_book(user.id, book2.id)

def test_user_limit_exceeded(db):
    """Test that a user cannot borrow beyond MAX_BORROW_LIMIT (5)."""
    user = User(
        name="Limit Tester",
        email="limit@library.com",
        password_hash="somehash",
        role=UserRole.MEMBER,
        status=UserStatus.ACTIVE
    )
    db.add(user)
    
    books = []
    for i in range(6):
        b = Book(
            isbn=f"978000000000{i}",
            title=f"Book {i}",
            author="Author",
            total_copies=1,
            available_copies=1
        )
        db.add(b)
        books.append(b)
    db.commit()
    
    lib_service = LibraryService(db)
    
    # Borrow first 5 books
    for i in range(5):
        lib_service.borrow_book(user.id, books[i].id)
        
    # Try borrowing the 6th
    with pytest.raises(BorrowLimitExceededException):
        lib_service.borrow_book(user.id, books[5].id)

def test_overdue_fines_and_account_lock(db):
    """Test return flow, overdue fine generation, account suspension, and fine payment resolution."""
    user = User(
        name="Fines Tester",
        email="fines@library.com",
        password_hash="somehash",
        role=UserRole.MEMBER,
        status=UserStatus.ACTIVE
    )
    db.add(user)
    
    book = Book(
        isbn="9780132350884",
        title="Clean Code",
        author="Robert C. Martin",
        total_copies=1,
        available_copies=1
    )
    db.add(book)
    db.commit()
    
    lib_service = LibraryService(db)
    
    # 1. Borrow Book
    tx = lib_service.borrow_book(user.id, book.id)
    
    # Simulate Overdue by manually modifying the transaction due date to 5 days ago
    tx.due_date = datetime.datetime.utcnow() - datetime.timedelta(days=5)
    db.commit()
    
    # 2. Return Book (should trigger fine and suspension)
    lib_service.return_book(user.id, book.id)
    
    # Check fine created
    assert tx.fine is not None
    assert tx.fine.amount == 5 * 1.0  # 5 days overdue * $1.00 daily fine
    assert tx.fine.paid_status == FineStatus.UNPAID
    
    # Verify user account suspended
    db.refresh(user)
    assert user.status == UserStatus.SUSPENDED
    
    # 3. Trying to borrow again should be blocked by active fines or suspension
    book2 = Book(
        isbn="9780132350885",
        title="Refactoring",
        author="Martin Fowler",
        total_copies=1,
        available_copies=1
    )
    db.add(book2)
    db.commit()
    
    with pytest.raises(AccountSuspendedException):
        lib_service.borrow_book(user.id, book2.id)
        
    # 4. Pay the fine
    lib_service.pay_fine(tx.fine.id)
    
    # Verify fine status updated
    assert tx.fine.paid_status == FineStatus.PAID
    
    # Verify user account status restored to Active
    db.refresh(user)
    assert user.status == UserStatus.ACTIVE
    
    # 5. Should now successfully borrow book2
    tx2 = lib_service.borrow_book(user.id, book2.id)
    assert tx2.id is not None
