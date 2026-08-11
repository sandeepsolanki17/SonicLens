"""
Orchestrates the individual recommendation strategies (content, hybrid,
cold-start, popularity) into API-ready results with real, logic-derived
explanations -- never templated with fake specifics.
"""
import pandas as pd

from app.core.config import HYBRID_ALPHA_DEFAULT, MIN_PRODUCT_INTERACTIONS
from app.services import content_based as content_svc
from app.services import collaborative as collab_svc
from app.services import hybrid as hybrid_svc
from app.services import cold_start as cold_start_svc
from app.services import popularity as pop_svc


def _product_row_to_dict(products: pd.DataFrame, product_id: str) -> dict:
    row = products.loc[products["product_id"] == product_id].iloc[0]
    return {
        "product_id": row["product_id"],
        "name": row["name"],
        "brand": row["brand"],
        "category": row["category"],
        "price": float(row["price"]),
        "price_band": row["price_band"],
        "features": list(row["features"]),
        "driver_size_mm": None if pd.isna(row["driver_size_mm"]) else float(row["driver_size_mm"]),
        "battery_hours": None if pd.isna(row["battery_hours"]) else float(row["battery_hours"]),
        "description": row["description"],
        "avg_rating": round(float(row["avg_rating"]), 2),
        "review_count": int(row["review_count"]),
        "popularity_score": round(float(row["popularity_score"]), 3),
    }


def _shared_features(products, product_id_a, product_id_b):
    fa = set(products.loc[products["product_id"] == product_id_a, "features"].iloc[0])
    fb = set(products.loc[products["product_id"] == product_id_b, "features"].iloc[0])
    return list(fa & fb)


def recommend_by_product(state, product_id: str, user_id: str = None, top_k: int = 10, alpha: float = None):
    products = state.products
    if product_id not in products["product_id"].values:
        return None

    # Use the alpha the offline build genuinely selected (see metadata.json /
    # alpha_sweep.json), falling back to the documented config default only
    # if that artifact isn't present for some reason.
    default_alpha = state.metadata.get("hybrid_alpha_used", HYBRID_ALPHA_DEFAULT)
    alpha = alpha if alpha is not None else default_alpha
    seed_row = products.loc[products["product_id"] == product_id].iloc[0]
    seed_interactions = state.interactions[state.interactions["product_id"] == product_id]
    product_is_cold = len(seed_interactions) < MIN_PRODUCT_INTERACTIONS

    used_collab = False
    if product_is_cold:
        # New/low-data product: content-based similarity only.
        scores = content_svc.content_scores_for_product(state.content_model, product_id)
        strategy = "content_based_cold_product"
    else:
        scores = hybrid_svc.hybrid_scores_for_user_product(
            state.collab_model, state.content_model, user_id, product_id, alpha=alpha
        )
        used_collab = bool(user_id) and not collab_svc.is_user_cold(state.collab_model, user_id)
        strategy = "hybrid" if used_collab else "content_based"

    scores = scores.drop(labels=[product_id], errors="ignore")
    top = scores.sort_values(ascending=False).head(top_k)

    items = []
    for pid, score in top.items():
        shared = _shared_features(products, product_id, pid)
        if used_collab:
            reason = (
                f"Recommended because you liked {seed_row['name']} and our "
                f"collaborative model found users with similar taste also "
                f"rated this highly, reinforced by shared traits: "
                f"{', '.join(shared) if shared else 'similar category and price range'}."
            )
        else:
            reason = (
                f"Similar to {seed_row['name']} based on category, price and "
                f"product specifications" + (f" (shares {', '.join(shared)})" if shared else ".")
            )
        items.append({
            "product": _product_row_to_dict(products, pid),
            "score": round(float(score), 4),
            "reason": reason,
            "strategy": strategy,
        })

    return {"strategy": strategy, "alpha_used": alpha if used_collab else None, "items": items}


def recommend_by_profile(state, category=None, price_min=None, price_max=None,
                          preferred_features=None, min_rating=None, top_k=10):
    products = state.products
    ranked = cold_start_svc.cold_start_recommendations(
        products, state.content_model, category=category, price_min=price_min,
        price_max=price_max, preferred_features=preferred_features, top_k=top_k * 3,
    )
    if min_rating:
        ranked = ranked[ranked["avg_rating"] >= min_rating]
    ranked = ranked.head(top_k)

    items = []
    for _, row in ranked.iterrows():
        matched = [f for f in (preferred_features or []) if f in row["features"]]
        reasons = []
        if category:
            reasons.append(f"matches your preferred category ({category})")
        if price_min is not None or price_max is not None:
            reasons.append("fits your selected price range")
        if matched:
            reasons.append(f"includes {', '.join(matched)}")
        reason = "Recommended because it " + (", ".join(reasons) if reasons else "scores well on content similarity and popularity for your profile") + "."
        items.append({
            "product": _product_row_to_dict(products, row["product_id"]),
            "score": round(float(row["cold_start_score"]), 4),
            "reason": reason,
            "strategy": "preference_profile",
        })
    return {"strategy": "preference_profile", "alpha_used": None, "items": items}


def recommend_cold_start(state, category=None, price_min=None, price_max=None,
                          preferred_features=None, top_k=10):
    products = state.products
    ranked = cold_start_svc.cold_start_recommendations(
        products, state.content_model, category=category, price_min=price_min,
        price_max=price_max, preferred_features=preferred_features, top_k=top_k,
    )
    items = []
    for _, row in ranked.iterrows():
        reason = (
            f"Popular among highly rated products"
            + (f" in {category}" if category else "")
            + (" within your selected price range" if (price_min or price_max) else "")
            + f" -- average rating {round(float(row['avg_rating']), 1)} across {int(row['review_count'])} reviews."
        )
        items.append({
            "product": _product_row_to_dict(products, row["product_id"]),
            "score": round(float(row["cold_start_score"]), 4),
            "reason": reason,
            "strategy": "cold_start_new_user",
        })
    return {"strategy": "cold_start_new_user", "alpha_used": None, "items": items}
