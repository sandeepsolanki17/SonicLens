"""
Popularity baseline. Uses the Bayesian-average popularity_score already
computed in preprocessing.py (see compute_popularity docstring) so that
products with only one or two five-star reviews don't outrank
consistently well-reviewed products.
"""
import pandas as pd


def popularity_recommendations(products: pd.DataFrame, top_k: int = 10,
                                category: str = None) -> pd.DataFrame:
    df = products.copy()
    if category:
        df = df[df["category"] == category]
    return df.sort_values("popularity_score", ascending=False).head(top_k).reset_index(drop=True)
