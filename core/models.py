import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Enum
from sqlalchemy.orm import relationship
from database.base import Base

class UserRole:
    LIBRARIAN = "Librarian"
    MEMBER = "Member"

class UserStatus:
    ACTIVE = "Active"
    SUSPENDED = "Suspended"

class TransactionStatus:
    BORROWED = "Borrowed"
    RETURNED = "Returned"
    OVERDUE = "Overdue"

class FineStatus:
    UNPAID = "Unpaid"
    PAID = "Paid"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, default=UserRole.MEMBER, nullable=False)
    joined_date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    status = Column(String, default=UserStatus.ACTIVE, nullable=False)

    # Relationships
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}', role='{self.role}', status='{self.status}')>"


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, autoincrement=True)
    isbn = Column(String, unique=True, nullable=False, index=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)
    publisher = Column(String, nullable=True)
    year = Column(Integer, nullable=True)
    genre = Column(String, nullable=True)
    total_copies = Column(Integer, default=1, nullable=False)
    available_copies = Column(Integer, default=1, nullable=False)
    shelf_location = Column(String, nullable=True)

    # Relationships
    transactions = relationship("Transaction", back_populates="book", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Book(id={self.id}, title='{self.title}', isbn='{self.isbn}', available={self.available_copies}/{self.total_copies})>"


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    borrow_date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    due_date = Column(DateTime, nullable=False)
    return_date = Column(DateTime, nullable=True)
    status = Column(String, default=TransactionStatus.BORROWED, nullable=False)

    # Relationships
    user = relationship("User", back_populates="transactions")
    book = relationship("Book", back_populates="transactions")
    fine = relationship("Fine", uselist=False, back_populates="transaction", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Transaction(id={self.id}, user_id={self.user_id}, book_id={self.book_id}, status='{self.status}')>"


class Fine(Base):
    __tablename__ = "fines"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    paid_status = Column(String, default=FineStatus.UNPAID, nullable=False)
    created_date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="fine")

    def __repr__(self):
        return f"<Fine(id={self.id}, transaction_id={self.transaction_id}, amount={self.amount}, status='{self.paid_status}')>"
