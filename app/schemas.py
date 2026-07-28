"""Pydantic schemas used for request validation and response serialization."""
import datetime as dt
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import Tier, TransactionType


class MemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr


class MemberOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    tier: Tier
    points_balance: int
    lifetime_points: int
    created_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


class RewardCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = ""
    category: str = "general"
    points_cost: int = Field(..., gt=0)


class RewardOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    points_cost: int
    active: bool

    model_config = ConfigDict(from_attributes=True)


class EarnRequest(BaseModel):
    member_id: int
    amount_spent: float = Field(..., gt=0, description="Purchase amount in dollars")
    description: Optional[str] = "Purchase"


class RedeemRequest(BaseModel):
    member_id: int
    reward_id: int


class TransactionOut(BaseModel):
    id: int
    member_id: int
    reward_id: Optional[int]
    type: TransactionType
    points: int
    description: str
    created_at: dt.datetime

    model_config = ConfigDict(from_attributes=True)


class RecommendationOut(BaseModel):
    reward: RewardOut
    score: float
    reason: str
