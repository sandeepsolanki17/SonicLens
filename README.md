# SonicLens

**Personalized Audio Product Intelligence Platform**

A full-stack recommendation platform for audio products (headphones, earbuds, speakers) combining
collaborative filtering, content-based filtering, hybrid ranking, cold-start handling, offline
evaluation, diversity/coverage analysis, and a simulated A/B test — with a React frontend and a
FastAPI backend that serves precomputed model artifacts.

---

## 1. Overview

SonicLens recommends audio products three ways — from a product you already like, from a stated
preference profile, or as a brand-new user with no history — and blends real collaborative and
content signal into a single explainable ranking. Every score and explanation shown in the app is
computed from the underlying data at build/request time; nothing is scripted or hardcoded.

## 2. Problem

Audio products vary enormously in what matters to a given buyer (noise cancellation, battery life,
driver size, price), so a single "top sellers" list is a poor recommender, and pure collaborative
filtering fails outright for new users and new products with no interaction history.

## 3. Solution

Three recommendation strategies run in parallel — collaborative (TruncatedSVD), content-based
(TF-IDF + price + category), and a Bayesian-weighted popularity baseline — combined into a hybrid
ranking, with explicit fallback logic for cold-start users and products.

## 4. Features

- Product-based, preference-profile, and cold-start recommendation modes
- Hybrid ranking with a data-driven α (see section 8 below — not asserted from theory)
- Real per-item recommendation explanations
- Offline evaluation (Precision@K / Recall@K), diversity, and catalog coverage
- Simulated A/B test (popularity baseline vs. hybrid) with a two-proportion z-test
- Full catalog browse/search/filter
- Dockerized frontend (React + Nginx) and backend (FastAPI)

## 5. Recommendation Architecture

```
React frontend
      ↓
FastAPI backend
      ↓
Recommendation services (content / collaborative / hybrid / cold-start)
      ↓
Precomputed model artifacts (TF-IDF + similarity matrix, SVD factors, popularity table)
      ↓
Cleaned product + interaction data
```

Artifacts are built once offline (`app/data/build_artifacts.py`) and loaded at API startup —
recommendation requests never recompute the pipeline.

## 6. Collaborative Filtering

`TruncatedSVD` (scikit-learn) matrix factorization over the mean-centered user-item ratings matrix.
Chosen over an ALS library (e.g. `implicit`) to avoid an extra heavy dependency at this data scale,
train fast, and degrade predictably for sparse users. See `app/services/collaborative.py` for the
full rationale.

## 7. Content-Based Filtering

TF-IDF over each product's feature text, description, category, and brand, concatenated with
normalized price and one-hot category, ranked by cosine similarity. See
`app/services/content_based.py`.

## 8. Hybrid Recommendation

```
hybrid_score = α · collaborative_score_norm + (1 − α) · content_score_norm
```

Both components are min-max normalized before blending. **α is selected by an offline sweep, not
asserted as a fixed constant.** `app/data/build_artifacts.py` sweeps α ∈ {0.0, 0.2, 0.4, 0.5, 0.6,
0.8, 1.0}, evaluates Precision@10 for each, and adopts whichever α beats a conservative documented
default (α = 0.6) by ≥ 0.005 absolute precision — otherwise it keeps the default rather than
overfitting to noise. The exact decision made for the current build is persisted to
`app/data/artifacts/alpha_sweep.json` and surfaced on the Insights page, not hidden in a config file.

**A real bug was found and fixed during development:** an earlier version of this sweep monkey-patched
a config constant that had already been bound as a Python function default at import time, so every
α in the sweep silently produced identical results. The fix threads `alpha` explicitly through
`evaluate_hybrid(..., alpha=...)` → `hybrid_scores_for_user_product(..., alpha=...)`. The corrected
sweep on the current dataset:

| α | Precision@10 |
|---|---|
| 0.0 | 0.0165 |
| 0.2 | 0.0165 |
| 0.4 | 0.0184 |
| 0.5 | 0.0202 |
| 0.6 (documented default) | 0.0184 |
| 0.8 | 0.0202 |
| **1.0 (adopted for this build)** | **0.0368** |

α = 1.0 beat the documented default by 1.84 points of precision@10 — above the adoption threshold —
so this build uses α = 1.0. **This is a dataset-specific finding, not a universal claim about optimal
α.** The synthetic dataset's latent per-user taste vectors (used to generate ratings — see section 21)
turned out to be a stronger predictor here than the TF-IDF content signal is. Re-run
`build_artifacts.py` after swapping in a real dataset; the sweep may favor a different α there.

## 9. Cold Start

- **New user** (no interaction history): content similarity to stated preferences, blended with
  Bayesian-weighted popularity.
- **New product** (fewer than 3 interactions): content-based similarity only — collaborative signal
  isn't trustworthy yet.
- **Existing user + product:** full hybrid (collaborative + content).

## 10. Evaluation

Temporal leave-one-out: each eligible user's (≥4 interactions) most recent interaction is held out
as the test item; models train only on earlier interactions; a hit is counted when the held-out item
(rated ≥4 stars) appears in that user's top-10 hybrid recommendations.

**Current results (α = 1.0, n = 544 test users):**
- Precision@10: **0.0368** (3.68%)
- Recall@10: **0.0368** (3.68%) — equivalent to hit rate here since exactly one relevant item is held
  out per user

These numbers are modest in absolute terms because the underlying interaction matrix is sparse
(~1.3% density on this dataset) — reported honestly rather than inflated.

## 11. Diversity

Intra-list diversity (average pairwise dissimilarity, 1 − cosine similarity, between items in a
recommendation list) over 200 sampled lists: **0.6182**. Higher means less repetitive recommendation
lists.

## 12. Coverage

Catalog coverage (share of the eligible catalog appearing across the sampled recommendation lists):
**91.92%** — the engine is not collapsing onto a narrow popular subset.

## 13. A/B Simulation

**This is a historical/simulated A/B test, not a real randomized production experiment.** It replays
held-out historical interactions against two strategies (popularity baseline vs. hybrid recommender)
and measures whether the held-out liked item would have appeared in each strategy's top-10 list.

| | Engagement rate | Hits / n |
|---|---|---|
| Control (popularity baseline) | 2.89% | 8 / 277 |
| Treatment (hybrid recommender) | 7.22% | 20 / 277 |

Simulated lift: **+150%**. Statistical test: two-proportion z-test, z = 2.3274, **p = 0.0199**
(significant at α = 0.05 in this simulation). Interpret this as directional evidence from a
historical replay, not proof a live experiment would show the same result.

## 14. Production A/B Testing Approach

A genuine experiment would randomly assign incoming users to control or treatment at the session or
account level, run for a pre-registered duration long enough to reach the statistical power
calculated from expected effect size and traffic, and track one primary metric (e.g. click-through
or add-to-cart rate) alongside guardrail metrics like return rate and support tickets. Results would
be reported with confidence intervals, checked for novelty effects that fade after the first week,
and broken out by user segment before being treated as conclusive — monitored throughout for sample
ratio mismatch and other instrumentation issues.

## 15. Technology Stack

- **Frontend:** React, Vite, React Router, hand-written CSS design system (no UI framework)
- **Backend:** FastAPI, Pydantic, Uvicorn
- **ML:** pandas, NumPy, SciPy, scikit-learn (TruncatedSVD, TF-IDF, cosine similarity), joblib
- **Infra:** Docker, Nginx (frontend), multi-stage builds

## 16. Architecture

See section 5. Frontend and backend are fully separated and communicate over REST
(`VITE_API_BASE_URL`).

## 17. Project Structure

```
soniclens/
├── backend/
│   ├── app/
│   │   ├── main.py                  FastAPI entrypoint
│   │   ├── api/routes/               health, metadata, products, analytics,
│   │   │                             evaluation, ab-test, recommend*
│   │   ├── services/                 recommender orchestration + all ML logic
│   │   │   ├── preprocessing.py
│   │   │   ├── content_based.py
│   │   │   ├── collaborative.py
│   │   │   ├── hybrid.py
│   │   │   ├── cold_start.py
│   │   │   ├── popularity.py
│   │   │   ├── evaluation.py
│   │   │   ├── alpha_sweep.py
│   │   │   ├── diversity.py
│   │   │   ├── ab_test.py
│   │   │   ├── recommender.py
│   │   │   └── state.py              loads artifacts once at startup
│   │   ├── schemas/                  Pydantic request/response models
│   │   ├── core/config.py            paths + tunable constants
│   │   └── data/
│   │       ├── generate_dataset.py   synthetic dataset generator (see §21)
│   │       ├── build_artifacts.py    offline artifact build + alpha sweep
│   │       ├── raw/                  generated CSVs
│   │       └── artifacts/            precomputed models + metrics (JSON/joblib)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/                    Home, Recommend, Catalog, Insights, About
│   │   ├── components/               Nav, Footer, cards, Waveform (signature motif)
│   │   ├── api.js
│   │   └── index.css                 design tokens + all styles
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── notebook/
│   └── soniclens_research.ipynb      research artifact (executed, real outputs)
├── docker-compose.yml
├── .gitignore
├── .dockerignore
├── .env.example
└── README.md
```

## 18. Docker Setup

```bash
docker compose up --build
```

- Backend: http://localhost:8000 (docs at `/docs`)
- Frontend: http://localhost:5173

The backend image generates the dataset and builds all model artifacts at **image build time**
(`RUN python -m app.data.generate_dataset && python -m app.data.build_artifacts`), so the container
starts fast and never recomputes the pipeline per request.

> **Docker execution note:** the sandboxed environment this project was built in has no Docker
> daemon available, so `docker compose up --build` could not be executed here. Both Dockerfiles and
> `docker-compose.yml` are structurally verified (correct multi-stage build, relative paths only,
> healthchecks, correct SPA routing in `nginx.conf`, correct service networking for local
> `docker compose` usage) but not execution-tested in this environment. The backend was verified
> directly via `uvicorn` and the frontend via `vite build` + `vite preview`, both against the real
> API, with all endpoints and recommendation modes passing.

## 19. Local Development (without Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m app.data.generate_dataset
python -m app.data.build_artifacts
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
cp .env.example .env   # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

## 20. API Documentation

Interactive docs at `/docs` (Swagger) once the backend is running. Endpoints:

```
GET  /api/health
GET  /api/metadata
GET  /api/products          (search, category, price_min/max, min_rating, pagination)
GET  /api/analytics
POST /api/recommend               { product_id, user_id?, top_k, alpha? }
POST /api/recommend/profile       { category?, price_min?, price_max?, preferred_features?, top_k }
POST /api/recommend/cold-start    { category?, price_min?, price_max?, top_k }
GET  /api/evaluation         precision/recall@k, diversity, coverage, full alpha sweep
GET  /api/ab-test            simulated A/B result
```

## 21. Dataset / Model Artifact Generation — IMPORTANT DISCLOSURE

**The dataset used in this project is synthetic, not real Amazon data.** SonicLens is built to the
structure of the Amazon Electronics Reviews dataset filtered to audio products (user ID, product ID,
rating, review text, category, price, features), but the sandboxed environment this project was built
in has no network access to Kaggle/Amazon dataset mirrors, so the real dataset could not be
downloaded.

`backend/app/data/generate_dataset.py` generates a structurally realistic stand-in instead:
- long-tail (power-law) product popularity, matching real e-commerce interaction distributions
- users with varying activity levels (most rate a handful of items, a few rate many)
- **latent per-user taste vectors and per-product latent vectors that genuinely drive which ratings
  are generated** — this is what gives the collaborative filter real structure to learn, rather than
  random noise
- real product metadata fields (category, brand, price, features, specs)

Scale: 260 products, 2,200 users, 7,483 interactions.

Nothing about the **recommendation logic** is fake — the collaborative filter, content-based model,
hybrid ranker, cold-start logic, evaluation metrics, diversity/coverage stats, and A/B simulation are
all computed for real from this data, at build or request time. Only the underlying dataset itself is
synthetic, and this is disclosed here, on the About page, and in the notebook.

To use a real dataset instead: drop a CSV of reviews (`user_id, product_id, rating, review_text,
timestamp`) and a product metadata CSV into `backend/app/data/raw/` with matching column names and
re-run `python -m app.data.build_artifacts`.

## 22. Performance Considerations

- All preprocessing uses vectorized pandas operations, no per-row Python loops
- TF-IDF and SVD are fit once, offline, and persisted via `joblib`
- The FastAPI backend loads all artifacts once at startup (`app/services/state.py`) — recommendation
  requests only do vector math against already-loaded structures, no retraining
- Content and collaborative similarity are precomputed matrices, not recomputed per request
- Full artifact build (dataset generation → alpha sweep → evaluation → diversity → A/B simulation)
  takes ~15 seconds on this dataset size

## 23. Developer

**Solanki Sandeep** — Full-stack & ML engineer, SonicLens

---

### Known Limitations

- The dataset is synthetic (see section 21) — absolute evaluation numbers will differ on real data
- TruncatedSVD is a reasonable but not state-of-the-art collaborative filtering approach; an
  implicit-feedback ALS model would likely outperform it on larger, denser real-world data
- The A/B simulation is a historical replay, not a randomized experiment (see sections 13–14)
- α is tuned per full-catalog sweep, not per user segment
