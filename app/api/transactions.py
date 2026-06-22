from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.transaction_schema import (
    MonthlySummary,
    TransactionCreate,
    TransactionCreated,
    TransactionOut,
)
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/transactions", tags=["transactions"])
service = TransactionService()


@router.post("", response_model=TransactionCreated, status_code=201)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    try:
        txn = service.create_transaction(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TransactionCreated(transaction_id=txn.id)


@router.get("", response_model=list[TransactionOut])
def list_transactions(user_id: int, db: Session = Depends(get_db)):
    return service.list_transactions(db, user_id)


@router.get("/monthly-summary", response_model=MonthlySummary)
def monthly_summary(user_id: int, month: str, db: Session = Depends(get_db)):
    year, mon = int(month[0:4]), int(month[5:7])
    result = service.monthly_summary(db, user_id, year, mon)
    return MonthlySummary(
        user_id=user_id,
        month=month,
        total_spent=result["total_spent"],
        category_breakdown=result["breakdown"],
    )
