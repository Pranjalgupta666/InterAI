from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .database import get_db
from .security import decode_token
from . import models

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> models.User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except ValueError:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user


def deduct_tokens(db: Session, user: models.User, amount: int, reason: str) -> None:
    """Deduct `amount` tokens from user's balance inside the caller's transaction.

    Raises HTTPException(402) if the user doesn't have enough tokens.
    """
    if user.token_balance < amount:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Not enough tokens. Need {amount}, have {user.token_balance}.",
        )
    user.token_balance -= amount
    txn = models.TokenTransaction(
        user_id=user.id,
        amount=-amount,
        reason=reason,
        balance_after=user.token_balance,
    )
    db.add(txn)
    db.add(user)
