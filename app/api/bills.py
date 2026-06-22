from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.bill import Bill
from app.schemas.bill_schema import BillCreate, BillCreated, BillOut

router = APIRouter(prefix="/bills", tags=["bills"])


@router.post("", response_model=BillCreated, status_code=201)
def create_bill(data: BillCreate, db: Session = Depends(get_db)):
    bill = Bill(**data.model_dump())
    db.add(bill)
    db.commit()
    db.refresh(bill)
    return BillCreated(bill_id=bill.id)


@router.get("", response_model=list[BillOut])
def list_bills(user_id: int, db: Session = Depends(get_db)):
    return db.query(Bill).filter(Bill.user_id == user_id).all()


@router.patch("/{bill_id}/deactivate", response_model=BillOut)
def deactivate_bill(bill_id: int, db: Session = Depends(get_db)):
    bill = db.get(Bill, bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    bill.is_active = False
    db.commit()
    db.refresh(bill)
    return bill
