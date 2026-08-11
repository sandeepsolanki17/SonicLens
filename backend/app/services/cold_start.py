"""
Cold-start recommendation strategies.

- New user (no interaction history): content similarity to stated
  preferences + popularity + preference filtering (category/price).
- New product (insufficient collaborative data): content-based similarity
  only, since collaborative signal is unreliable.
- Existing user: handled by hybrid.py, not here.
"""
import pandas as pd

from app.services import content_based as content_svc


def cold_start_recommendations(products: pd.DataFrame, content_model, category=None,
                                price_min=None, price_max=None, preferred_features=None,
                                top_k: int = 10) -> pd.DataFrame:
    filtered = products.copy()
    if category:
        filtered = filtered[filtered["category"] == category]
    if price_min is not None:
        filtered = filtered[filtered["price"] >= price_min]
    if price_max is not None:
        filtered = filtered[filtered["price"] <= price_max]

    if filtered.empty:
        filtered = products.copy()

    content_scores = content_svc.content_scores_for_preferences(
        content_model, products, category=category, price_min=price_min,
        price_max=price_max, preferred_features=preferred_features,
    )
    filtered = filtered.set_index("product_id")
    filtered["content_score"] = content_scores.reindex(filtered.index).fillna(0)

    pop_lo, pop_hi = products["popularity_score"].min(), products["popularity_score"].max()
    denom = (pop_hi - pop_lo) if (pop_hi - pop_lo) > 1e-9 else 1.0
    filtered["popularity_norm"] = (filtered["popularity_score"] - pop_lo) / denom

    filtered["cold_start_score"] = 0.6 * filtered["content_score"] + 0.4 * filtered["popularity_norm"]
    ranked = filtered.sort_values("cold_start_score", ascending=False).head(top_k)
    return ranked.reset_index()
