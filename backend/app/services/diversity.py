"""
Diversity and catalog coverage metrics.

Intra-List Diversity (ILD): average pairwise dissimilarity (1 - cosine
similarity) between items within a single recommendation list. Higher ILD
means the list contains more varied products rather than near-duplicates
of the same item.

Catalog Coverage: fraction of the eligible catalog that appears across a
sample of recommendation lists -- measures whether the system explores
the catalog broadly or repeatedly surfaces the same narrow set of
products.
"""
import itertools
import numpy as np
import pandas as pd


def intra_list_diversity(content_model, product_ids: list) -> float:
    idx_map = {pid: i for i, pid in enumerate(content_model["product_ids"])}
    idxs = [idx_map[p] for p in product_ids if p in idx_map]
    if len(idxs) < 2:
        return 0.0
    sim = content_model["similarity"]
    pairs = list(itertools.combinations(idxs, 2))
    dissimilarities = [1 - sim[i, j] for i, j in pairs]
    return float(np.mean(dissimilarities))


def catalog_coverage(all_recommended_lists: list, total_catalog_size: int) -> float:
    if total_catalog_size == 0:
        return 0.0
    unique_recommended = set(itertools.chain.from_iterable(all_recommended_lists))
    return round(len(unique_recommended) / total_catalog_size, 4)


def compute_diversity_and_coverage(content_model, collab_model, products: pd.DataFrame,
                                    interactions: pd.DataFrame, k: int = 10, sample_users: int = 200,
                                    alpha: float = None):
    from app.services import hybrid as hybrid_svc
    from app.core.config import HYBRID_ALPHA_DEFAULT
    alpha = HYBRID_ALPHA_DEFAULT if alpha is None else alpha

    users = interactions["user_id"].unique().tolist()
    rng = np.random.default_rng(7)
    sample = rng.choice(users, size=min(sample_users, len(users)), replace=False)

    all_lists = []
    ild_scores = []
    for user_id in sample:
        user_items = interactions[interactions["user_id"] == user_id]
        if user_items.empty:
            continue
        seed = user_items.sort_values("timestamp").iloc[-1]["product_id"]
        if seed not in content_model["product_ids"]:
            continue
        scores = hybrid_svc.hybrid_scores_for_user_product(collab_model, content_model, user_id, seed, alpha=alpha)
        seen = set(user_items["product_id"])
        scores = scores.drop(labels=[p for p in seen if p in scores.index], errors="ignore")
        rec_list = scores.head(k).index.tolist()
        if len(rec_list) >= 2:
            all_lists.append(rec_list)
            ild_scores.append(intra_list_diversity(content_model, rec_list))

    coverage = catalog_coverage(all_lists, len(products))
    return {
        "avg_intra_list_diversity": round(float(np.mean(ild_scores)), 4) if ild_scores else 0.0,
        "catalog_coverage": coverage,
        "n_lists_sampled": len(all_lists),
        "k": k,
    }
