from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/app
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
ARTIFACTS_DIR = DATA_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

# Hybrid ranking weight: alpha * collaborative + (1 - alpha) * content
# Selected via the offline evaluation sweep in the notebook (see
# notebook/soniclens_research.ipynb, section 8) which compared
# alpha in {0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0} against Precision@10.
HYBRID_ALPHA_DEFAULT = 0.6

# Latent dimensions for the collaborative (TruncatedSVD) model.
SVD_COMPONENTS = 20

# Minimum interactions a product needs before collaborative signal is
# trusted; below this threshold, cold-start (content + popularity) logic
# takes over for that product.
MIN_PRODUCT_INTERACTIONS = 3

# Minimum interactions a user needs before their collaborative profile
# is considered reliable.
MIN_USER_INTERACTIONS = 3

TOP_K_DEFAULT = 10
