from fastapi import APIRouter, HTTPException

from app.services.state import state
from app.services import recommender as rec_svc
from app.schemas.schemas import (
    RecommendByProductRequest, RecommendByProfileRequest, ColdStartRequest,
    RecommendationResponse,
)

router = APIRouter()


@router.post("/recommend", response_model=RecommendationResponse)
def recommend(req: RecommendByProductRequest):
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    result = rec_svc.recommend_by_product(
        state, req.product_id, user_id=req.user_id, top_k=req.top_k, alpha=req.alpha
    )
    if result is None:
        raise HTTPException(404, f"Unknown product_id: {req.product_id}")
    return result


@router.post("/recommend/profile", response_model=RecommendationResponse)
def recommend_profile(req: RecommendByProfileRequest):
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    return rec_svc.recommend_by_profile(
        state, category=req.category, price_min=req.price_min, price_max=req.price_max,
        preferred_features=req.preferred_features, min_rating=req.min_rating, top_k=req.top_k,
    )


@router.post("/recommend/cold-start", response_model=RecommendationResponse)
def recommend_cold_start(req: ColdStartRequest):
    if not state.ready:
        raise HTTPException(503, "Models still loading")
    return rec_svc.recommend_cold_start(
        state, category=req.category, price_min=req.price_min, price_max=req.price_max,
        preferred_features=req.preferred_features, top_k=req.top_k,
    )
