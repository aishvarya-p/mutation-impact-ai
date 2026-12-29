#!/usr/bin/env python3
"""
Phase 1.2 Task B: Variant-Focused Experiment (v2_2_variant_focused)
Mutation Impact AI

Excludes ONLY `gene_pathogenicity_propensity` while keeping all other 28
engineered features unchanged. Raw `GeneSymbol` never enters the classifier.
All outputs are written exclusively to ml/saved_models/v2_2_variant_focused/.
Does NOT overwrite v1, v2_leakfree, v2_1_generalized, or v2_1_diagnostics.
"""

import json
import os
import sys
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import (
    GroupKFold,
    GroupShuffleSplit,
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.preprocess import GeneticFeatureExtractor
from ml.train import evaluate_metrics, get_probabilities, select_best_by_cv

RAW_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "clinvar_raw_variants.tsv")
OUT_DIR = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_2_variant_focused")
FIG_DIR = os.path.join(OUT_DIR, "figures")
EXCLUDED_FEATURE = "gene_pathogenicity_propensity"


class VariantFocusedExtractor(BaseEstimator, TransformerMixin):
    """Wraps GeneticFeatureExtractor and excludes ONLY gene_pathogenicity_propensity."""

    def __init__(self, smoothing: float = 15.0):
        self.smoothing = smoothing
        self.base_ = None
        self.keep_indices_ = []
        self.feature_names_ = []

    def _configure(self):
        all_names = list(self.base_.get_feature_names_out())
        assert EXCLUDED_FEATURE in all_names, f"{EXCLUDED_FEATURE} missing from extractor output"
        self.keep_indices_ = [i for i, n in enumerate(all_names) if n != EXCLUDED_FEATURE]
        self.feature_names_ = [all_names[i] for i in self.keep_indices_]
        assert len(self.feature_names_) == len(all_names) - 1
        assert EXCLUDED_FEATURE not in self.feature_names_

    def fit(self, X, y=None):
        self.base_ = GeneticFeatureExtractor(smoothing=self.smoothing).fit(X, y)
        self._configure()
        return self

    def fit_transform(self, X, y=None, **fit_params):
        self.base_ = GeneticFeatureExtractor(smoothing=self.smoothing)
        arr = self.base_.fit_transform(X, y)
        self._configure()
        return arr[:, self.keep_indices_]

    def transform(self, X):
        arr = self.base_.transform(X)
        return arr[:, self.keep_indices_]

    def get_feature_names_out(self, input_features=None):
        return np.array(self.feature_names_)


def build_candidates():
    return {
        "Random Forest": {
            "model": RandomForestClassifier(
                n_estimators=150, max_depth=16, min_samples_leaf=2, random_state=42, n_jobs=-1
            ),
            "use_scaled": False,
        },
        "Logistic Regression": {
            "model": LogisticRegression(max_iter=1000, C=1.0, random_state=42),
            "use_scaled": True,
        },
        "K-Nearest Neighbors": {
            "model": KNeighborsClassifier(n_neighbors=9, weights="distance"),
            "use_scaled": True,
        },
        "HistGradientBoosting": {
            "model": HistGradientBoostingClassifier(
                max_iter=150, max_depth=12, min_samples_leaf=10, random_state=42
            ),
            "use_scaled": False,
        },
    }


def make_pipe(cfg):
    steps = [("extractor", VariantFocusedExtractor(smoothing=15.0))]
    if cfg["use_scaled"]:
        steps.append(("scaler", StandardScaler()))
    steps.append(("classifier", cfg["model"]))
    return Pipeline(steps)


def compute_ece(y_true, y_prob, n_bins: int = 10) -> tuple[float, list[dict]]:
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            mp = float(y_prob[mask].mean())
            ep = float(y_true[mask].mean())
            ece += (cnt / len(y_true)) * abs(ep - mp)
        else:
            mp, ep = None, None
        bins.append({
            "bin": f"[{lo:.1f}, {hi:.1f}{']' if i == n_bins - 1 else ')'}",
            "count": cnt,
            "mean_pred": mp,
            "empirical_positive_rate": ep,
        })
    return float(ece), bins


def run_experiment():
    os.makedirs(FIG_DIR, exist_ok=True)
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
    X = df[feature_cols].reset_index(drop=True)
    y = df["target"].reset_index(drop=True)
    groups = df["GeneSymbol"].reset_index(drop=True)

    # Identical random stratified split & CV
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
    strat_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    print("[1/4] Random Stratified 5-Fold CV (variant-focused, 28 features)...")
    rand_cv = {}
    for name, cfg in build_candidates().items():
        sc = cross_validate(
            make_pipe(cfg), X_train, y_train, cv=strat_cv,
            scoring=["accuracy", "precision", "recall", "f1", "roc_auc"], n_jobs=-1
        )
        rand_cv[name] = {
            "cv_accuracy_mean": float(sc["test_accuracy"].mean()),
            "cv_accuracy_std": float(sc["test_accuracy"].std()),
            "cv_precision_mean": float(sc["test_precision"].mean()),
            "cv_recall_mean": float(sc["test_recall"].mean()),
            "cv_f1_mean": float(sc["test_f1"].mean()),
            "cv_roc_mean": float(sc["test_roc_auc"].mean()),
        }
    rand_winner = select_best_by_cv(rand_cv)
    print(f"      Random CV winner: {rand_winner}")

    # Identical gene-grouped split & CV
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    g_tr, g_te = next(gss.split(X, y, groups=groups))
    Xg_train, Xg_test = X.iloc[g_tr], X.iloc[g_te]
    yg_train, yg_test = y.iloc[g_tr], y.iloc[g_te]
    gg_train = groups.iloc[g_tr]
    overlap = len(set(groups.iloc[g_tr]).intersection(set(groups.iloc[g_te])))
    group_cv = GroupKFold(n_splits=5)

    print("[2/4] Gene-Grouped 5-Fold CV (variant-focused, 28 features)...")
    grp_cv = {}
    for name, cfg in build_candidates().items():
        sc = cross_validate(
            make_pipe(cfg), Xg_train, yg_train, groups=gg_train, cv=group_cv,
            scoring=["accuracy", "precision", "recall", "f1", "roc_auc"], n_jobs=-1
        )
        grp_cv[name] = {
            "cv_accuracy_mean": float(sc["test_accuracy"].mean()),
            "cv_accuracy_std": float(sc["test_accuracy"].std()),
            "cv_precision_mean": float(sc["test_precision"].mean()),
            "cv_recall_mean": float(sc["test_recall"].mean()),
            "cv_f1_mean": float(sc["test_f1"].mean()),
            "cv_roc_mean": float(sc["test_roc_auc"].mean()),
        }
    grp_winner = select_best_by_cv(grp_cv)
    print(f"      Grouped CV winner: {grp_winner}")

    # Fit winning pipelines ONLY on their training splits and evaluate ONCE on held-out test sets
    print("[3/4] Fitting winners and evaluating untouched held-out test sets...")
    rand_pipe = make_pipe(build_candidates()[rand_winner])
    rand_pipe.fit(X_train, y_train)
    r_pred = rand_pipe.predict(X_test)
    r_prob = get_probabilities(rand_pipe, X_test)
    r_metrics = evaluate_metrics(y_test, r_pred, r_prob)
    r_brier = float(brier_score_loss(y_test, r_prob))
    r_ece, r_bins = compute_ece(y_test, r_prob)
    r_metrics.update({"test_brier": r_brier, "test_ece_10_bins": r_ece, "calibration_bins": r_bins})

    grp_pipe = make_pipe(build_candidates()[grp_winner])
    grp_pipe.fit(Xg_train, yg_train)
    g_pred = grp_pipe.predict(Xg_test)
    g_prob = get_probabilities(grp_pipe, Xg_test)
    g_metrics = evaluate_metrics(yg_test, g_pred, g_prob)
    g_brier = float(brier_score_loss(yg_test, g_prob))
    g_ece, g_bins = compute_ece(yg_test, g_prob)
    g_metrics.update({"test_brier": g_brier, "test_ece_10_bins": g_ece, "calibration_bins": g_bins})

    # Verify exact feature count & exclusion
    rand_feat_names = list(rand_pipe.named_steps["extractor"].get_feature_names_out())
    grp_feat_names = list(grp_pipe.named_steps["extractor"].get_feature_names_out())
    assert len(rand_feat_names) == 28 and EXCLUDED_FEATURE not in rand_feat_names
    assert rand_feat_names == grp_feat_names

    # Save separate artifacts
    print("[4/4] Saving v2.2 artifacts and figures...")
    joblib.dump(rand_pipe, os.path.join(OUT_DIR, "mutation_impact_pipeline_v2_2_random.joblib"))
    joblib.dump(grp_pipe, os.path.join(OUT_DIR, "mutation_impact_pipeline_v2_2_grouped.joblib"))

    metrics_payload = {
        "pipeline_version": "v2_2_variant_focused",
        "excluded_feature": EXCLUDED_FEATURE,
        "feature_count": len(rand_feat_names),
        "selection_policy": "CV-only (0.4*cv_f1 + 0.3*cv_recall + 0.3*cv_roc_auc); test set held out",
        "selected_model_random": rand_winner,
        "selected_model_grouped": grp_winner,
        "random_split_evaluation": {
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "cv_results": rand_cv,
            "winner_test_metrics": r_metrics,
        },
        "gene_grouped_evaluation": {
            "train_samples": int(len(Xg_train)),
            "test_samples": int(len(Xg_test)),
            "train_unique_genes": int(gg_train.nunique()),
            "test_unique_genes": int(groups.iloc[g_te].nunique()),
            "gene_overlap_count": int(overlap),
            "cv_results": grp_cv,
            "winner_test_metrics": g_metrics,
        },
        "generated_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    with open(os.path.join(OUT_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    metadata_payload = {
        "pipeline_version": "v2_2_variant_focused",
        "excluded_feature": EXCLUDED_FEATURE,
        "feature_names": rand_feat_names,
        "raw_gene_symbol_in_classifier": False,
        "artifacts": {
            "random_winner": {
                "filename": "mutation_impact_pipeline_v2_2_random.joblib",
                "selected_model": rand_winner,
                "train_split": "random_stratified_80pct",
                "eval_split": "random_stratified_test_20pct",
            },
            "grouped_winner": {
                "filename": "mutation_impact_pipeline_v2_2_grouped.joblib",
                "selected_model": grp_winner,
                "train_split": "gene_grouped_80pct",
                "eval_split": "gene_grouped_test_20pct",
            },
        },
        "note": (
            "Research experiment only; probabilities are uncalibrated diagnostic outputs, "
            "not clinical probabilities. Not deployed as backend default."
        ),
    }
    with open(os.path.join(OUT_DIR, "model_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata_payload, f, indent=2)

    # Figures
    cm = r_metrics["confusion_matrix"]
    cm_arr = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    plt.figure(figsize=(6, 5), dpi=300)
    plt.imshow(cm_arr, interpolation="nearest", cmap="Blues")
    plt.title(f"Confusion Matrix (v2.2 Variant-Focused): {rand_winner}\n(Random Test N={len(y_test):,})")
    plt.colorbar(fraction=0.046, pad=0.04)
    plt.xticks([0, 1], ["Benign (0)", "Pathogenic (1)"])
    plt.yticks([0, 1], ["Benign (0)", "Pathogenic (1)"])
    plt.xlabel("Predicted Label")
    plt.ylabel("True ClinVar Label")
    thresh = cm_arr.max() / 2.0
    for i in range(2):
        for j in range(2):
            plt.text(j, i, f"{cm_arr[i, j]:,}", ha="center", va="center",
                     color="white" if cm_arr[i, j] > thresh else "#0f172a")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "confusion_matrix_v2_2.png"))
    plt.close()

    # Random vs Grouped CV F1 comparison
    m_names = list(rand_cv.keys())
    x = np.arange(len(m_names))
    w = 0.35
    plt.figure(figsize=(9, 5), dpi=300)
    plt.bar(x - w / 2, [rand_cv[m]["cv_f1_mean"] for m in m_names], w, label="Random 5-Fold CV F1", color="#0f766e")
    plt.bar(x + w / 2, [grp_cv[m]["cv_f1_mean"] for m in m_names], w, label="Gene-Grouped 5-Fold CV F1", color="#d97706")
    plt.xticks(x, [m.replace(" ", "\n") for m in m_names])
    plt.ylim([0.0, 1.05])
    plt.ylabel("CV F1-Score")
    plt.title("v2.2 Variant-Focused (No Gene Propensity): Random vs. Gene-Grouped CV F1")
    plt.legend()
    plt.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "random_vs_grouped_f1_v2_2.png"))
    plt.close()

    # Reliability diagram
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), dpi=300)
    for ax, title, bins, brier, ece, label in [
        (axes[0], "Random Test (Variant-Focused)", r_bins, r_brier, r_ece, rand_winner),
        (axes[1], "Gene-Grouped Test (Unseen Genes)", g_bins, g_brier, g_ece, grp_winner),
    ]:
        ax.plot([0, 1], [0, 1], "k--", label="Perfectly calibrated")
        xs = [b["mean_pred"] for b in bins if b["count"] > 0]
        ys = [b["empirical_positive_rate"] for b in bins if b["count"] > 0]
        ax.plot(xs, ys, marker="o", color="#0f766e", label=f"{label} (Brier={brier:.3f}, ECE={ece:.3f})")
        ax.set_title(title)
        ax.set_xlabel("Mean Predicted Probability")
        ax.set_ylabel("Empirical Fraction Pathogenic")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    plt.suptitle("v2.2 Variant-Focused Reliability Curves (Uncalibrated Probabilities)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "reliability_diagrams_v2_2.png"))
    plt.close()

    print(f"\n[+] v2.2 Variant-Focused complete! Artifacts saved to: {OUT_DIR}")


if __name__ == "__main__":
    run_experiment()
