from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.schemas.transfer import TransferCreate, TransferResponse, TransferResult, DemoTopUp
from app.dependencies import get_current_user
from app.models import User, Transfer
from app.database import get_db
from app.services.transfer_service import transfer_money, demo_top_up

router = APIRouter(tags=["Transfers"])

@router.post("/transfers", response_model=TransferResult)
def create_transfer(transfer: TransferCreate, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    try:
        record_id = transfer_money(db, current_user, transfer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Unable to complete transfer") from exc
    return {"message": "Transfer completed successfully", "transfer_id": record_id}

@router.get("/transfers", response_model=list[TransferResponse])
def get_transfers(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                  current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Transfer).where(Transfer.owner_id == current_user.id)
                      .order_by(Transfer.id.desc()).offset(offset).limit(limit)).all()

@router.post("/accounts/{account_id}/demo-topup", response_model=TransferResult)
def fund_demo_account(account_id: int, funding: DemoTopUp,
                      current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create virtual funds only. No external payment or real money is involved."""
    try:
        record_id = demo_top_up(db, current_user, account_id, funding.amount)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Unable to fund demo account") from exc
    return {"message": "Virtual funds added", "transfer_id": record_id}
