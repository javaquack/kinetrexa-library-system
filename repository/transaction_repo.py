import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from core.models import Transaction, Fine, TransactionStatus, FineStatus
from repository.base import BaseRepository

class TransactionRepository(BaseRepository[Transaction]):
    def __init__(self, db: Session):
        super().__init__(Transaction, db)

    def get_active_borrows_by_user(self, user_id: int) -> List[Transaction]:
        return (
            self.db.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.status.in_([TransactionStatus.BORROWED, TransactionStatus.OVERDUE])
            )
            .all()
        )

    def get_active_borrow_by_book_and_user(self, book_id: int, user_id: int) -> Optional[Transaction]:
        return (
            self.db.query(Transaction)
            .filter(
                Transaction.book_id == book_id,
                Transaction.user_id == user_id,
                Transaction.status.in_([TransactionStatus.BORROWED, TransactionStatus.OVERDUE])
            )
            .first()
        )

    def get_overdue_transactions(self) -> List[Transaction]:
        now = datetime.datetime.utcnow()
        return (
            self.db.query(Transaction)
            .filter(
                Transaction.due_date < now,
                Transaction.status == TransactionStatus.BORROWED
            )
            .all()
        )

    def get_transactions_by_user(self, user_id: int) -> List[Transaction]:
        return (
            self.db.query(Transaction)
            .filter(Transaction.user_id == user_id)
            .order_by(Transaction.borrow_date.desc())
            .all()
        )


class FineRepository(BaseRepository[Fine]):
    def __init__(self, db: Session):
        super().__init__(Fine, db)

    def get_unpaid_fines_by_user(self, user_id: int) -> List[Fine]:
        return (
            self.db.query(Fine)
            .join(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Fine.paid_status == FineStatus.UNPAID
            )
            .all()
        )

    def get_total_unpaid_fines_by_user(self, user_id: int) -> float:
        fines = self.get_unpaid_fines_by_user(user_id)
        return sum(f.amount for f in fines)
