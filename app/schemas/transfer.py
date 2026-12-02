from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class TransferCreate(BaseModel):
    from_account_id: int = Field(gt=0)
    to_account_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)

class DemoTopUp(BaseModel):
    amount: Decimal = Field(gt=0, le=10000, max_digits=7, decimal_places=2)

class TransferResponse(BaseModel):
    id: int
    from_account_id: int | None
    to_account_id: int
    amount: Decimal
    currency: str
    kind: Literal["transfer", "demo_topup"]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TransferResult(BaseModel):
    message: str
    transfer_id: int
