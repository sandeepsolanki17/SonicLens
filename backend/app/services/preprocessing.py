"""
Preprocessing pipeline for SonicLens.

Handles: missing values, duplicates, invalid ratings, interaction
filtering, minimum-interaction thresholds, and metadata normalization.
Kept intentionally lightweight -- vectorized pandas operations only,
no row-by-row loops.
"""
import json

import numpy as np
import pandas as pd

from app.core.config import RAW_DIR, MIN_PRODUCT_INTERACTIONS


def load_raw():
    products = pd.read_csv(RAW_DIR / "products.csv")
    interactions = pd.read_csv(RAW_DIR / "interactions.csv")
    return products, interactions


def clean_products(products: pd.DataFrame) -> pd.DataFrame:
    df = products.copy()
    df = df.drop_duplicates(subset=["product_id"])
    df = df.dropna(subset=["product_id", "name", "category", "price"])
    df["features"] = df["features"].apply(
        lambda x: json.loads(x) if isinstance(x, str) else []
    )
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df[df["price"] > 0]
    df["driver_size_mm"] = pd.to_numeric(df["driver_size_mm"], errors="coerce")
    df["battery_hours"] = pd.to_numeric(df["battery_hours"], errors="coerce")
    df["description"] = df["description"].fillna("")
    df["feature_text"] = df["features"].apply(lambda fs: " ".join(fs))
    # price band for content features / filtering
    df["price_band"] = pd.cut(
        df["price"],
        bins=[0, 50, 100, 200, 350, np.inf],
        labels=["under_50", "50_100", "100_200", "200_350", "350_plus"],
    ).astype(str)
    return df.reset_index(drop=True)


def clean_interactions(interactions: pd.DataFrame, valid_product_ids: set) -> pd.DataFrame:
    df = interactions.copy()
    df = df.dropna(subset=["user_id", "product_id", "rating"])
    df = df.drop_duplicates(subset=["user_id", "product_id"], keep="last")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df = df[(df["rating"] >= 1) & (df["rating"] <= 5)]
    df = df[df["product_id"].isin(valid_product_ids)]
    df["review_text"] = df["review_text"].fillna("")
    return df.reset_index(drop=True)


def compute_popularity(interactions: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """
    Bayesian-average popularity score so products with only one or two
    five-star reviews don't outrank products with many strong reviews.

    score = (v / (v + m)) * R + (m / (v + m)) * C
      v = number of ratings for the product
      R = average rating for the product
      m = minimum-votes threshold (prior strength)
      C = mean rating across the whole catalog (prior mean)
    """
    stats = interactions.groupby("product_id")["rating"].agg(["count", "mean"])
    stats.columns = ["review_count", "avg_rating"]
    C = interactions["rating"].mean() if len(interactions) else 3.5
    m = max(MIN_PRODUCT_INTERACTIONS, stats["review_count"].median() if len(stats) else 3)

    stats["popularity_score"] = (
        (stats["review_count"] / (stats["review_count"] + m)) * stats["avg_rating"]
        + (m / (stats["review_count"] + m)) * C
    )
    out = products[["product_id"]].merge(stats, on="product_id", how="left")
    out["review_count"] = out["review_count"].fillna(0).astype(int)
    out["avg_rating"] = out["avg_rating"].fillna(C)
    out["popularity_score"] = out["popularity_score"].fillna(C)
    return out


def run_pipeline():
    products_raw, interactions_raw = load_raw()
    products = clean_products(products_raw)
    interactions = clean_interactions(interactions_raw, set(products["product_id"]))
    popularity = compute_popularity(interactions, products)
    products = products.merge(popularity, on="product_id", how="left")
    return products, interactions
