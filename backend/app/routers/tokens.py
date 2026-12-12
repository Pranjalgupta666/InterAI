from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import get_current_user

router = APIRouter(prefix="/tokens", tags=["tokens"])


@router.get("/balance", response_model=schemas.TokenBalanceOut)
def get_balance(current_user: models.User = Depends(get_current_user)):
    return schemas.TokenBalanceOut(balance=current_user.token_balance)


@router.get("/history", response_model=List[schemas.TokenTransactionOut])
def get_history(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.TokenTransaction)
        .filter(models.TokenTransaction.user_id == current_user.id)
        .order_by(models.TokenTransaction.created_at.desc())
        .limit(100)
        .all()
    )


@router.post("/refill", response_model=schemas.TokenBalanceOut)
def refill_demo_tokens(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Demo/free daily-style refill endpoint - useful for showcasing the app
    without needing any real payment integration."""
    amount = 20
    current_user.token_balance += amount
    db.add(models.TokenTransaction(
        user_id=current_user.id,
        amount=amount,
        reason="demo_refill",
        balance_after=current_user.token_balance,
    ))
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return schemas.TokenBalanceOut(balance=current_user.token_balance)
