from datetime import datetime 
from sqlalchemy import Boolean, DateTime, String, func 
from sqlalchemy.orm import mapped_column, Mapped, relationship
from typing import TYPE_CHECKING
from app.database import Base
if TYPE_CHECKING:
    from app.models.account import Account

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())

    accounts: Mapped[list["Account"]] = relationship(back_populates="owner")