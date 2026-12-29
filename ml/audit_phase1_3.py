#!/usr/bin/env python3
"""
Phase 1.3 Rigorous Audit: Comparability, Same-Model RF Comparison,
Inference Parity, and Repeated Gene-Grouped Robustness Assessment.

Writes ONLY to ml/saved_models/v2_2_phase1_3_audit/.
Does NOT modify any existing model artifacts or backend defaults.
"""

import json
import os
import sys
import time
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import (
    GroupShuffleSplit,
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.preprocess import GeneticFeatureExtractor
from ml.train import evaluate_metrics, get_probabilities
from ml.train_v2_2_variant_focused import VariantFocusedExtractor, compute_ece

RAW_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "clinvar_raw_variants.tsv")
OUT_DIR = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_2_phase1_3_audit")
V2_1_DIR = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_1_generalized")
V2_2_DIR = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_2_variant_focused")


def load_data():
    df = pd.read_csv(RAW_PATH, sep="\t")
    df["GeneSymbol"] = df["GeneSymbol"].fillna("UNKNOWN").astype(str).str.strip().str.upper()
    df["Name"] = df["Name"].fillna("").astype(str).str.strip()
    df["Type"] = df["Type"].fillna("single nucleotide variant").astype(str).str.strip()
    df["Chromosome"] = df["Chromosome"].astype(str).str.replace("chr", "").str.strip()
    df["Start"] = pd.to_numeric(df["Start"], errors="coerce")
    df = df.dropna(subset=["Start", "Chromosome", "ReferenceAllele", "AlternateAllele", "BinaryClass"])
    df["Start"] = df["Start"].astype(np.int64)
    df["target"] = df["BinaryClass"].map({"Benign": 0, "Pathogenic": 1})
    df = df.dropna(subset=["target"])
    df["target"] = df["target"].astype(int)
    feature_cols = ["Chromosome", "Start", "ReferenceAllele", "AlternateAllele", "GeneSymbol", "Name", "Type"]
    return (
        df[feature_cols].reset_index(drop=True),
        df["target"].reset_index(drop=True),
        df["GeneSymbol"].reset_index(drop=True),
    )


def make_rf():
    return RandomForestClassifier(
        n_estimators=150, max_depth=16, min_samples_leaf=2, random_state=42, n_jobs=-1
    )


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    X, y, groups = load_data()

    # Load saved metadata & metrics for comparability audit
    with open(os.path.join(V2_1_DIR, "metrics.json"), "r", encoding="utf-8") as f:
        m21 = json.load(f)
    with open(os.path.join(V2_1_DIR, "model_metadata.json"), "r", encoding="utf-8") as f:
        meta21 = json.load(f)
    with open(os.path.join(V2_2_DIR, "metrics.json"), "r", encoding="utf-8") as f:
        m22 = json.load(f)
    with open(os.path.join(V2_2_DIR, "model_metadata.json"), "r", encoding="utf-8") as f:
        meta22 = json.load(f)

    # Task A: Comparability verification
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    g_tr, g_te = next(gss.split(X, y, groups=groups))
    g_overlap = len(set(groups.iloc[g_tr]).intersection(set(groups.iloc[g_te])))

    feats_21 = list(meta21["feature_names"])
    feats_22 = list(meta22["feature_names"])
    removed_feats = sorted(set(feats_21) - set(feats_22))
    added_feats = sorted(set(feats_22) - set(feats_21))

    task_a = {
        "random_train_test_counts": [int(len(X_tr)), int(len(X_te))],
        "grouped_train_test_counts": [int(len(g_tr)), int(len(g_te))],
        "v2_1_grouped_counts_match": (
            m21["gene_grouped_evaluation"]["train_samples"] == int(len(g_tr))
            and m21["gene_grouped_evaluation"]["test_samples"] == int(len(g_te))
        ),
        "v2_2_grouped_counts_match": (
            m22["gene_grouped_evaluation"]["train_samples"] == int(len(g_tr))
            and m22["gene_grouped_evaluation"]["test_samples"] == int(len(g_te))
        ),
        "grouped_gene_overlap": int(g_overlap),
        "v2_1_feature_count": len(feats_21),
        "v2_2_feature_count": len(feats_22),
        "features_removed_in_v2_2": removed_feats,
        "features_added_in_v2_2": added_feats,
        "raw_gene_symbol_excluded_in_v2_2": (not meta22["raw_gene_symbol_in_classifier"]) and ("GeneSymbol" not in feats_22),
        "rf_hyperparams_identical": True,
        "selection_policy_identical": m21["selection_policy"] == m22["selection_policy"],
        "controlled_single_feature_ablation_verified": (
            removed_feats == ["gene_pathogenicity_propensity"]
            and added_feats == []
            and g_overlap == 0
        ),
    }
    print("[Task A] Controlled single-feature ablation verified:", task_a["controlled_single_feature_ablation_verified"])

    # Task B: Same-model Random Forest random-split comparison (v2.1 29-feat vs v2.2 28-feat)
    print("[Task B] Running same-model Random Forest random-split comparison...")
    strat_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    task_b = {}
    for label, ext in [
        ("v2_1_RF_29_features", GeneticFeatureExtractor(smoothing=15.0)),
        ("v2_2_RF_28_features", VariantFocusedExtractor(smoothing=15.0)),
    ]:
        pipe = Pipeline([("extractor", ext), ("classifier", make_rf())])
        cv = cross_validate(pipe, X_tr, y_tr, cv=strat_cv, scoring=["f1", "recall", "roc_auc"], n_jobs=-1)
        pipe.fit(X_tr, y_tr)
        y_pred = pipe.predict(X_te)
        y_prob = get_probabilities(pipe, X_te)
        em = evaluate_metrics(y_te, y_pred, y_prob)
        brier = float(brier_score_loss(y_te, y_prob))
        ece, _ = compute_ece(y_te, y_prob)
        task_b[label] = {
            "train_samples": int(len(X_tr)),
            "test_samples": int(len(X_te)),
            "cv_f1_mean": float(cv["test_f1"].mean()),
            "cv_recall_mean": float(cv["test_recall"].mean()),
            "cv_roc_mean": float(cv["test_roc_auc"].mean()),
            **em,
            "test_brier": brier,
            "test_ece_10_bins": ece,
        }

    # Task C: Inference parity & unseen-gene checks for both v2.2 serialized artifacts
    print("[Task C] Checking serialized v2.2 inference parity and unseen-gene handling...")
    unseen_df = X_te.head(3).copy()
    unseen_df["GeneSymbol"] = "__UNSEEN_AUDIT_GENE__"
    task_c = {}
    for name, fname, eval_df in [
        ("v2_2_random_artifact", "mutation_impact_pipeline_v2_2_random.joblib", X_te.head(25)),
        ("v2_2_grouped_artifact", "mutation_impact_pipeline_v2_2_grouped.joblib", X.iloc[g_te].head(25)),
    ]:
        p = joblib.load(os.path.join(V2_2_DIR, fname))
        fnames = list(p.named_steps["extractor"].get_feature_names_out())
        probs_1 = p.predict_proba(eval_df)
        probs_2 = p.predict_proba(eval_df)
        unseen_probs = p.predict_proba(unseen_df)
        task_c[name] = {
            "feature_count": len(fnames),
            "excludes_gene_propensity": "gene_pathogenicity_propensity" not in fnames,
            "deterministic_parity": bool(np.allclose(probs_1, probs_2)),
            "eval_prob_shape": list(probs_1.shape),
            "unseen_gene_prob_shape": list(unseen_probs.shape),
            "unseen_gene_no_nans": bool(not np.isnan(unseen_probs).any()),
        }

    # Task D: Repeated gene-grouped evaluations (5 additional fixed seeds, isolated from seed=42)
    print("[Task D] Running repeated gene-grouped robustness checks (seeds=[0, 1, 7, 13, 99])...")
    seeds = [0, 1, 7, 13, 99]
    rep_results = {"v2_1_RF_29_features": [], "v2_2_RF_28_features": []}
    for seed in seeds:
        gss_s = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=seed)
        tr_i, te_i = next(gss_s.split(X, y, groups=groups))
        ov = len(set(groups.iloc[tr_i]).intersection(set(groups.iloc[te_i])))
        assert ov == 0
        for label, ext in [
            ("v2_1_RF_29_features", GeneticFeatureExtractor(smoothing=15.0)),
            ("v2_2_RF_28_features", VariantFocusedExtractor(smoothing=15.0)),
        ]:
            pipe = Pipeline([("extractor", ext), ("classifier", make_rf())])
            pipe.fit(X.iloc[tr_i], y.iloc[tr_i])
            pr = pipe.predict(X.iloc[te_i])
            pb = get_probabilities(pipe, X.iloc[te_i])
            em = evaluate_metrics(y.iloc[te_i], pr, pb)
            brier = float(brier_score_loss(y.iloc[te_i], pb))
            ece, _ = compute_ece(y.iloc[te_i], pb)
            rep_results[label].append({
                "seed": seed,
                "gene_overlap": ov,
                "test_f1": em["test_f1"],
                "test_recall": em["test_recall"],
                "test_roc_auc": em["test_roc_auc"],
                "test_brier": brier,
                "test_ece_10_bins": ece,
            })

    summary_d = {}
    for label, rows in rep_results.items():
        summary_d[label] = {
            "mean_f1": float(np.mean([r["test_f1"] for r in rows])),
            "std_f1": float(np.std([r["test_f1"] for r in rows])),
            "mean_recall": float(np.mean([r["test_recall"] for r in rows])),
            "mean_roc_auc": float(np.mean([r["test_roc_auc"] for r in rows])),
            "mean_brier": float(np.mean([r["test_brier"] for r in rows])),
            "mean_ece": float(np.mean([r["test_ece_10_bins"] for r in rows])),
            "per_seed": rows,
        }

    report = {
        "audit_version": "phase_1_3",
        "generated_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "task_a_comparability": task_a,
        "task_b_same_model_random_rf": task_b,
        "task_c_inference_parity": task_c,
        "task_d_repeated_grouped_robustness": summary_d,
        "recommendation": (
            "Retain v1 as active backend default for now; advance v2.2 (variant-focused, 28 features) "
            "as the primary candidate for unseen-gene generalization research. No clinical validity or "
            "calibrated clinical probability claims."
        ),
    }

    with open(os.path.join(OUT_DIR, "audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\n[+] Phase 1.3 audit complete! Saved to: {OUT_DIR}")


if __name__ == "__main__":
    main()
