from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from decimal import Decimal


class AccountCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class AccountResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    balance: Decimal
    currency: str
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AccountUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)