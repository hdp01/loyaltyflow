"""
Lightweight "next-best-reward" recommender.

For members with redemption history: builds a simple feature-based
preference profile (category + price-point) from past redemptions and
ranks currently affordable rewards by similarity to that profile using
scikit-learn's NearestNeighbors (cosine distance).

For members with no history (cold start): falls back to a value-based
heuristic that surfaces the highest-value reward they can currently
afford.

This is intentionally small and dependency-light (scikit-learn + numpy)
rather than a full training pipeline -- the goal is an explainable
recommendation a member (or an interviewer) can reason about, not a
production-scale ML system.
"""
from typing import Dict, List, Optional

import numpy as np
from sklearn.neighbors import NearestNeighbors

from app import models


def _vectorize(reward: models.Reward, categories: List[str]) -> np.ndarray:
    cat_vec = [1.0 if reward.category == c else 0.0 for c in categories]
    # Squash points_cost into a rough 0-1 range against a soft cap.
    price_vec = [min(reward.points_cost / 5000.0, 1.0)]
    return np.array(cat_vec + price_vec, dtype=float)


def recommend_reward(
    affordable_rewards: List[models.Reward],
    redeemed_rewards: List[models.Reward],
) -> Optional[Dict]:
    if not affordable_rewards:
        return None

    if not redeemed_rewards:
        best = max(affordable_rewards, key=lambda r: r.points_cost)
        return {
            "reward": best,
            "score": 1.0,
            "reason": (
                "No redemption history yet -- highest-value reward "
                "currently within reach."
            ),
        }

    categories = sorted({r.category for r in affordable_rewards + redeemed_rewards})

    redeemed_vectors = np.array([_vectorize(r, categories) for r in redeemed_rewards])
    profile = redeemed_vectors.mean(axis=0).reshape(1, -1)

    candidate_vectors = np.array([_vectorize(r, categories) for r in affordable_rewards])

    n_neighbors = min(3, len(affordable_rewards))
    knn = NearestNeighbors(n_neighbors=n_neighbors, metric="cosine")
    knn.fit(candidate_vectors)
    distances, indices = knn.kneighbors(profile)

    best_idx = int(indices[0][0])
    best_distance = float(distances[0][0])
    best_reward = affordable_rewards[best_idx]

    return {
        "reward": best_reward,
        "score": round(1 - best_distance, 4),
        "reason": (
            f"Similar to your past '{redeemed_rewards[-1].category}' "
            "redemptions and affordable at your current balance."
        ),
    }
