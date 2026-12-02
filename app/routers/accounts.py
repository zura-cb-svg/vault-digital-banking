from fastapi import APIRouter, Depends, HTTPException
from app.schemas.account import AccountCreate, AccountResponse, AccountUpdate
from app.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.account import Account
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from decimal import Decimal

router = APIRouter(tags=["Accounts"])

@router.post("/accounts", response_model=AccountResponse, status_code=201)
def create_account(account_data: AccountCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    new_account = Account(
        name=account_data.name,
        owner_id=current_user.id,
        balance=Decimal("0.00"),
        currency="GEL",
    )
    try:
       db.add(new_account)
       db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Unable to create account")
    db.refresh(new_account)
    return new_account



@router.get("/accounts", response_model=list[AccountResponse])
def get_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accounts = db.scalars(
        select(Account).where(Account.owner_id == current_user.id).order_by(Account.id)
    ).all()

    return accounts

@router.get("/accounts/{account_id}", response_model=AccountResponse)
def get_account(account_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    search_acc = db.scalar(select(Account).where(Account.id == account_id, Account.owner_id == current_user.id))
    if not search_acc:
        raise HTTPException(status_code=404, detail="Account not found")
    return search_acc


@router.patch("/accounts/{account_id}", response_model=AccountResponse)
def update_account(account_id: int, account_data: AccountUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    search_acc = db.scalar(select(Account).where(Account.id == account_id, Account.owner_id == current_user.id))
    if not search_acc:
        raise HTTPException(status_code=404, detail="Account not found")
    search_acc.name = account_data.name
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Unable to update account")
    db.refresh(search_acc)
    return search_acc



@router.delete("/accounts/{account_id}", response_model=AccountResponse)
def close_account(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account = db.scalar(
        select(Account).where(
            Account.id == account_id,
            Account.owner_id == current_user.id
        ).with_for_update().execution_options(populate_existing=True)
    )

    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if not account.is_active:
        raise HTTPException(status_code=409, detail="Account already closed")

    if account.balance != Decimal("0.00"):
        raise HTTPException(status_code=409, detail="Account balance must be zero")

    try:
        account.is_active = False
        db.commit()
        db.refresh(account)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Unable to close account")

    return account