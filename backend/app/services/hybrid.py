"""
Hybrid ranker: combines collaborative and content-based signal.

    hybrid_score = alpha * collaborative_score_norm
                 + (1 - alpha) * content_score_norm

Both component scores are min-max normalized to [0, 1] before blending so
neither dominates purely due to scale differences (predicted ratings are
roughly 1-5, cosine similarities are 0-1).
"""
import numpy as np
import pandas as pd

from app.core.config import HYBRID_ALPHA_DEFAULT
from app.services import collaborative as collab_svc
from app.services import content_based as content_svc


def _normalize(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    lo, hi = series.min(), series.max()
    if hi - lo < 1e-9:
        return series * 0 + 0.5
    return (series - lo) / (hi - lo)


def hybrid_scores_for_user_product(collab_model, content_model, user_id: str,
                                    seed_product_id: str, alpha: float = HYBRID_ALPHA_DEFAULT) -> pd.Series:
    """
    Hybrid score anchored on a seed product (product-based recommendation)
    optionally personalized by the user's collaborative profile.
    """
    content_scores = content_svc.content_scores_for_product(content_model, seed_product_id)
    content_norm = _normalize(content_scores)

    if user_id and not collab_svc.is_user_cold(collab_model, user_id):
        collab_scores = collab_svc.collaborative_scores_for_user(collab_model, user_id)
        collab_norm = _normalize(collab_scores)
        combined = pd.DataFrame({"content": content_norm, "collab": collab_norm}).fillna(0)
        blended = alpha * combined["collab"] + (1 - alpha) * combined["content"]
        return blended.sort_values(ascending=False)

    return content_norm.sort_values(ascending=False)


def hybrid_scores_for_user(collab_model, content_model, user_id: str,
                            alpha: float = HYBRID_ALPHA_DEFAULT) -> pd.Series:
    """Pure user-personalized hybrid score across the whole catalog."""
    collab_scores = collab_svc.collaborative_scores_for_user(collab_model, user_id)
    if collab_scores.empty:
        return pd.Series(dtype=float)
    collab_norm = _normalize(collab_scores)
    return collab_norm.sort_values(ascending=False)
