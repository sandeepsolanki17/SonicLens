# SonicLens

## Personalized Audio Product Recommendation Engine

SonicLens is a full-stack recommendation system designed to personalize audio-product discovery across headphones, earbuds, speakers, and other consumer-audio products.

It combines collaborative filtering, content-based recommendation, hybrid ranking, cold-start handling, evaluation metrics, and an A/B-test simulation into a complete machine-learning application with a React frontend and FastAPI backend.

---

## Live Demo

### Frontend

https://soniclens-web.onrender.com

### Backend API

https://soniclens-api.onrender.com

### API Documentation

https://soniclens-api.onrender.com/docs

### API Health

https://soniclens-api.onrender.com/api/health

### GitHub Repository

https://github.com/sandeepsolanki17/SonicLens

---

# Overview

Choosing an audio product can be difficult because users have different preferences for:

- Product type
- Price
- Brand
- Features
- Product specifications
- Previous interactions
- Rating behavior

SonicLens addresses this problem by combining multiple recommendation strategies instead of relying on a single algorithm.

The system can recommend products based on:

- Similar products
- User interaction history
- Product metadata
- User preference profiles
- Popularity
- Cold-start fallback strategies

The result is a complete recommendation pipeline exposed through a production-style REST API and an interactive React application.

---

# Key Features

| Feature | Description |
|---|---|
| Collaborative Filtering | Learns user-product preference patterns using matrix factorization |
| Content-Based Filtering | Recommends products using product metadata and TF-IDF similarity |
| Hybrid Recommendation | Combines collaborative and content-based signals |
| Cold-Start Handling | Provides recommendations for users/products with limited interaction history |
| Preference Profiles | Generates recommendations from explicit user preferences |
| Product Catalog | Search and browse the complete audio-product catalog |
| Explainable Recommendations | Provides recommendation reasons and supporting signals |
| Precision@K | Measures recommendation relevance |
| Recall@K | Measures retrieval performance |
| Diversity | Measures how varied recommendation lists are |
| Catalog Coverage | Measures how much of the catalog gets recommended |
| A/B Simulation | Compares hybrid recommendations against popularity-based recommendations |
| FastAPI Backend | Provides production-style REST API endpoints |
| React Frontend | Interactive recommendation and analytics interface |
| Docker | Full frontend/backend containerization |
| Responsive UI | Professional responsive user experience |

---

# Architecture

```text
                         SonicLens
                            │
             ┌──────────────┴──────────────┐
             │                             │
       React Frontend                 FastAPI Backend
          Vite + React                   Python
             │                             │
             │                             │
             └──────────────┬──────────────┘
                            │
                     Recommendation API
                            │
             ┌──────────────┼──────────────┐
             │              │              │
             ▼              ▼              ▼
      Collaborative     Content-Based    Popularity
       Filtering        Filtering        Baseline
             │              │              │
             └──────────────┼──────────────┘
                            │
                            ▼
                     Hybrid Ranker
                            │
                            ▼
                    Recommendation List
