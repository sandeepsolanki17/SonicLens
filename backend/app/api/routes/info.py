from fastapi import APIRouter, HTTPException, Query

from app.services.state import state
from app.schemas.schemas import HealthResponse, MetadataResponse, AnalyticsResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok" if state.ready else "loading",
        products_loaded=0 if state.products is None else len(state.products),
        interactions_loaded=0 if state.interactions is None else len(state.interactions),
        models_ready=state.ready,
    )


@router.get("/metadata", response_model=MetadataResponse)
def metadata():
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    from app.core.config import HYBRID_ALPHA_DEFAULT
    return MetadataResponse(**state.metadata, hybrid_alpha_default=HYBRID_ALPHA_DEFAULT)


@router.get("/products")
def list_products(
    category: str = None,
    price_min: float = None,
    price_max: float = None,
    min_rating: float = None,
    search: str = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    df = state.products.copy()
    if category:
        df = df[df["category"] == category]
    if price_min is not None:
        df = df[df["price"] >= price_min]
    if price_max is not None:
        df = df[df["price"] <= price_max]
    if min_rating is not None:
        df = df[df["avg_rating"] >= min_rating]
    if search:
        s = search.lower()
        df = df[df["name"].str.lower().str.contains(s) | df["brand"].str.lower().str.contains(s)]

    total = len(df)
    df = df.sort_values("popularity_score", ascending=False)
    start = (page - 1) * page_size
    page_df = df.iloc[start:start + page_size]

    from app.services.recommender import _product_row_to_dict
    items = [_product_row_to_dict(state.products, pid) for pid in page_df["product_id"]]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/analytics", response_model=AnalyticsResponse)
def analytics():
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    from app.services.recommender import _product_row_to_dict

    products = state.products
    interactions = state.interactions

    category_dist = products["category"].value_counts().to_dict()
    price_band_dist = products["price_band"].value_counts().to_dict()
    rating_dist = interactions["rating"].value_counts().sort_index().to_dict()
    rating_dist = {str(k): int(v) for k, v in rating_dist.items()}

    top_rated = products[products["review_count"] >= 3].sort_values("avg_rating", ascending=False).head(6)
    most_reviewed = products.sort_values("review_count", ascending=False).head(6)

    return AnalyticsResponse(
        category_distribution={k: int(v) for k, v in category_dist.items()},
        price_band_distribution={k: int(v) for k, v in price_band_dist.items()},
        rating_distribution=rating_dist,
        top_rated_products=[_product_row_to_dict(products, pid) for pid in top_rated["product_id"]],
        most_reviewed_products=[_product_row_to_dict(products, pid) for pid in most_reviewed["product_id"]],
    )


@router.get("/evaluation")
def evaluation():
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    return {**state.evaluation, **state.diversity, "alpha_sweep": state.alpha_sweep}


@router.get("/ab-test")
def ab_test():
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    return state.ab_test
