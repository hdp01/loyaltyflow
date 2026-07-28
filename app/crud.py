"""Database operations and core loyalty-program business rules."""
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app import models, schemas

POINTS_PER_DOLLAR = 1

# Ordered highest-to-lowest so the first match wins.
TIER_THRESHOLDS = [
    (models.Tier.platinum, 5000),
    (models.Tier.gold, 2000),
    (models.Tier.silver, 500),
    (models.Tier.bronze, 0),
]


def _tier_for_points(lifetime_points: int) -> models.Tier:
    for tier, threshold in TIER_THRESHOLDS:
        if lifetime_points >= threshold:
            return tier
    return models.Tier.bronze


# ---- Members -----------------------------------------------------------

def create_member(db: Session, member: schemas.MemberCreate) -> models.Member:
    db_member = models.Member(name=member.name, email=member.email)
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member


def get_member(db: Session, member_id: int):
    return db.query(models.Member).filter(models.Member.id == member_id).first()


def get_member_by_email(db: Session, email: str):
    return db.query(models.Member).filter(models.Member.email == email).first()


def list_members(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Member).offset(skip).limit(limit).all()


# ---- Rewards -------------------------------------------------------------

def create_reward(db: Session, reward: schemas.RewardCreate) -> models.Reward:
    db_reward = models.Reward(**reward.model_dump())
    db.add(db_reward)
    db.commit()
    db.refresh(db_reward)
    return db_reward


def list_rewards(db: Session, active_only: bool = True):
    query = db.query(models.Reward)
    if active_only:
        query = query.filter(models.Reward.active.is_(True))
    return query.order_by(models.Reward.points_cost).all()


def get_reward(db: Session, reward_id: int):
    return db.query(models.Reward).filter(models.Reward.id == reward_id).first()


# ---- Transactions ----------------------------------------------------------

def earn_points(
    db: Session, member: models.Member, req: schemas.EarnRequest
) -> models.Transaction:
    points = round(req.amount_spent * POINTS_PER_DOLLAR)

    member.points_balance += points
    member.lifetime_points += points
    member.tier = _tier_for_points(member.lifetime_points)

    txn = models.Transaction(
        member_id=member.id,
        type=models.TransactionType.earn,
        points=points,
        description=req.description or "Purchase",
    )
    db.add(txn)
    db.add(member)
    db.commit()
    db.refresh(txn)
    return txn


def redeem_points(
    db: Session, member: models.Member, reward: models.Reward
) -> models.Transaction:
    member.points_balance -= reward.points_cost

    txn = models.Transaction(
        member_id=member.id,
        reward_id=reward.id,
        type=models.TransactionType.redeem,
        points=-reward.points_cost,
        description=f"Redeemed: {reward.name}",
    )
    db.add(txn)
    db.add(member)
    db.commit()
    db.refresh(txn)
    return txn


def list_transactions_for_member(db: Session, member_id: int):
    return (
        db.query(models.Transaction)
        .filter(models.Transaction.member_id == member_id)
        .order_by(desc(models.Transaction.created_at))
        .all()
    )
