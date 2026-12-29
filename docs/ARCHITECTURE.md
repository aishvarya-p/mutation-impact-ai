# Mutation Impact AI — System Architecture

Mutation Impact AI is a single-service computational genomics research and educational platform deployed on Render (`plan: free`, Blueprint-managed via `render.yaml`).

## 1. High-Level Architecture

- **Frontend (`frontend/`):** React 18, TypeScript, Vite, Tailwind CSS (`Plus Jakarta Sans`, `Newsreader`, `IBM Plex Mono`). Hash-based navigation (`#dashboard`, `#predict`, `#performance`, `#dataset`, `#about`). Built to `frontend/dist/` and served by FastAPI at `/app/` and `/assets`.
- **Backend (`backend/`):** FastAPI + Pydantic v2 + Uvicorn (`uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`).
  - `GET /` redirects (`307`) to `/app/` when `frontend/dist` exists.
  - `ModelManager` loads `ml/saved_models/mutation_impact_pipeline.joblib` (**v1 default**) atomically into memory once during lifespan startup.
  - `MODEL_VERSION_DIR` optionally selects an alternative local artifact directory without code changes.
  - `external_bio.py` queries Ensembl REST with `httpx.Timeout(2.0, connect=1.0)`, bounded LRU cache (max `256`, TTL `3600s`), and curated local fallback. Failed lookups are never permanently cached.
- **ML Pipeline (`ml/`):**
  - `preprocess.py`: `GeneticFeatureExtractor` (strict leave-one-out encoding with leave-one-out global prior in `fit_transform()`, full-training map in `transform()`) and `MutationImpactPipeline`.
  - `train.py`: leak-free CV-only model selection across random stratified and gene-grouped splits.
  - `diagnostics_phase1_2.py`: Brier/ECE calibration diagnostics and training-only CV feature ablations.
  - `train_v2_2_variant_focused.py`: 28-feature experiment excluding `gene_pathogenicity_propensity`.
  - `audit_phase1_3.py`: comparability, same-model RF random comparison, serialized parity, and repeated grouped robustness checks.

## 2. Key Directories

```text
render.yaml                               # Render Blueprint (Python 3.12.10, Node 20, plan: free)
backend/
  app/
    main.py                               # FastAPI entry, / redirect, /health, /predict, SPA mount
    api/routes.py                         # /api/* endpoints & safe figure serving
    api/schemas.py                        # Pydantic v2 schemas (extra="forbid")
    core/config.py                        # Env-driven MODEL_VERSION_DIR & CORS_ORIGINS
    core/model_loader.py                  # Atomic ModelManager singleton
    services/prediction_service.py        # Inference & research metadata assembly
    services/external_bio.py              # Ensembl lookup + bounded LRU+TTL cache
  requirements.txt                        # Pinned ML versions (scikit-learn==1.8.0)
  tests/
    test_api.py                           # API integration tests
    test_phase2_reliability.py            # Loader atomicity, CORS, validation, cache tests
frontend/
  index.html                              # Exact Lucide Dna favicon & fonts
  src/pages/                              # Dashboard, Predict, ModelPerformance, Dataset, About
  src/services/api.ts                     # Relative-URL API client & 422 formatter
  src/types/index.ts                      # TypeScript interfaces
ml/
  preprocess.py                           # Feature extractor & pipeline wrapper
  train.py                                # v2 training pipeline
  diagnostics_phase1_2.py                 # Calibration & ablation diagnostics
  train_v2_2_variant_focused.py           # v2.2 28-feature experiment
  audit_phase1_3.py                       # Phase 1.3 reproducibility audit
  saved_models/                           # v1 production default (tracked in Git)
tests/
  test_ml_integrity.py                    # Strict LOO, fold isolation & serialization parity
  test_ml_pipeline.py                     # Grantham & inference unit tests
```
