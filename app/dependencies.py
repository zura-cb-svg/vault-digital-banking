from fastapi.security import OAuth2PasswordBearer
from fastapi import HTTPException, Depends
from app.core.security import decode_access_token
from sqlalchemy.orm import Session
from app.database import get_db
from sqlalchemy import select
from app.models.user import User
from jwt.exceptions import InvalidTokenError



oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")
        user_id = int(user_id)
    except (InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            status_code=401, 
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"}
        )

    search_user = db.scalar(select(User).where(User.id == user_id))
    if not search_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not search_user.is_active:
        raise HTTPException(status_code=401, detail="Inactive account")
    return search_user