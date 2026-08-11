"""
Runs a real alpha sweep: builds the train-only collaborative + content
models ONCE, then re-scores the same test set at each alpha value so the
comparison is apples-to-apples and actually exercises the alpha
parameter (see evaluate_hybrid's `alpha` argument).
"""
import pandas as pd

from app.services import collaborative as collab_svc
from app.services import content_based as content_svc
from app.services import preprocessing
from app.services.evaluation import evaluate_hybrid


def run_alpha_sweep(products: pd.DataFrame, train_interactions: pd.DataFrame,
                     test_rows: pd.DataFrame, alphas, k: int = 10):
    train_pop = preprocessing.compute_popularity(train_interactions, products)
    train_products = products.drop(columns=[c for c in ["review_count", "avg_rating", "popularity_score"] if c in products.columns])
    train_products = train_products.merge(train_pop, on="product_id", how="left")

    collab_model = collab_svc.build_collaborative_model(train_interactions)
    content_model = content_svc.build_content_model(train_products)

    results = []
    for a in alphas:
        metrics = evaluate_hybrid(
            products, train_interactions, test_rows, k=k, alpha=a,
            collab_model=collab_model, content_model=content_model,
        )
        results.append({"alpha": a, "precision_at_k": metrics["precision_at_k"],
                         "recall_at_k": metrics["recall_at_k"], "n_test_users": metrics["n_test_users"]})
    return results
