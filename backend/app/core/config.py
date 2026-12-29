"""
Configuration and Application Settings
Mutation Impact AI - Backend
"""

import os
from pydantic import BaseModel

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

CANDIDATE_PIPELINE_FILENAMES = (
    "mutation_impact_pipeline_v2_1.joblib",
    "mutation_impact_pipeline_v2.joblib",
    "mutation_impact_pipeline.joblib",
)

def resolve_model_paths(model_dir: str | None = None) -> dict[str, str]:
    """Resolves model, metrics, metadata, and figures paths for a given artifact directory."""
    resolved_dir = model_dir or os.getenv("MODEL_VERSION_DIR") or os.path.join(PROJECT_ROOT, "ml", "saved_models")
    if not os.path.isabs(resolved_dir):
        resolved_dir = os.path.join(PROJECT_ROOT, resolved_dir)

    model_path = os.path.join(resolved_dir, "mutation_impact_pipeline.joblib")
    for fname in CANDIDATE_PIPELINE_FILENAMES:
        candidate = os.path.join(resolved_dir, fname)
        if os.path.exists(candidate):
            model_path = candidate
            break

    return {
        "model_dir": resolved_dir,
        "model_path": model_path,
        "metrics_path": os.path.join(resolved_dir, "metrics.json"),
        "metadata_path": os.path.join(resolved_dir, "model_metadata.json"),
        "figures_dir": os.path.join(resolved_dir, "figures"),
    }

_default_paths = resolve_model_paths()

def _parse_cors_origins() -> list[str]:
    env_val = os.getenv("CORS_ORIGINS", "")
    if env_val.strip():
        return [o.strip() for o in env_val.split(",") if o.strip() and o.strip() != "*"]
    return [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


class Settings(BaseModel):
    PROJECT_NAME: str = "Mutation Impact AI"
    PROJECT_TITLE: str = "AI-Based Prediction of Functional Impact of SNPs and Genetic Mutations"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    
    # Model Artifact Paths (defaults to v1: ml/saved_models)
    DEFAULT_MODEL_DIR: str = os.path.join(PROJECT_ROOT, "ml", "saved_models")
    MODEL_VERSION_DIR: str = _default_paths["model_dir"]
    MODEL_PATH: str = _default_paths["model_path"]
    METRICS_PATH: str = _default_paths["metrics_path"]
    METADATA_PATH: str = _default_paths["metadata_path"]
    FIGURES_DIR: str = _default_paths["figures_dir"]
    DATASET_SUMMARY_PATH: str = os.path.join(PROJECT_ROOT, "data", "processed", "dataset_summary.json")
    
    # CORS (explicit origins only; never combine wildcard '*' with allow_credentials=True)
    CORS_ORIGINS: list[str] = _parse_cors_origins()
    
    SCIENTIFIC_DISCLAIMER: str = (
        "This application provides research-oriented machine learning predictions based on its training data. "
        "Predictions are not medical diagnoses and should not be used for clinical decision-making."
    )

settings = Settings()
