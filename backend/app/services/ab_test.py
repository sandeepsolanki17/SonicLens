"""
Simulated A/B test: popularity baseline (control) vs hybrid recommender
(treatment).

THIS IS A HISTORICAL / SIMULATED A/B TEST, NOT A REAL RANDOMIZED
PRODUCTION EXPERIMENT. See README section "Production A/B Testing
Approach" for how a genuine experiment would be run (random assignment,
guardrail metrics, power analysis, etc).

Engagement proxy: using the same temporal leave-one-out test set as
evaluation.py, for each test user we check whether their held-out
liked item (rating >= RELEVANCE_THRESHOLD) would have appeared in the
top-K list produced by each strategy. "Engaged" = 1 if the held-out item
appears in that strategy's top-K, else 0. This reuses real historical
interaction data -- it does not fabricate outcomes.

Statistical test: two-proportion z-test (equivalent to chi-square test of
independence for a 2x2 table) comparing control vs treatment hit rates.
"""
import numpy as np
import pandas as pd
from scipy import stats

from app.core.config import TOP_K_DEFAULT, HYBRID_ALPHA_DEFAULT
from app.services import hybrid as hybrid_svc
from app.services import popularity as pop_svc
from app.services.evaluation import RELEVANCE_THRESHOLD


def run_ab_simulation(products: pd.DataFrame, train_interactions: pd.DataFrame,
                       test_rows: pd.DataFrame, collab_model, content_model,
                       k: int = TOP_K_DEFAULT, alpha: float = None):
    control_hits = 0
    treatment_hits = 0
    n = 0

    pop_list_global = pop_svc.popularity_recommendations(products, top_k=k)["product_id"].tolist()

    for _, row in test_rows.iterrows():
        user_id, true_product, true_rating = row["user_id"], row["product_id"], row["rating"]
        if true_rating < RELEVANCE_THRESHOLD:
            continue
        if true_product not in content_model["product_ids"]:
            continue

        user_train_items = train_interactions[train_interactions["user_id"] == user_id]
        if user_train_items.empty:
            continue
        seed_product = user_train_items.sort_values("timestamp").iloc[-1]["product_id"]
        if seed_product not in content_model["product_ids"]:
            continue

        # control: category-scoped popularity list (a real popularity
        # baseline would still be scoped to relevant category)
        seed_category = products.loc[products["product_id"] == seed_product, "category"]
        seed_category = seed_category.iloc[0] if not seed_category.empty else None
        control_list = pop_svc.popularity_recommendations(products, top_k=k, category=seed_category)["product_id"].tolist()
        if len(control_list) < k:
            control_list = pop_list_global

        treatment_scores = hybrid_svc.hybrid_scores_for_user_product(
            collab_model, content_model, user_id, seed_product, alpha=alpha if alpha is not None else HYBRID_ALPHA_DEFAULT
        )
        seen = set(user_train_items["product_id"])
        treatment_scores = treatment_scores.drop(labels=[p for p in seen if p in treatment_scores.index], errors="ignore")
        treatment_list = treatment_scores.head(k).index.tolist()

        n += 1
        if true_product in control_list:
            control_hits += 1
        if true_product in treatment_list:
            treatment_hits += 1

    if n == 0:
        return {"error": "Not enough test data to run the simulation."}

    control_rate = control_hits / n
    treatment_rate = treatment_hits / n

    # Two-proportion z-test
    count = np.array([treatment_hits, control_hits])
    nobs = np.array([n, n])
    pooled_p = count.sum() / nobs.sum()
    se = np.sqrt(pooled_p * (1 - pooled_p) * (1 / n + 1 / n))
    if se == 0:
        z_stat, p_value = 0.0, 1.0
    else:
        z_stat = (treatment_rate - control_rate) / se
        p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))

    lift = ((treatment_rate - control_rate) / control_rate * 100) if control_rate > 0 else None

    if p_value < 0.05:
        interpretation = (
            "The difference between control and treatment engagement is "
            "statistically significant at alpha=0.05 in this simulation."
        )
    else:
        interpretation = (
            "The difference is not statistically significant at alpha=0.05 "
            "in this simulation -- treat any observed lift as directional, "
            "not conclusive."
        )

    return {
        "is_simulated": True,
        "disclaimer": (
            "This is a historical/simulated A/B test computed by replaying "
            "held-out interactions against two recommendation strategies. "
            "It is NOT a real randomized production experiment."
        ),
        "n_users": n,
        "k": k,
        "control": {"name": "Popularity baseline", "engagement_rate": round(control_rate, 4), "hits": control_hits},
        "treatment": {"name": "Hybrid recommender", "engagement_rate": round(treatment_rate, 4), "hits": treatment_hits},
        "simulated_lift_pct": round(lift, 2) if lift is not None else None,
        "statistical_test": "two-proportion z-test",
        "z_statistic": round(float(z_stat), 4),
        "p_value": round(float(p_value), 4),
        "interpretation": interpretation,
    }
