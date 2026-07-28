"""SQLAlchemy ORM models for members, rewards, and transactions."""
import datetime as dt
import enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Tier(str, enum.Enum):
    bronze = "bronze"
    silver = "silver"
    gold = "gold"
    platinum = "platinum"


class TransactionType(str, enum.Enum):
    earn = "earn"
    redeem = "redeem"


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    tier = Column(Enum(Tier), nullable=False, default=Tier.bronze)
    points_balance = Column(Integer, nullable=False, default=0)
    lifetime_points = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=_utcnow)

    transactions = relationship(
        "Transaction", back_populates="member", cascade="all, delete-orphan"
    )


class Reward(Base):
    __tablename__ = "rewards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    description = Column(String(500), default="")
    category = Column(String(50), nullable=False, default="general")
    points_cost = Column(Integer, nullable=False)
    active = Column(Boolean, default=True)

    transactions = relationship("Transaction", back_populates="reward")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    reward_id = Column(Integer, ForeignKey("rewards.id"), nullable=True)
    type = Column(Enum(TransactionType), nullable=False)
    points = Column(Integer, nullable=False)  # positive for earn, negative for redeem
    description = Column(String(255), default="")
    created_at = Column(DateTime, default=_utcnow)

    member = relationship("Member", back_populates="transactions")
    reward = relationship("Reward", back_populates="transactions")
