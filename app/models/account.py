from datetime import datetime 
from sqlalchemy import Boolean, DateTime, String, func, CheckConstraint, ForeignKey, Numeric
from sqlalchemy.orm import mapped_column, Mapped, relationship
from typing import TYPE_CHECKING
from app.database import Base
if TYPE_CHECKING:
    from app.models.user import User
from decimal import Decimal
class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    balance: Mapped[Decimal] = mapped_column(Numeric(18,2), default=0)
    currency: Mapped[str] = mapped_column(String(3), default="GEL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())

    owner: Mapped["User"] = relationship(back_populates="accounts")

    __table_args__ = (
       CheckConstraint("balance >= 0", name="ck_accounts_balance_nonnegative"),
    )