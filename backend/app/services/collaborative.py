"""
Collaborative filtering recommender.

Implementation choice: TruncatedSVD (scikit-learn) matrix factorization
over the mean-centered user-item rating matrix, stored as a SciPy sparse
matrix. This was chosen over implicit ALS because:
  - scikit-learn is already a required dependency (no extra heavy libs)
  - training and inference are fast at this catalog/interaction scale
  - it degrades gracefully (falls back to popularity) for sparse users
  - it's easy to reason about and maintain

For production scale with much larger implicit-feedback data, an ALS
library (e.g. `implicit`) would likely outperform this approach -- noted
in the README's "Known limitations" section.
"""
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD

from app.core.config import SVD_COMPONENTS, MIN_USER_INTERACTIONS


def build_collaborative_model(interactions: pd.DataFrame):
    users = interactions["user_id"].unique().tolist()
    products = interactions["product_id"].unique().tolist()
    user_idx = {u: i for i, u in enumerate(users)}
    prod_idx = {p: i for i, p in enumerate(products)}

    rows = interactions["user_id"].map(user_idx)
    cols = interactions["product_id"].map(prod_idx)

    # mean-center per user to account for individual rating tendencies
    user_means = interactions.groupby("user_id")["rating"].mean()
    centered_vals = interactions["rating"].values - interactions["user_id"].map(user_means).values

    matrix = sparse.csr_matrix(
        (centered_vals, (rows, cols)), shape=(len(users), len(products))
    )

    n_components = min(SVD_COMPONENTS, max(2, min(matrix.shape) - 1))
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    user_factors = svd.fit_transform(matrix)
    item_factors = svd.components_.T  # (n_products, n_components)

    user_interaction_counts = interactions.groupby("user_id").size()

    return {
        "svd": svd,
        "user_factors": user_factors,
        "item_factors": item_factors,
        "user_idx": user_idx,
        "prod_idx": prod_idx,
        "user_means": user_means,
        "global_mean": float(interactions["rating"].mean()),
        "user_interaction_counts": user_interaction_counts,
    }


def is_user_cold(model, user_id: str) -> bool:
    count = model["user_interaction_counts"].get(user_id, 0)
    return user_id not in model["user_idx"] or count < MIN_USER_INTERACTIONS


def collaborative_scores_for_user(model, user_id: str) -> pd.Series:
    """Predicted rating for every product for this user. Empty if cold."""
    if user_id not in model["user_idx"]:
        return pd.Series(dtype=float)
    uidx = model["user_idx"][user_id]
    user_vec = model["user_factors"][uidx]
    preds = model["item_factors"] @ user_vec
    baseline = model["user_means"].get(user_id, model["global_mean"])
    preds = preds + baseline
    prod_ids = [None] * len(model["prod_idx"])
    for pid, idx in model["prod_idx"].items():
        prod_ids[idx] = pid
    return pd.Series(preds, index=prod_ids)
