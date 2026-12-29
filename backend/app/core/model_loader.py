"""
Model Loader Singleton
Mutation Impact AI - Backend
"""

import os
import sys
import json
import joblib
from typing import Optional, Dict, Any

from backend.app.core.config import settings, PROJECT_ROOT, resolve_model_paths

# Ensure project root is in sys.path so unpickling ml.preprocess works cleanly
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

class ModelManager:
    _instance: Optional["ModelManager"] = None
    
    def __init__(self):
        self.pipeline = None
        self.metrics: Dict[str, Any] = {}
        self.metadata: Dict[str, Any] = {}
        self.dataset_summary: Dict[str, Any] = {}
        self.active_model_dir: str = settings.MODEL_VERSION_DIR
        self.active_pipeline_version: str = "v1"
        self.active_model_status: str = "production_default"
        self.is_loaded: bool = False

    @classmethod
    def get_instance(cls) -> "ModelManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_artifacts(self, model_dir: Optional[str] = None):
        """
        Atomically loads and validates a model pipeline and metadata.
        Loads into local variables first so a failed reload never corrupts
        active state and never silently falls back to v1.
        """
        paths = resolve_model_paths(model_dir)
        resolved_dir = paths["model_dir"]
        model_path = paths["model_path"]
        metrics_path = paths["metrics_path"]
        metadata_path = paths["metadata_path"]

        if not os.path.isdir(resolved_dir):
            raise FileNotFoundError(f"Model directory not found: {os.path.basename(resolved_dir)}")
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"Required model pipeline file not found in: {os.path.basename(resolved_dir)}")

        print(f"[*] Loading model pipeline from: {model_path}")
        new_pipeline = joblib.load(model_path)
        if not hasattr(new_pipeline, "predict") or not hasattr(new_pipeline, "predict_proba"):
            raise ValueError("Loaded artifact does not implement required predict/predict_proba interface.")

        new_metrics: Dict[str, Any] = {}
        if os.path.isfile(metrics_path):
            with open(metrics_path, "r", encoding="utf-8") as f:
                new_metrics = json.load(f)

        new_metadata: Dict[str, Any] = {}
        if os.path.isfile(metadata_path):
            with open(metadata_path, "r", encoding="utf-8") as f:
                new_metadata = json.load(f)

        new_summary: Dict[str, Any] = self.dataset_summary
        if os.path.isfile(settings.DATASET_SUMMARY_PATH):
            with open(settings.DATASET_SUMMARY_PATH, "r", encoding="utf-8") as f:
                new_summary = json.load(f)

        new_version = (
            new_metadata.get("pipeline_version")
            or new_metrics.get("pipeline_version")
            or "v1"
        )
        is_default_dir = os.path.realpath(resolved_dir) == os.path.realpath(settings.DEFAULT_MODEL_DIR)
        new_status = "production_default" if is_default_dir else "experimental"

        # Atomic swap only after all required loads & validations succeed
        self.pipeline = new_pipeline
        self.metrics = new_metrics
        self.metadata = new_metadata
        self.dataset_summary = new_summary
        self.active_model_dir = resolved_dir
        self.active_pipeline_version = new_version
        self.active_model_status = new_status
        settings.MODEL_VERSION_DIR = resolved_dir
        settings.MODEL_PATH = model_path
        settings.METRICS_PATH = metrics_path
        settings.METADATA_PATH = metadata_path
        settings.FIGURES_DIR = paths["figures_dir"]
        self.is_loaded = True
        print(f"[+] Model artifacts ({self.active_pipeline_version}, {self.active_model_status}) loaded successfully!")

model_manager = ModelManager.get_instance()
