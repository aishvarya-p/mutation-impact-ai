# Mutation Impact AI

A computational genomics research and educational platform for exploring human genetic variant classification, variant-derived computational features, and machine learning model behaviour.

**Live Application:** [https://mutation-impact-ai.onrender.com/](https://mutation-impact-ai.onrender.com/) · **API Documentation:** [https://mutation-impact-ai.onrender.com/docs](https://mutation-impact-ai.onrender.com/docs) · **Health Check:** [https://mutation-impact-ai.onrender.com/health](https://mutation-impact-ai.onrender.com/health)

> **Research & Educational Use Only:** Mutation Impact AI is **not** a medical diagnostic tool. Model probability outputs are **uncalibrated** research estimates derived from historical ClinVar records and must not be used for clinical decision-making.

---

## Overview

Mutation Impact AI helps bioinformatics students, computational biology learners, and ML/genomics researchers explore how sequence-level and HGVS-derived features behave across curated **NCBI ClinVar (GRCh38)** variant records.

The deployed production service runs as a single **Render Free-tier Python web service** (Blueprint-managed via `render.yaml`), where FastAPI serves both the REST API and the built React/TypeScript frontend on the same origin.

## Application Views

| Overview Dashboard | Variant Analysis |
| :---: | :---: |
| ![Mutation Impact AI overview dashboard showing dataset summary and model snapshot](docs/screenshots/dashboard_view.png) | ![Variant Analysis console showing TP53 p.Arg282Trp classification, uncalibrated score, and Ensembl annotation](docs/screenshots/predict_view.png) |

| Model Performance | Dataset Exploration |
| :---: | :---: |
| ![Model Performance page displaying five-algorithm comparison table and confusion matrix](docs/screenshots/performance_view.png) | ![Dataset Exploration page displaying ClinVar GRCh38 class balance, top genes, and variant types](docs/screenshots/dataset_view.png) |

## Key Features

- **Interactive Variant Analysis:** Submit GRCh38 coordinates, alleles, gene symbol, and optional HGVS notation (or load example presets) to inspect classification, uncalibrated model score, extracted features, model status, warnings, and optional Ensembl annotations.
- **Model Performance Explorer:** Compare five scikit-learn classifiers across accuracy, precision, recall, specificity, F1-score, and ROC-AUC, with confusion matrix, ROC, precision–recall, and feature importance figures.
- **Dataset Exploration:** ClinVar GRCh38 dataset statistics, binary class balance bar, top 10 represented genes, variant types, and feature group explanations.
- **Methodology & Limitations:** Transparent walkthrough of the 6-step ML pipeline, versioned model history (`v1`, `v2.1`, `v2.2`), and responsible-use caveats.
- **Backend Reliability:** Atomic model loading, env-configurable `MODEL_VERSION_DIR` and `CORS_ORIGINS`, strict Pydantic v2 validation (`extra="forbid"`), bounded LRU+TTL cache for external annotations, and safe error handling.

## Technology Stack

- **Frontend:** React 18 (`^18.3.1`), TypeScript (`^5.4.5`), Vite (`^5.3.1`), Tailwind CSS (`^3.4.4`), Lucide icons
- **Backend:** FastAPI, Pydantic v2, Uvicorn, HTTPX (Python `3.12.10` on Render)
- **ML Pipeline:** `scikit-learn==1.8.0`, `numpy==2.6.0`, `pandas==3.1.2`, `joblib==1.6.0`, `matplotlib==3.11.2`
- **Deployment:** Render Blueprint (`render.yaml`, Python `3.12.10`, Node `20`, single-service `plan: free`)

## Production Model vs. Experimental Research Models

| Version | Status | Feature Set | Purpose & Key Finding |
| :--- | :--- | :--- | :--- |
| **`v1`** (`ml/saved_models/`) | **Production Default** | 29 features (incl. gene propensity) | Active artifact loaded by Render and local backend by default (`mutation_impact_pipeline.joblib`). |
| **`v2.1`** (`ml/saved_models/v2_1_generalized/`) | Experimental (local/ignored) | 29 features (strict LOO encoding) | Removes training-row self-influence inside gene propensity and global prior. Random RF test F1: `0.9121`; grouped RF test F1: `0.6530`. |
| **`v2.2`** (`ml/saved_models/v2_2_variant_focused/`) | Experimental (local/ignored) | 28 features (excludes `gene_pathogenicity_propensity`) | Variant-focused research candidate. Grouped RF test F1: **`0.8401`** (ROC-AUC `0.9092`, Brier `0.1204`, ECE `0.0258`); random RF test F1: `0.8610`. |

> **Important:** Repeated gene-grouped evaluations (0 gene overlap) are internal robustness checks, **not** external clinical validation. Experimental `v2_*` directories are excluded from Git via `.gitignore` and are not deployed as default.

## Dataset Provenance & Evaluation Snapshot

- **Source:** NCBI ClinVar `variant_summary.txt.gz` (GRCh38 assembly), deduplicated on `chr:pos:ref>alt`.
- **Labels:** Benign (`0`) vs. Pathogenic (`1`). Conflicting classifications, VUS, and unannotated records were excluded.
- **Note:** ClinVar contains submissions with varying review statuses; this project does not claim every record is peer-reviewed. The balanced extract does not represent population prevalence.

### Production Default (`v1`) — Random Stratified Holdout Test Set (`N = 4,000`)

| Model | 5-Fold CV Acc (±std) | Test Acc | Precision | Recall | Specificity | F1-Score | ROC-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest (Default)** | `0.9207 ± 0.007` | `90.48%` | `88.86%` | `92.55%` | `88.40%` | `0.9067` | `0.9705` |
| HistGradientBoosting | `0.9246 ± 0.005` | `90.65%` | `89.70%` | `91.85%` | `89.45%` | `0.9076` | `0.9708` |
| Decision Tree | `0.9101 ± 0.007` | `89.80%` | `88.38%` | `91.65%` | `87.95%` | `0.8999` | `0.9435` |
| K-Nearest Neighbors | `0.8991 ± 0.007` | `89.70%` | `88.17%` | `91.70%` | `87.70%` | `0.8990` | `0.9550` |
| Logistic Regression | `0.9062 ± 0.005` | `89.12%` | `87.60%` | `91.15%` | `87.10%` | `0.8934` | `0.9594` |

## Local Development

```bash
# 1. Backend virtual environment (Python 3.12)
python -m venv .venv
.venv\Scripts\activate          # Windows (source .venv/bin/activate on macOS/Linux)
pip install -r backend/requirements.txt

# 2. Frontend dependencies & production build
cd frontend
npm ci
npm run build
cd ..

# 3. Start FastAPI (serves API + built frontend at /app/)
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- Open `http://127.0.0.1:8000/` (redirects `307` to `/app/`)
- Interactive API docs: `http://127.0.0.1:8000/docs`

### Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `MODEL_VERSION_DIR` | `ml/saved_models` (`v1`) | Optional override to load an experimental local artifact directory |
| `CORS_ORIGINS` | Local dev origins | Comma-separated allowed origins (wildcard `*` rejected with credentials) |
| `PORT` | Supplied by Render | HTTP bind port for production startup |

## API Quickstart

```bash
curl -X POST https://mutation-impact-ai.onrender.com/predict \
  -H "Content-Type: application/json" \
  -d '{
    "chromosome": "17",
    "position": 7673802,
    "reference_allele": "C",
    "alternate_allele": "T",
    "gene_symbol": "TP53",
    "variant_type": "single nucleotide variant",
    "hgvs_name": "NM_000546.5(TP53):c.844C>T (p.Arg282Trp)"
  }'
```

See [docs/API.md](docs/API.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [docs/DATASET.md](docs/DATASET.md) for complete reference documentation.

## Testing

```bash
pytest tests/test_ml_integrity.py tests/test_ml_pipeline.py backend/tests/test_api.py backend/tests/test_phase2_reliability.py -v
```

Latest verified run: **`29 passed, 1 warning in 8.13s`** (warning is `StarletteDeprecationWarning` regarding `httpx` in `TestClient`).

## References

1. Landrum MJ, et al. (2020). ClinVar: improving access to variant interpretations and supporting evidence. *Nucleic Acids Research*, 48(D1):D835–D844.
2. Richards S, et al. (2015). Standards and guidelines for the interpretation of sequence variants: a joint consensus recommendation of the ACMG and AMP. *Genetics in Medicine*, 17(5):405–424.
3. Grantham R. (1974). Amino acid difference formula to help explain protein evolution. *Science*, 185(4154):862–864.

## License

Original source code and documentation in this repository are licensed under the [MIT License](LICENSE). Third-party datasets (including NCBI ClinVar extracts), external APIs (Ensembl), fonts (Google Fonts), icons (Lucide), and software dependencies remain subject to their respective licences, terms of use, and attribution requirements. Please review those terms before redistributing or reusing external materials.
