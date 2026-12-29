# Mutation Impact AI — REST API Documentation

**Production Base URL:** `https://mutation-impact-ai.onrender.com`  
**Interactive OpenAPI / Swagger Docs:** `https://mutation-impact-ai.onrender.com/docs`  
**Local Docs:** `http://127.0.0.1:8000/docs`

> All probability outputs are **uncalibrated** research model scores, not clinical probabilities or medical diagnoses.

---

## 1. Root & System Endpoints

### `GET /`
- Returns **`307 Temporary Redirect`** to `/app/` when `frontend/dist` is present.
- Returns JSON metadata only as a fallback when `frontend/dist` is absent.

### `GET /health`
Returns operational status and model residency:

```json
{
  "status": "healthy",
  "service_name": "Mutation Impact AI",
  "version": "1.0.0",
  "model_loaded": true,
  "selected_model": "Random Forest"
}
```

When the model is not loaded, `status` is `"degraded"`, `model_loaded` is `false`, and `selected_model` is `null`.

---

## 2. Single Variant Prediction

### `POST /predict` (and `POST /api/predict`)

Predicts a research classification (`Benign` vs `Pathogenic`) for one human genetic variant. Unexpected extra fields are rejected (`extra="forbid"`).

#### Request Body (`application/json`)

```json
{
  "chromosome": "17",
  "position": 7673802,
  "reference_allele": "C",
  "alternate_allele": "T",
  "gene_symbol": "TP53",
  "variant_type": "single nucleotide variant",
  "hgvs_name": "NM_000546.5(TP53):c.844C>T (p.Arg282Trp)"
}
```

| Field | Type | Required | Constraints |
| :--- | :--- | :--- | :--- |
| `chromosome` | string | Yes | `1`–`22`, `X`, `Y`, `MT`/`M` (optional `chr` prefix) |
| `position` | integer | Yes | `1` ≤ position ≤ `300,000,000` (GRCh38) |
| `reference_allele` | string | Yes | Non-empty, max length `1000`, IUPAC `ACGTUN-` |
| `alternate_allele` | string | Yes | Non-empty, max length `1000`, IUPAC `ACGTUN-` |
| `gene_symbol` | string | No | Default `"UNKNOWN"`, max length `64` |
| `variant_type` | string | No | Default `"single nucleotide variant"`, max length `128` |
| `hgvs_name` | string | No | Optional, max length `256` |

#### Response (`200 OK`)

Includes all core prediction fields plus backward-compatible Phase 2 metadata (`model_status`, `probability_calibration_status`, `warnings`):

```json
{
  "classification": "Pathogenic",
  "probability_benign": 0.0993,
  "probability_pathogenic": 0.9007,
  "confidence_score": 0.9007,
  "risk_level": "Critical",
  "submitted_variant": {
    "chromosome": "17",
    "position": 7673802,
    "reference_allele": "C",
    "alternate_allele": "T",
    "gene_symbol": "TP53",
    "variant_type": "single nucleotide variant",
    "hgvs_name": "NM_000546.5(TP53):c.844C>T (p.Arg282Trp)"
  },
  "biological_features": {
    "chrom_num": 17,
    "relative_position": 0.0922,
    "is_snv": true,
    "mutation_mechanism": "CpG Transition (Spontaneous Deamination Hotspot)",
    "is_cpg_island_transition": true,
    "molecular_consequence": "Missense Amino Acid Substitution",
    "grantham_distance": 101.0,
    "charge_change": 1,
    "polarity_change": 1,
    "gene_pathogenicity_propensity": 0.5729
  },
  "external_annotation": {
    "gene_symbol": "TP53",
    "gene_description": "Tumor protein p53; cellular tumor antigen and sequence-specific DNA-binding transcription factor.",
    "ncbi_gene_id": "7157",
    "ensembl_id": "ENSG00000141510",
    "chromosome_location": "17p13.1",
    "source": "Curated Reference Annotation",
    "status": "Verified (Curated)"
  },
  "explanation": "The genetic variant chr17:7673802 (C>T) in gene TP53 is classified as Pathogenic ...",
  "scientific_disclaimer": "This application provides research-oriented machine learning predictions based on its training data. Predictions are not medical diagnoses and should not be used for clinical decision-making.",
  "model_version": "Random Forest (v1)",
  "model_status": "production_default",
  "probability_calibration_status": "uncalibrated",
  "warnings": [
    "Model probabilities are uncalibrated research outputs, not clinically validated probabilities."
  ]
}
```

#### Error Status Codes
- `422 Unprocessable Entity` — validation error (`detail` array of `{ loc, msg, type }`).
- `500 Internal Server Error` — safe generic message (stack traces are logged server-side only).
- `503 Service Unavailable` — model artifacts not loaded in memory.

---

## 3. Batch Inference

### `POST /api/predict/batch`
Accepts `{ "variants": [ ... ] }` with `min_length=1` and `max_length=100`. Returns `total_processed` and ordered `predictions`.

---

## 4. Model, Figure & Dataset Endpoints

| Endpoint | Description |
| :--- | :--- |
| `GET /api/model/info` | Active model architecture, comparative metrics, sample counts, feature importances, and `available_figures`. |
| `GET /api/model/figures/{filename}` | Streams PNG evaluation figures safely (path-traversal protected; supports exact lookup + allowlisted `confusion_matrix.png` alias for versioned artifacts). |
| `GET /api/dataset/summary` | Returns ClinVar extract counts, class balance, chromosome list, variant types, and `top_10_genes`. |
| `GET /api/external/gene/{gene_symbol}` | Ensembl REST lookup with 2s timeout (`connect=1s`), bounded LRU+TTL cache, and curated local fallback. |
