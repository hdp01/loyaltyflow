from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/earn", response_model=schemas.TransactionOut, status_code=201)
def earn(req: schemas.EarnRequest, db: Session = Depends(get_db)):
    member = crud.get_member(db, req.member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return crud.earn_points(db, member, req)


@router.post("/redeem", response_model=schemas.TransactionOut, status_code=201)
def redeem(req: schemas.RedeemRequest, db: Session = Depends(get_db)):
    member = crud.get_member(db, req.member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    reward = crud.get_reward(db, req.reward_id)
    if not reward or not reward.active:
        raise HTTPException(status_code=404, detail="Reward not found or inactive")

    if member.points_balance < reward.points_cost:
        raise HTTPException(status_code=400, detail="Insufficient points balance")

    return crud.redeem_points(db, member, reward)


@router.get("/member/{member_id}", response_model=List[schemas.TransactionOut])
def member_transactions(member_id: int, db: Session = Depends(get_db)):
    return crud.list_transactions_for_member(db, member_id)
