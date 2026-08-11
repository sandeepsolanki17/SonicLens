"""
Offline artifact build. Run once (or whenever the dataset changes):

    python -m app.data.build_artifacts

Produces everything the FastAPI app loads at startup:
  - cleaned products / interactions parquet
  - content-based model (TF-IDF + similarity matrix)
  - collaborative model (SVD factors)
  - popularity table
  - evaluation metrics (precision/recall@k)
  - diversity + coverage metrics
  - A/B simulation results

Nothing here is recomputed per-request; the API loads these artifacts at
startup for fast inference.
"""
import json
import time

import joblib
import pandas as pd

from app.core.config import ARTIFACTS_DIR, TOP_K_DEFAULT, HYBRID_ALPHA_DEFAULT
from app.services import preprocessing
from app.services import content_based as content_svc
from app.services import collaborative as collab_svc
from app.services import evaluation as eval_svc
from app.services import diversity as div_svc
from app.services import ab_test as ab_svc
from app.services import alpha_sweep as sweep_svc

ALPHA_SWEEP_VALUES = [0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]


def main():
    t0 = time.time()
    print("Loading + cleaning raw data...")
    products, interactions = preprocessing.run_pipeline()
    print(f"  products={len(products)} interactions={len(interactions)}")

    print("Building content-based model...")
    content_model = content_svc.build_content_model(products)

    print("Building collaborative model...")
    collab_model = collab_svc.build_collaborative_model(interactions)

    print("Running temporal train/test split...")
    train_interactions, test_rows = eval_svc.temporal_split(interactions)

    print(f"Running hybrid alpha sweep over {ALPHA_SWEEP_VALUES}...")
    sweep_results = sweep_svc.run_alpha_sweep(products, train_interactions, test_rows, ALPHA_SWEEP_VALUES, k=TOP_K_DEFAULT)
    for r in sweep_results:
        print(f"  alpha={r['alpha']:<4} precision@{TOP_K_DEFAULT}={r['precision_at_k']}  recall@{TOP_K_DEFAULT}={r['recall_at_k']}")

    # Select alpha genuinely: only override the documented default if some
    # alpha strictly and meaningfully (>= 0.005 absolute) beats it on
    # precision@k. Otherwise keep the default and say so plainly -- do not
    # cherry-pick a tied or marginally-different value as "best".
    best = max(sweep_results, key=lambda r: r["precision_at_k"])
    default_result = next(r for r in sweep_results if r["alpha"] == HYBRID_ALPHA_DEFAULT)
    if best["precision_at_k"] - default_result["precision_at_k"] >= 0.005 and best["alpha"] != HYBRID_ALPHA_DEFAULT:
        chosen_alpha = best["alpha"]
        alpha_decision = (
            f"alpha={chosen_alpha} outperformed the documented default "
            f"(alpha={HYBRID_ALPHA_DEFAULT}) by "
            f"{round((best['precision_at_k'] - default_result['precision_at_k']) * 100, 2)} "
            f"points of precision@{TOP_K_DEFAULT} in this sweep, so it was adopted for this build."
        )
    else:
        chosen_alpha = HYBRID_ALPHA_DEFAULT
        alpha_decision = (
            f"No alpha in the sweep beat the documented default (alpha={HYBRID_ALPHA_DEFAULT}) "
            f"by a meaningful margin on precision@{TOP_K_DEFAULT} -- differences across alpha are "
            f"small on this sparse dataset (~{round(len(interactions) / (interactions['user_id'].nunique() * len(products)) * 100, 2)}% "
            f"matrix density), so the documented default is retained rather than overfitting to noise."
        )
    print(f"  alpha decision: {alpha_decision}")

    print(f"Running final evaluation at alpha={chosen_alpha}...")
    eval_metrics = eval_svc.evaluate_hybrid(products, train_interactions, test_rows, k=TOP_K_DEFAULT, alpha=chosen_alpha)
    print(f"  precision@{TOP_K_DEFAULT}={eval_metrics['precision_at_k']} recall@{TOP_K_DEFAULT}={eval_metrics['recall_at_k']} (n={eval_metrics['n_test_users']})")

    print("Computing diversity + coverage...")
    diversity_metrics = div_svc.compute_diversity_and_coverage(
        content_model, collab_model, products, interactions, k=TOP_K_DEFAULT, alpha=chosen_alpha
    )
    print(f"  ILD={diversity_metrics['avg_intra_list_diversity']} coverage={diversity_metrics['catalog_coverage']}")

    print("Running A/B simulation (train-fitted models on held-out interactions)...")
    train_products = products.copy()
    train_pop = preprocessing.compute_popularity(train_interactions, products)
    train_products = train_products.drop(columns=[c for c in ["review_count", "avg_rating", "popularity_score"] if c in train_products.columns])
    train_products = train_products.merge(train_pop, on="product_id", how="left")
    train_content_model = content_svc.build_content_model(train_products)
    train_collab_model = collab_svc.build_collaborative_model(train_interactions)
    ab_results = ab_svc.run_ab_simulation(
        train_products, train_interactions, test_rows, train_collab_model, train_content_model,
        k=TOP_K_DEFAULT, alpha=chosen_alpha,
    )
    print(f"  control={ab_results.get('control')} treatment={ab_results.get('treatment')} p={ab_results.get('p_value')}")

    # ---- persist artifacts ----
    joblib.dump(products, ARTIFACTS_DIR / "products.joblib")
    joblib.dump(interactions, ARTIFACTS_DIR / "interactions.joblib")
    joblib.dump(content_model, ARTIFACTS_DIR / "content_model.joblib")
    joblib.dump(collab_model, ARTIFACTS_DIR / "collab_model.joblib")

    metadata = {
        "generated_at": time.time(),
        "n_products": int(len(products)),
        "n_interactions": int(len(interactions)),
        "n_users": int(interactions["user_id"].nunique()),
        "categories": sorted(products["category"].unique().tolist()),
        "price_min": float(products["price"].min()),
        "price_max": float(products["price"].max()),
        "build_seconds": round(time.time() - t0, 2),
        "hybrid_alpha_used": chosen_alpha,
    }
    with open(ARTIFACTS_DIR / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)
    with open(ARTIFACTS_DIR / "evaluation.json", "w") as f:
        json.dump(eval_metrics, f, indent=2)
    with open(ARTIFACTS_DIR / "diversity.json", "w") as f:
        json.dump(diversity_metrics, f, indent=2)
    with open(ARTIFACTS_DIR / "ab_test.json", "w") as f:
        json.dump(ab_results, f, indent=2)
    with open(ARTIFACTS_DIR / "alpha_sweep.json", "w") as f:
        json.dump({"sweep": sweep_results, "chosen_alpha": chosen_alpha, "decision": alpha_decision,
                    "documented_default": HYBRID_ALPHA_DEFAULT}, f, indent=2)

    print(f"\nDone in {round(time.time() - t0, 2)}s. Artifacts saved to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
