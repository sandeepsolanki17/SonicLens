"""
Loads precomputed artifacts once at process startup and keeps them in
memory. FastAPI routes read from this module instead of recomputing
anything per-request.
"""
import json

import joblib

from app.core.config import ARTIFACTS_DIR


class AppState:
    def __init__(self):
        self.products = None
        self.interactions = None
        self.content_model = None
        self.collab_model = None
        self.metadata = None
        self.evaluation = None
        self.diversity = None
        self.ab_test = None
        self.alpha_sweep = None
        self.ready = False

    def load(self):
        self.products = joblib.load(ARTIFACTS_DIR / "products.joblib")
        self.interactions = joblib.load(ARTIFACTS_DIR / "interactions.joblib")
        self.content_model = joblib.load(ARTIFACTS_DIR / "content_model.joblib")
        self.collab_model = joblib.load(ARTIFACTS_DIR / "collab_model.joblib")
        with open(ARTIFACTS_DIR / "metadata.json") as f:
            self.metadata = json.load(f)
        with open(ARTIFACTS_DIR / "evaluation.json") as f:
            self.evaluation = json.load(f)
        with open(ARTIFACTS_DIR / "diversity.json") as f:
            self.diversity = json.load(f)
        with open(ARTIFACTS_DIR / "ab_test.json") as f:
            self.ab_test = json.load(f)
        with open(ARTIFACTS_DIR / "alpha_sweep.json") as f:
            self.alpha_sweep = json.load(f)
        self.ready = True


state = AppState()
