from pydantic import BaseModel, Field, EmailStr, ConfigDict
from datetime import datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    