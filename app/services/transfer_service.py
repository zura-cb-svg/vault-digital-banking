from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.account import Account
from app.models.transfer import Transfer
from app.models.user import User
from app.schemas.transfer import TransferCreate

MAX_BALANCE = Decimal("9999999999999999.99")

def transfer_money(db: Session, current_user: User, transfer: TransferCreate) -> int:
    if transfer.from_account_id == transfer.to_account_id:
        raise ValueError("Cannot transfer to the same account")
    if transfer.amount <= 0:
        raise ValueError("Transfer amount must be positive")
    try:
        accounts = db.scalars(
            select(Account).where(
                Account.id.in_([transfer.from_account_id, transfer.to_account_id]),
                Account.owner_id == current_user.id,
            ).order_by(Account.id).with_for_update().execution_options(populate_existing=True)
        ).all()
        by_id = {account.id: account for account in accounts}
        source = by_id.get(transfer.from_account_id)
        destination = by_id.get(transfer.to_account_id)
        if source is None or destination is None:
            raise ValueError("Source or destination account not found")
        if not source.is_active or not destination.is_active:
            raise ValueError("Account is closed")
        if source.currency != destination.currency:
            raise ValueError("Currency mismatch")
        if source.balance < transfer.amount:
            raise ValueError("Insufficient funds")
        if destination.balance + transfer.amount > MAX_BALANCE:
            raise ValueError("Balance limit exceeded")
        source.balance -= transfer.amount
        destination.balance += transfer.amount
        record = Transfer(owner_id=current_user.id, from_account_id=source.id,
                          to_account_id=destination.id, amount=transfer.amount,
                          currency=source.currency, kind="transfer")
        db.add(record)
        db.flush()
        record_id = record.id
        db.commit()
        return record_id
    except Exception:
        db.rollback()
        raise

def demo_top_up(db: Session, current_user: User, account_id: int, amount: Decimal) -> int:
    if not Decimal("0") < amount <= Decimal("10000"):
        raise ValueError("Demo funding must be between 0 and 10,000 GEL")
    try:
        account = db.scalar(select(Account).where(
            Account.id == account_id, Account.owner_id == current_user.id
        ).with_for_update().execution_options(populate_existing=True))
        if account is None or not account.is_active:
            raise ValueError("Active account not found")
        if account.balance + amount > MAX_BALANCE:
            raise ValueError("Balance limit exceeded")
        account.balance += amount
        record = Transfer(owner_id=current_user.id, from_account_id=None,
                          to_account_id=account.id, amount=amount,
                          currency=account.currency, kind="demo_topup")
        db.add(record)
        db.flush()
        record_id = record.id
        db.commit()
        return record_id
    except Exception:
        db.rollback()
        raise
