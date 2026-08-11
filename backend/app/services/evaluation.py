"""
Offline evaluation of the hybrid recommender.

Methodology (temporal leave-one-out, avoids leakage):
  1. For every user with >= MIN_TEST_INTERACTIONS ratings, hold out their
     single most RECENT interaction (by timestamp) as the test item.
  2. All earlier interactions form the training set used to fit the
     collaborative + content models.
  3. For each test user, generate their top-K hybrid recommendations from
     the TRAIN-fitted models only (the held-out item was never seen).
  4. A recommendation is a "hit" if the held-out product appears in the
     top-K list AND the held-out rating was >= RELEVANCE_THRESHOLD
     (i.e. the user actually liked it).

Precision@K = hits / K (averaged over test users)
Recall@K    = hits / 1 (since exactly one relevant item is held out per
              user) -- averaged, this equals hit rate @ K.

This runs OFFLINE (see build_artifacts.py), not on every API request.
"""
import numpy as np
import pandas as pd

from app.core.config import TOP_K_DEFAULT
from app.services import collaborative as collab_svc
from app.services import content_based as content_svc
from app.services import hybrid as hybrid_svc
from app.services import popularity as pop_svc

MIN_TEST_INTERACTIONS = 4
RELEVANCE_THRESHOLD = 4


def temporal_split(interactions: pd.DataFrame):
    counts = interactions.groupby("user_id").size()
    eligible_users = counts[counts >= MIN_TEST_INTERACTIONS].index
    eligible = interactions[interactions["user_id"].isin(eligible_users)].sort_values("timestamp")
    test_rows = eligible.groupby("user_id").tail(1)
    train = interactions.drop(test_rows.index)
    return train, test_rows


def evaluate_hybrid(products: pd.DataFrame, train_interactions: pd.DataFrame,
                     test_rows: pd.DataFrame, k: int = TOP_K_DEFAULT, alpha: float = None,
                     collab_model=None, content_model=None):
    from app.services.preprocessing import compute_popularity
    from app.core.config import HYBRID_ALPHA_DEFAULT
    alpha = HYBRID_ALPHA_DEFAULT if alpha is None else alpha

    if collab_model is None or content_model is None:
        train_pop = compute_popularity(train_interactions, products)
        train_products = products.drop(columns=[c for c in ["review_count", "avg_rating", "popularity_score"] if c in products.columns])
        train_products = train_products.merge(train_pop, on="product_id", how="left")
        collab_model = collab_model or collab_svc.build_collaborative_model(train_interactions)
        content_model = content_model or content_svc.build_content_model(train_products)

    hits = 0
    recommended_sets = []
    n_evaluated = 0

    for _, row in test_rows.iterrows():
        user_id, true_product, true_rating = row["user_id"], row["product_id"], row["rating"]
        if true_product not in content_model["product_ids"]:
            continue
        # Use the user's most recent TRAIN item as the seed for a
        # product-based hybrid recommendation, personalized if possible.
        user_train_items = train_interactions[train_interactions["user_id"] == user_id]
        if user_train_items.empty:
            continue
        seed_product = user_train_items.sort_values("timestamp").iloc[-1]["product_id"]
        if seed_product not in content_model["product_ids"]:
            continue

        scores = hybrid_svc.hybrid_scores_for_user_product(
            collab_model, content_model, user_id, seed_product, alpha=alpha
        )
        seen = set(user_train_items["product_id"])
        scores = scores.drop(labels=[p for p in seen if p in scores.index], errors="ignore")
        top_k_products = scores.head(k).index.tolist()
        recommended_sets.append(top_k_products)

        n_evaluated += 1
        if true_product in top_k_products and true_rating >= RELEVANCE_THRESHOLD:
            hits += 1

    precision_at_k = hits / n_evaluated if n_evaluated else 0.0
    recall_at_k = hits / n_evaluated if n_evaluated else 0.0  # 1 relevant item per user

    return {
        "k": k,
        "alpha": alpha,
        "n_test_users": n_evaluated,
        "precision_at_k": round(precision_at_k, 4),
        "recall_at_k": round(recall_at_k, 4),
        "relevance_threshold": RELEVANCE_THRESHOLD,
        "methodology": (
            f"Temporal leave-one-out per user (most recent interaction held "
            f"out as test item); train-only models used for scoring to "
            f"avoid leakage. Hybrid alpha={alpha}."
        ),
    }
