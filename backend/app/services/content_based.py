"""
Content-based recommender.

Builds a feature matrix per product from:
- TF-IDF over feature_text + description + category + brand (text signal)
- normalized price
- one-hot category
- one-hot price band

Similarity is cosine similarity over the concatenated, weighted matrix.
"""
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity


TEXT_WEIGHT = 0.55
CATEGORY_WEIGHT = 0.25
PRICE_WEIGHT = 0.20


def build_content_model(products: pd.DataFrame):
    text_corpus = (
        products["feature_text"] + " " + products["description"] + " "
        + products["category"] + " " + products["brand"]
    )
    vectorizer = TfidfVectorizer(max_features=800, stop_words="english", ngram_range=(1, 2))
    text_matrix = vectorizer.fit_transform(text_corpus)  # rows are L2-normalized by TfidfVectorizer
    text_matrix = text_matrix * TEXT_WEIGHT

    category_dummies = pd.get_dummies(products["category"], prefix="cat").astype(float)
    category_matrix = sparse.csr_matrix(category_dummies.values) * CATEGORY_WEIGHT

    price_scaler = MinMaxScaler()
    price_scaled = price_scaler.fit_transform(products[["price"]].values)
    price_matrix = sparse.csr_matrix(price_scaled) * PRICE_WEIGHT

    feature_matrix = sparse.hstack([text_matrix, category_matrix, price_matrix]).tocsr()
    similarity = cosine_similarity(feature_matrix)

    return {
        "vectorizer": vectorizer,
        "price_scaler": price_scaler,
        "feature_matrix": feature_matrix,
        "similarity": similarity,
        "product_ids": products["product_id"].tolist(),
        "category_columns": list(category_dummies.columns),
    }


def content_scores_for_product(model, product_id: str) -> pd.Series:
    """Return similarity score of every product to the given product_id."""
    idx_map = {pid: i for i, pid in enumerate(model["product_ids"])}
    if product_id not in idx_map:
        return pd.Series(dtype=float)
    idx = idx_map[product_id]
    sims = model["similarity"][idx]
    return pd.Series(sims, index=model["product_ids"])


def content_scores_for_preferences(model, products: pd.DataFrame, category=None,
                                    price_min=None, price_max=None,
                                    preferred_features=None) -> pd.Series:
    """
    Score every product against a stated preference profile (no purchase
    history required) by building a synthetic query vector.
    """
    text_query = " ".join(preferred_features or []) + " " + (category or "")
    query_text_vec = model["vectorizer"].transform([text_query])

    category_dummies = pd.get_dummies(products["category"], prefix="cat")
    category_dummies = category_dummies.reindex(columns=model["category_columns"], fill_value=0)
    if category is not None:
        query_cat = np.zeros((1, len(model["category_columns"])))
        col_name = f"cat_{category}"
        if col_name in model["category_columns"]:
            query_cat[0, model["category_columns"].index(col_name)] = 1
    else:
        query_cat = np.zeros((1, len(model["category_columns"])))

    mid_price = np.mean([p for p in [price_min, price_max] if p is not None]) if (price_min or price_max) else products["price"].median()
    query_price = model["price_scaler"].transform([[mid_price]])

    from scipy import sparse as sp
    query_vec = sp.hstack([
        query_text_vec * TEXT_WEIGHT,
        sp.csr_matrix(query_cat) * CATEGORY_WEIGHT,
        sp.csr_matrix(query_price) * PRICE_WEIGHT,
    ]).tocsr()

    sims = cosine_similarity(query_vec, model["feature_matrix"])[0]
    return pd.Series(sims, index=model["product_ids"])
