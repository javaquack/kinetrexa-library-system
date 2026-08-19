import datetime
import math
from sqlalchemy.orm import Session
from config.settings import settings
from core.models import Book, User, Transaction, Fine, TransactionStatus, FineStatus, UserStatus, UserRole
from core.exceptions import (
    EntityNotFoundException, BookNotAvailableException,
    BorrowLimitExceededException, AccountSuspendedException,
    ActiveFinesException, ValidationException
)
from repository.book_repo import BookRepository
from repository.user_repo import UserRepository
from repository.transaction_repo import TransactionRepository, FineRepository

class LibraryService:
    def __init__(self, db: Session):
        self.db = db
        self.book_repo = BookRepository(db)
        self.user_repo = UserRepository(db)
        self.trans_repo = TransactionRepository(db)
        self.fine_repo = FineRepository(db)

    def borrow_book(self, user_id: int, book_id: int) -> Transaction:
        user = self.user_repo.get_by_id(user_id)
        if not user:
            raise EntityNotFoundException(f"User with ID {user_id} not found")
        
        # 1. Verify user status
        if user.status == UserStatus.SUSPENDED:
            raise AccountSuspendedException("Cannot borrow books: Account is currently suspended.")

        book = self.book_repo.get_by_id(book_id)
        if not book:
            raise EntityNotFoundException(f"Book with ID {book_id} not found")

        # 2. Check for active loan of same book by this user
        existing_loan = self.trans_repo.get_active_borrow_by_book_and_user(book_id, user_id)
        if existing_loan:
            raise ValidationException("You are already borrowing a copy of this book.")

        # 3. Check book availability
        if book.available_copies <= 0:
            raise BookNotAvailableException(f"No copies of '{book.title}' are currently available.")

        # 4. Check active borrow count
        active_loans = self.trans_repo.get_active_borrows_by_user(user_id)
        if len(active_loans) >= settings.MAX_BORROW_LIMIT:
            raise BorrowLimitExceededException(
                f"Cannot borrow book. You have reached the limit of {settings.MAX_BORROW_LIMIT} active borrows."
            )

        # 5. Check for unpaid fines
        total_fines = self.fine_repo.get_total_unpaid_fines_by_user(user_id)
        if total_fines > 0:
            raise ActiveFinesException(
                f"Cannot borrow book. You have ${total_fines:.2f} in unpaid fines."
            )

        # Create Transaction
        borrow_date = datetime.datetime.utcnow()
        due_date = borrow_date + datetime.timedelta(days=settings.DEFAULT_BORROW_DURATION_DAYS)
        
        transaction = Transaction(
            user_id=user_id,
            book_id=book_id,
            borrow_date=borrow_date,
            due_date=due_date,
            status=TransactionStatus.BORROWED
        )
        
        # Adjust book stock
        book.available_copies -= 1
        self.book_repo.update(book)
        
        return self.trans_repo.create(transaction)

    def return_book(self, user_id: int, book_id: int) -> Transaction:
        transaction = self.trans_repo.get_active_borrow_by_book_and_user(book_id, user_id)
        if not transaction:
            raise EntityNotFoundException("No active borrowing record found for this book and user.")

        return_date = datetime.datetime.utcnow()
        transaction.return_date = return_date
        transaction.status = TransactionStatus.RETURNED

        # Calculate fine if overdue
        if return_date > transaction.due_date:
            days_overdue = (return_date - transaction.due_date).days
            # Check for partial day overdue
            if days_overdue <= 0 and (return_date > transaction.due_date):
                days_overdue = 1
            
            fine_amount = days_overdue * settings.DAILY_FINE_AMOUNT
            
            # Create fine record if amount > 0
            if fine_amount > 0:
                fine = Fine(
                    transaction_id=transaction.id,
                    amount=fine_amount,
                    paid_status=FineStatus.UNPAID
                )
                self.fine_repo.create(fine)
                # Auto-suspend user if they accumulate overdue fines
                user = self.user_repo.get_by_id(user_id)
                if user:
                    user.status = UserStatus.SUSPENDED
                    self.user_repo.update(user)

        # Restore book stock
        book = self.book_repo.get_by_id(book_id)
        if book:
            book.available_copies = min(book.available_copies + 1, book.total_copies)
            self.book_repo.update(book)

        return self.trans_repo.update(transaction)

    def pay_fine(self, fine_id: int) -> Fine:
        fine = self.fine_repo.get_by_id(fine_id)
        if not fine:
            raise EntityNotFoundException(f"Fine with ID {fine_id} not found")
        
        if fine.paid_status == FineStatus.PAID:
            raise ValidationException("Fine has already been paid.")

        fine.paid_status = FineStatus.PAID
        self.fine_repo.update(fine)

        # Check if user has any remaining unpaid fines or overdue transactions to restore Active status
        transaction = self.trans_repo.get_by_id(fine.transaction_id)
        if transaction:
            user_id = transaction.user_id
            total_unpaid = self.fine_repo.get_total_unpaid_fines_by_user(user_id)
            
            # If all fines are paid, check if they have overdue books. If none, restore account
            if total_unpaid == 0:
                active_borrows = self.trans_repo.get_active_borrows_by_user(user_id)
                now = datetime.datetime.utcnow()
                has_overdues = any(b.due_date < now for b in active_borrows)
                
                if not has_overdues:
                    user = self.user_repo.get_by_id(user_id)
                    if user and user.status == UserStatus.SUSPENDED:
                        user.status = UserStatus.ACTIVE
                        self.user_repo.update(user)

        return fine

    def check_and_update_overdue_loans(self) -> int:
        """Batch process: check all active borrows, mark as overdue if needed, and compute/update fines."""
        now = datetime.datetime.utcnow()
        active_loans = self.db.query(Transaction).filter(
            Transaction.status.in_([TransactionStatus.BORROWED, TransactionStatus.OVERDUE]),
            Transaction.return_date == None
        ).all()

        updated_count = 0
        for loan in active_loans:
            if loan.due_date < now:
                # Mark status as overdue
                if loan.status != TransactionStatus.OVERDUE:
                    loan.status = TransactionStatus.OVERDUE
                    self.trans_repo.update(loan)
                    updated_count += 1
                
                # Suspend user
                user = self.user_repo.get_by_id(loan.user_id)
                if user and user.status != UserStatus.SUSPENDED:
                    user.status = UserStatus.SUSPENDED
                    self.user_repo.update(user)

                # Calculate current fine
                days_overdue = (now - loan.due_date).days
                if days_overdue <= 0:
                    days_overdue = 1
                
                current_fine_amount = days_overdue * settings.DAILY_FINE_AMOUNT
                
                # Check if fine already exists
                fine = self.fine_repo.db.query(Fine).filter(Fine.transaction_id == loan.id).first()
                if fine:
                    if fine.paid_status == FineStatus.UNPAID and fine.amount != current_fine_amount:
                        fine.amount = current_fine_amount
                        self.fine_repo.update(fine)
                else:
                    new_fine = Fine(
                        transaction_id=loan.id,
                        amount=current_fine_amount,
                        paid_status=FineStatus.UNPAID
                    )
                    self.fine_repo.create(new_fine)
                    
        return updated_count

    def get_dashboard_stats(self) -> dict:
        total_books = self.db.query(Book).count()
        
        # Available books sum
        available_books = self.db.query(Book).with_entities(Book.available_copies).all()
        available_books_sum = sum(b[0] for b in available_books)
        
        total_members = self.db.query(User).filter(User.role == UserRole.MEMBER).count()
        
        active_borrows = self.db.query(Transaction).filter(
            Transaction.status.in_([TransactionStatus.BORROWED, TransactionStatus.OVERDUE])
        ).count()
        
        overdue_loans = self.db.query(Transaction).filter(
            Transaction.status == TransactionStatus.OVERDUE
        ).count()
        
        unpaid_fines_sum = self.db.query(Fine).filter(Fine.paid_status == FineStatus.UNPAID).all()
        total_unpaid_fines = sum(f.amount for f in unpaid_fines_sum)

        return {
            "total_books": total_books,
            "available_books": available_books_sum,
            "total_members": total_members,
            "active_borrows": active_borrows,
            "overdue_loans": overdue_loans,
            "total_unpaid_fines": total_unpaid_fines
        }
