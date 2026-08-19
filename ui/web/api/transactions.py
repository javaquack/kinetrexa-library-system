from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.connection import get_db
from core.models import User, Transaction, Fine, UserRole
from core.schemas import TransactionResponse, FineResponse, DashboardStats
from services.library_service import LibraryService
from ui.web.api.deps import get_current_user, get_current_active_user, get_current_librarian

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])

def map_transaction(tx: Transaction) -> dict:
    return {
        "id": tx.id,
        "user_id": tx.user_id,
        "book_id": tx.book_id,
        "borrow_date": tx.borrow_date,
        "due_date": tx.due_date,
        "return_date": tx.return_date,
        "status": tx.status,
        "book_title": tx.book.title if tx.book else "Unknown Book",
        "book_isbn": tx.book.isbn if tx.book else "Unknown ISBN",
        "user_email": tx.user.email if tx.user else "Unknown User",
        "fine": {
            "id": tx.fine.id,
            "transaction_id": tx.fine.transaction_id,
            "amount": tx.fine.amount,
            "paid_status": tx.fine.paid_status,
            "created_date": tx.fine.created_date,
            "book_title": tx.book.title if tx.book else None,
            "user_email": tx.user.email if tx.user else None
        } if tx.fine else None
    }

def map_fine(f: Fine) -> dict:
    return {
        "id": f.id,
        "transaction_id": f.transaction_id,
        "amount": f.amount,
        "paid_status": f.paid_status,
        "created_date": f.created_date,
        "book_title": f.transaction.book.title if f.transaction and f.transaction.book else "Unknown Book",
        "user_email": f.transaction.user.email if f.transaction and f.transaction.user else "Unknown User"
    }


@router.post("/borrow/{book_id}", response_model=TransactionResponse)
def borrow_book(
    book_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    tx = lib_service.borrow_book(user_id=current_user.id, book_id=book_id)
    return map_transaction(tx)


@router.post("/return/{book_id}", response_model=TransactionResponse)
def return_book(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    tx = lib_service.return_book(user_id=current_user.id, book_id=book_id)
    return map_transaction(tx)


@router.post("/fines/pay/{fine_id}", response_model=FineResponse)
def pay_fine(
    fine_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    fine = lib_service.pay_fine(fine_id=fine_id)
    return map_fine(fine)


@router.get("/history", response_model=List[TransactionResponse])
def get_user_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    txs = lib_service.trans_repo.get_transactions_by_user(user_id=current_user.id)
    return [map_transaction(t) for t in txs]


@router.get("/all-history", response_model=List[TransactionResponse])
def get_all_history(
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    txs = lib_service.trans_repo.get_all()
    # Return sorted by borrow date descending
    txs.sort(key=lambda x: x.borrow_date, reverse=True)
    return [map_transaction(t) for t in txs]


@router.get("/unpaid-fines", response_model=List[FineResponse])
def get_user_unpaid_fines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    fines = lib_service.fine_repo.get_unpaid_fines_by_user(user_id=current_user.id)
    return [map_fine(f) for f in fines]


@router.get("/all-fines", response_model=List[FineResponse])
def get_all_fines(
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    fines = lib_service.fine_repo.get_all()
    fines.sort(key=lambda x: x.created_date, reverse=True)
    return [map_fine(f) for f in fines]


@router.post("/overdue/trigger")
def trigger_overdue_check(
    current_user: User = Depends(get_current_user), # Any registered user can trigger, or Librarian only
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    count = lib_service.check_and_update_overdue_loans()
    return {"message": "Overdue check completed.", "updated_records": count}


@router.get("/dashboard-stats", response_model=DashboardStats)
def get_stats(
    current_user: User = Depends(get_current_librarian),
    db: Session = Depends(get_db)
):
    lib_service = LibraryService(db)
    return lib_service.get_dashboard_stats()
