from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/rewards", tags=["rewards"])


@router.post("/", response_model=schemas.RewardOut, status_code=201)
def create_reward(reward: schemas.RewardCreate, db: Session = Depends(get_db)):
    return crud.create_reward(db, reward)


@router.get("/", response_model=List[schemas.RewardOut])
def list_rewards(db: Session = Depends(get_db)):
    return crud.list_rewards(db)
