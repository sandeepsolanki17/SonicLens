from typing import List, Optional
from pydantic import BaseModel, Field


class ProductOut(BaseModel):
    product_id: str
    name: str
    brand: str
    category: str
    price: float
    price_band: str
    features: List[str]
    driver_size_mm: Optional[float] = None
    battery_hours: Optional[float] = None
    description: str
    avg_rating: float
    review_count: int
    popularity_score: float


class RecommendationItem(BaseModel):
    product: ProductOut
    score: float
    reason: str
    strategy: str


class RecommendByProductRequest(BaseModel):
    product_id: str
    user_id: Optional[str] = None
    top_k: int = 10
    alpha: Optional[float] = None


class RecommendByProfileRequest(BaseModel):
    category: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    preferred_features: Optional[List[str]] = Field(default_factory=list)
    min_rating: Optional[float] = None
    top_k: int = 10


class ColdStartRequest(BaseModel):
    category: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    preferred_features: Optional[List[str]] = Field(default_factory=list)
    top_k: int = 10


class RecommendationResponse(BaseModel):
    strategy: str
    alpha_used: Optional[float] = None
    items: List[RecommendationItem]


class HealthResponse(BaseModel):
    status: str
    products_loaded: int
    interactions_loaded: int
    models_ready: bool


class MetadataResponse(BaseModel):
    n_products: int
    n_interactions: int
    n_users: int
    categories: List[str]
    price_min: float
    price_max: float
    hybrid_alpha_default: float
    generated_at: float


class AnalyticsResponse(BaseModel):
    category_distribution: dict
    price_band_distribution: dict
    rating_distribution: dict
    top_rated_products: List[ProductOut]
    most_reviewed_products: List[ProductOut]
