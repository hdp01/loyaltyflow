from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, recommender, schemas
from app.database import get_db

router = APIRouter(prefix="/members", tags=["members"])


@router.post("/", response_model=schemas.MemberOut, status_code=201)
def create_member(member: schemas.MemberCreate, db: Session = Depends(get_db)):
    if crud.get_member_by_email(db, member.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_member(db, member)


@router.get("/", response_model=List[schemas.MemberOut])
def list_members(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.list_members(db, skip, limit)


@router.get("/{member_id}", response_model=schemas.MemberOut)
def get_member(member_id: int, db: Session = Depends(get_db)):
    member = crud.get_member(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.get("/{member_id}/recommend", response_model=schemas.RecommendationOut)
def recommend(member_id: int, db: Session = Depends(get_db)):
    member = crud.get_member(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    all_rewards = crud.list_rewards(db)
    affordable = [r for r in all_rewards if r.points_cost <= member.points_balance]

    txns = crud.list_transactions_for_member(db, member_id)
    redeemed_ids = {
        t.reward_id
        for t in txns
        if t.type == models.TransactionType.redeem and t.reward_id
    }
    redeemed_rewards = [r for r in all_rewards if r.id in redeemed_ids]

    result = recommender.recommend_reward(affordable, redeemed_rewards)
    if not result:
        raise HTTPException(
            status_code=404, detail="No affordable rewards to recommend right now"
        )
    return result
