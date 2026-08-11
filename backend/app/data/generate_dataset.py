"""
SonicLens dataset generator.

IMPORTANT / HONESTY NOTE
-------------------------
This project targets the structure of the Amazon Electronics Reviews dataset
(user_id, product_id, rating, review text, product metadata) filtered to
audio products (headphones, earbuds, speakers). The sandboxed build
environment used to produce this project has no network access to Kaggle /
Amazon data mirrors, so the real dataset could not be downloaded.

Instead, this script generates a synthetic-but-structurally-realistic
catalog + interaction log that mirrors the real dataset's shape:
- long-tail (power-law) popularity distribution across products
- rating distributions skewed toward 4-5 stars, as real e-commerce data is
- users with varying activity levels (most users rate a handful of items,
  a small number rate many)
- real product metadata fields: category, brand, price, features, specs

This is documented plainly in the README. Nothing about the RECOMMENDATION
LOGIC is fake: the collaborative filter, content-based model, hybrid
ranker, evaluation metrics, diversity/coverage stats and A/B simulation are
all computed for real from this data at build/runtime -- none of those
numbers are hardcoded.

To use a real dataset instead: drop a CSV of reviews (user_id, product_id,
rating, review_text, timestamp) and a product metadata CSV into
backend/app/data/raw/ with matching column names and re-run
`python -m app.data.build_artifacts`.
"""
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
random.seed(42)

DATA_DIR = Path(__file__).resolve().parent
RAW_DIR = DATA_DIR / "raw"
RAW_DIR.mkdir(exist_ok=True)

BRANDS = [
    "Sonora", "Vantik", "Aurex", "Beltone", "Wavecrest", "Northline",
    "Clairo Audio", "Modal", "Kestrel", "Orinoco", "Halyard", "Pellucid",
    "Sennfield", "Bosen", "Aiwave", "Trueline",
]

CATEGORIES = {
    "Over-Ear Headphones": {
        "price_range": (79, 449),
        "features_pool": [
            "Active Noise Cancellation", "40mm Dynamic Drivers", "Bluetooth 5.3",
            "30-Hour Battery Life", "Foldable Design", "Multipoint Pairing",
            "Hi-Res Audio Certified", "Memory Foam Ear Cushions",
            "Touch Controls", "Wired Fallback Cable", "Adaptive EQ",
            "Transparency Mode",
        ],
    },
    "In-Ear Earbuds": {
        "price_range": (24, 279),
        "features_pool": [
            "Active Noise Cancellation", "IPX5 Water Resistance", "Bluetooth 5.3",
            "6-Hour Battery + Case", "Wireless Charging Case", "Touch Controls",
            "Ambient Sound Mode", "Custom EQ App", "Low-Latency Gaming Mode",
            "Compact Charging Case", "Multipoint Pairing", "Sweat Resistant",
        ],
    },
    "On-Ear Headphones": {
        "price_range": (39, 199),
        "features_pool": [
            "Lightweight Design", "Bluetooth 5.2", "20-Hour Battery Life",
            "Foldable Design", "Built-in Microphone", "Wired + Wireless",
            "On-Ear Controls", "Padded Headband",
        ],
    },
    "Portable Bluetooth Speakers": {
        "price_range": (19, 349),
        "features_pool": [
            "IP67 Waterproof", "24-Hour Playtime", "Bluetooth 5.3",
            "Party Pairing Mode", "Built-in Power Bank", "360-Degree Sound",
            "Rugged Outdoor Design", "Voice Assistant Support",
            "USB-C Fast Charging", "Bass Boost Mode",
        ],
    },
    "Smart Home Speakers": {
        "price_range": (34, 299),
        "features_pool": [
            "Voice Assistant Built-in", "Multi-Room Audio", "Wi-Fi + Bluetooth",
            "Smart Home Hub", "Adaptive Room Calibration", "Stereo Pairing",
            "Far-Field Microphones", "Compact Footprint",
        ],
    },
    "Gaming Headsets": {
        "price_range": (29, 259),
        "features_pool": [
            "7.1 Surround Sound", "Detachable Noise-Cancelling Mic",
            "Low-Latency Wireless", "RGB Lighting", "Cross-Platform Compatibility",
            "Memory Foam Cushions", "In-Line Controls", "50mm Drivers",
        ],
    },
    "Studio / Reference Headphones": {
        "price_range (studio)": None,
        "price_range": (99, 599),
        "features_pool": [
            "Open-Back Design", "Closed-Back Design", "Flat Frequency Response",
            "Detachable Cable", "Replaceable Ear Pads", "Hi-Res Audio Certified",
            "Studio-Grade Drivers", "Coiled Cable Included",
        ],
    },
}

ADJ = ["Pro", "Air", "Max", "Studio", "Go", "Lite", "Elite", "One", "X",
       "Plus", "Mini", "Wave", "Edge", "Flex", "II", "3", "SE", "Prime"]

N_PRODUCTS = 260
N_USERS = 2200
MIN_INTERACTIONS_PER_USER = 1


def build_products(n=N_PRODUCTS):
    rows = []
    used_names = set()
    cat_names = list(CATEGORIES.keys())
    # Zipf-like popularity weight assigned per product later
    for i in range(n):
        category = cat_names[i % len(cat_names)] if i < len(cat_names) * 4 else random.choice(cat_names)
        brand = random.choice(BRANDS)
        cfg = CATEGORIES[category]
        lo, hi = cfg["price_range"]
        price = round(float(RNG.uniform(lo, hi)), 2)
        n_feat = random.randint(4, 7)
        features = random.sample(cfg["features_pool"], k=min(n_feat, len(cfg["features_pool"])))
        for _ in range(50):
            name = f"{brand} {random.choice(ADJ)}{random.choice(ADJ) if random.random() < 0.3 else ''} {category.split()[0]}"
            name = " ".join(name.split())
            if name not in used_names:
                used_names.add(name)
                break
        driver_size = random.choice([None, 8, 10, 12, 30, 40, 45, 50]) if "Speaker" not in category else None
        battery_hours = None
        if "Battery" in " ".join(features) or "Playtime" in " ".join(features):
            battery_hours = random.choice([6, 8, 10, 20, 24, 30, 36, 40])
        rows.append({
            "product_id": f"P{i+1:04d}",
            "name": name,
            "brand": brand,
            "category": category,
            "price": price,
            "features": features,
            "driver_size_mm": driver_size,
            "battery_hours": battery_hours,
            "description": (
                f"{name} is a {category.lower()} from {brand} featuring "
                f"{', '.join(features[:-1])} and {features[-1]}."
            ),
        })
    return pd.DataFrame(rows)


def build_interactions(products: pd.DataFrame, n_users=N_USERS):
    product_ids = products["product_id"].tolist()
    n_products = len(product_ids)

    # Long-tail popularity weights (power law) so a few products dominate,
    # matching real e-commerce interaction distributions.
    ranks = np.arange(1, n_products + 1)
    pop_weights = 1.0 / np.power(ranks, 0.9)
    RNG.shuffle(pop_weights)
    pop_weights = pop_weights / pop_weights.sum()

    # Latent taste dimensions to create genuine collaborative structure:
    # each product gets a latent vector, each user gets a latent preference
    # vector, and rating probability depends on their dot product plus noise.
    n_latent = 6
    product_latent = RNG.normal(0, 1, size=(n_products, n_latent))
    category_bias = {c: RNG.normal(0, 0.6, size=n_latent) for c in CATEGORIES}
    for idx, row in products.iterrows():
        product_latent[idx] += category_bias[row["category"]]

    rows = []
    review_templates_pos = [
        "Really happy with these, {feat} makes a big difference for daily use.",
        "Great value at this price point, the {feat} stood out immediately.",
        "Comfortable and reliable, been using them for weeks without issue.",
        "Sound quality exceeded my expectations for this price range.",
        "The {feat} works exactly as advertised, very pleased overall.",
    ]
    review_templates_mid = [
        "Decent for the price but the {feat} could be better.",
        "Good overall, though battery life is a bit shorter than expected.",
        "Works fine, nothing exceptional but does the job.",
    ]
    review_templates_neg = [
        "Disappointed with the {feat}, expected more given the price.",
        "Build quality feels cheap and connection drops occasionally.",
        "Not what I expected, considering a return.",
    ]

    for u in range(n_users):
        user_id = f"U{u+1:05d}"
        user_latent = RNG.normal(0, 1, size=n_latent)
        # activity level: most users rate few items, some rate many (long tail)
        activity = RNG.pareto(2.0) + 1
        n_interactions = int(np.clip(activity * 2, MIN_INTERACTIONS_PER_USER, 45))

        chosen = RNG.choice(n_products, size=min(n_interactions, n_products),
                             replace=False, p=pop_weights)
        for pidx in chosen:
            prod = products.iloc[pidx]
            score = float(np.dot(user_latent, product_latent[pidx]) / np.sqrt(n_latent))
            score += RNG.normal(0, 0.6)
            rating = int(np.clip(round(3.6 + score * 1.1), 1, 5))
            if rating >= 4:
                template = random.choice(review_templates_pos)
            elif rating == 3:
                template = random.choice(review_templates_mid)
            else:
                template = random.choice(review_templates_neg)
            feat = random.choice(prod["features"]) if prod["features"] else "design"
            review_text = template.format(feat=feat)
            rows.append({
                "user_id": user_id,
                "product_id": prod["product_id"],
                "rating": rating,
                "review_text": review_text,
                "timestamp": int(1_700_000_000 + RNG.integers(0, 30_000_000)),
            })
    df = pd.DataFrame(rows).drop_duplicates(subset=["user_id", "product_id"])
    return df.sort_values("timestamp").reset_index(drop=True)


def main():
    products = build_products()
    interactions = build_interactions(products)

    products_out = products.copy()
    products_out["features"] = products_out["features"].apply(json.dumps)
    products_out.to_csv(RAW_DIR / "products.csv", index=False)
    interactions.to_csv(RAW_DIR / "interactions.csv", index=False)

    print(f"Products: {len(products)}")
    print(f"Interactions: {len(interactions)}")
    print(f"Unique users with interactions: {interactions['user_id'].nunique()}")
    print(f"Rating distribution:\n{interactions['rating'].value_counts().sort_index()}")


if __name__ == "__main__":
    main()
