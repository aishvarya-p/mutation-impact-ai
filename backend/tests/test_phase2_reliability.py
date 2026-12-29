"""
Phase 2 Backend Reliability & Security Tests
Mutation Impact AI
"""

import os
import sys
import time
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app.core.config import settings
from backend.app.core.model_loader import ModelManager
from backend.app.main import app
from backend.app.services import external_bio


def test_cors_no_wildcard_with_credentials():
    assert "*" not in settings.CORS_ORIGINS


def test_model_loader_atomic_failure_preserves_state():
    mgr = ModelManager()
    v1_dir = os.path.join(PROJECT_ROOT, "ml", "saved_models")
    mgr.load_artifacts(v1_dir)
    assert mgr.is_loaded is True
    assert mgr.active_model_status == "production_default"
    prev_pipeline = mgr.pipeline
    prev_version = mgr.active_pipeline_version

    with pytest.raises(FileNotFoundError):
        mgr.load_artifacts(os.path.join(PROJECT_ROOT, "ml", "saved_models", "__nonexistent_dir__"))

    # Previous valid state must remain untouched after failed reload
    assert mgr.is_loaded is True
    assert mgr.pipeline is prev_pipeline
    assert mgr.active_pipeline_version == prev_version
    assert mgr.active_model_status == "production_default"


def test_model_loader_explicit_v2_1_marked_experimental():
    mgr = ModelManager()
    v2_1_dir = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_1_generalized")
    mgr.load_artifacts(v2_1_dir)
    assert mgr.is_loaded is True
    assert mgr.active_pipeline_version == "v2_1_generalized"
    assert mgr.active_model_status == "experimental"


def test_prediction_validation_rejects_extra_and_oversized_fields():
    with TestClient(app) as client:
        # Unexpected extra field forbidden
        resp_extra = client.post("/api/predict", json={
            "chromosome": "17",
            "position": 7673802,
            "reference_allele": "C",
            "alternate_allele": "T",
            "gene_symbol": "TP53",
            "unexpected_field": "boom",
        })
        assert resp_extra.status_code == 422

        # Position beyond GRCh38 safety cap
        resp_pos = client.post("/api/predict", json={
            "chromosome": "17",
            "position": 999_999_999,
            "reference_allele": "C",
            "alternate_allele": "T",
            "gene_symbol": "TP53",
        })
        assert resp_pos.status_code == 422

        # Whitespace-only allele rejected
        resp_ws = client.post("/api/predict", json={
            "chromosome": "17",
            "position": 7673802,
            "reference_allele": "   ",
            "alternate_allele": "T",
            "gene_symbol": "TP53",
        })
        assert resp_ws.status_code == 422


def test_prediction_response_includes_integrity_metadata():
    with TestClient(app) as client:
        resp = client.post("/api/predict", json={
            "chromosome": "17",
            "position": 7673802,
            "reference_allele": "C",
            "alternate_allele": "T",
            "gene_symbol": "TP53",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_status"] in ("production_default", "experimental")
        assert data["probability_calibration_status"] == "uncalibrated"
        assert isinstance(data["warnings"], list) and len(data["warnings"]) >= 1


def test_external_cache_lru_ttl_and_ncbi_gene_id():
    external_bio._GENE_CACHE.clear()
    # Curated TP53 should populate ncbi_gene_id
    curated = external_bio.CURATED_GENE_PROFILES["TP53"]
    external_bio._cache_set("TP53", {
        "gene_symbol": "TP53",
        "gene_description": curated["description"],
        "ncbi_gene_id": curated["ncbi_id"],
        "ensembl_id": curated["ensembl_id"],
        "chromosome_location": curated["location"],
        "source": "Curated Reference Annotation",
        "status": "Verified (Curated)",
    })
    got = external_bio._cache_get("TP53")
    assert got is not None and got["ncbi_gene_id"] == "7157"

    # Simulate TTL expiration
    external_bio._GENE_CACHE["TP53"]["cached_at"] = time.time() - (external_bio.CACHE_TTL_SECONDS + 10)
    assert external_bio._cache_get("TP53") is None
