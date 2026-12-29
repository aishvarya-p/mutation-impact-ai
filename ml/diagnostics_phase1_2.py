#!/usr/bin/env python3
"""
Phase 1.2: Calibration Diagnostics & Controlled Feature Ablations
Mutation Impact AI

Strictly read-only with respect to v1, v2_leakfree, and v2_1_generalized artifacts.
All outputs are written to ml/saved_models/v2_1_diagnostics/.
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
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import (
    GroupKFold,
    GroupShuffleSplit,
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.preprocess import GeneticFeatureExtractor, RE_MISSENSE
from ml.train import build_candidate_models, get_probabilities

RAW_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "clinvar_raw_variants.tsv")
V2_1_MODEL_PATH = os.path.join(
    PROJECT_ROOT, "ml", "saved_models", "v2_1_generalized", "mutation_impact_pipeline_v2_1.joblib"
)
OUT_DIR = os.path.join(PROJECT_ROOT, "ml", "saved_models", "v2_1_diagnostics")
FIG_DIR = os.path.join(OUT_DIR, "figures")

NAME_DERIVED_COLS = [
    "consequence_nonsense",
    "consequence_frameshift",
    "consequence_missense",
    "consequence_synonymous",
    "consequence_splice",
    "is_high_impact_lof",
    "grantham_dist",
    "charge_change",
    "polarity_change",
]


def load_clean_dataset():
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


def compute_calibration_stats(y_true, y_prob, n_bins: int = 10) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    brier = float(brier_score_loss(y_true, y_prob))
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_report = []

    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        count = int(mask.sum())
        if count > 0:
            mean_pred = float(y_prob[mask].mean())
            emp_pos = float(y_true[mask].mean())
            ece += (count / len(y_true)) * abs(emp_pos - mean_pred)
        else:
            mean_pred = None
            emp_pos = None
        bins_report.append({
            "bin": f"[{lo:.1f}, {hi:.1f}{']' if i == n_bins - 1 else ')'}",
            "count": count,
            "mean_pred": mean_pred,
            "empirical_positive_rate": emp_pos,
        })

    return {
        "n_samples": int(len(y_true)),
        "brier_score": brier,
        "ece_10_bins": float(ece),
        "bins": bins_report,
    }


class AblatedFeatureExtractor(BaseEstimator, TransformerMixin):
    """Wraps GeneticFeatureExtractor to apply a single controlled ablation mode."""

    def __init__(self, mode: str = "full_baseline", smoothing: float = 15.0):
        self.mode = mode
        self.smoothing = smoothing
        self.base_ = None
        self.drop_indices_ = []
        self.grantham_idx_ = None

    def _configure_indices(self):
        names = list(self.base_.get_feature_names_out())
        self.grantham_idx_ = names.index("grantham_dist")
        if self.mode == "no_name_features":
            self.drop_indices_ = [names.index(c) for c in NAME_DERIVED_COLS]
        elif self.mode == "no_gene_propensity":
            self.drop_indices_ = [names.index("gene_pathogenicity_propensity")]
        else:
            self.drop_indices_ = []

    def _apply_mode(self, arr, X):
        out = arr.copy()
        if self.mode == "no_hardcoded_grantham":
            names_series = X["Name"].fillna("").astype(str).reset_index(drop=True)
            is_genuine_missense = names_series.apply(lambda s: bool(RE_MISSENSE.search(s))).to_numpy()
            out[~is_genuine_missense, self.grantham_idx_] = 0.0
        elif self.drop_indices_:
            keep = [i for i in range(out.shape[1]) if i not in self.drop_indices_]
            out = out[:, keep]
        return out

    def fit(self, X, y=None):
        self.base_ = GeneticFeatureExtractor(smoothing=self.smoothing).fit(X, y)
        self._configure_indices()
        return self

    def fit_transform(self, X, y=None, **fit_params):
        self.base_ = GeneticFeatureExtractor(smoothing=self.smoothing)
        arr = self.base_.fit_transform(X, y)
        self._configure_indices()
        return self._apply_mode(arr, X)

    def transform(self, X):
        arr = self.base_.transform(X)
        return self._apply_mode(arr, X)


def run_calibration_diagnostics(X, y, groups):
    print("\n[1/2] Running Probability Calibration Diagnostics (read-only, no calibrator fitted)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    g_train_idx, g_test_idx = next(gss.split(X, y, groups=groups))
    Xg_train, Xg_test = X.iloc[g_train_idx], X.iloc[g_test_idx]
    yg_train, yg_test = y.iloc[g_train_idx], y.iloc[g_test_idx]

    report = {
        "note": (
            "Diagnostic evaluation of uncalibrated model probabilities on held-out test sets. "
            "No calibrators were fitted on test data. These are NOT calibrated clinical probabilities."
        ),
        "generated_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "evaluations": {},
    }

    # Random-split Random Forest (loaded from existing v2_1_generalized artifact)
    rf_v21 = joblib.load(V2_1_MODEL_PATH)
    probs_rf_rand = rf_v21.predict_proba(X_test)[:, 1]
    report["evaluations"]["random_split_Random_Forest"] = {
        "train_split": "random_stratified_80pct (N=16,000)",
        "eval_split": "random_stratified_test_20pct (N=4,000)",
        **compute_calibration_stats(y_test, probs_rf_rand),
    }

    # Gene-grouped RF, Logistic Regression, and KNN (fitted on Xg_train only)
    candidates = build_candidate_models()
    for model_name in ("Random Forest", "Logistic Regression", "K-Nearest Neighbors"):
        cfg = candidates[model_name]
        steps = [("extractor", GeneticFeatureExtractor(smoothing=15.0))]
        if cfg["use_scaled"]:
            steps.append(("scaler", StandardScaler()))
        steps.append(("classifier", cfg["model"]))
        pipe = Pipeline(steps)
        pipe.fit(Xg_train, yg_train)
        probs = get_probabilities(pipe, Xg_test)
        key = f"gene_grouped_{model_name.replace(' ', '_')}"
        report["evaluations"][key] = {
            "train_split": f"gene_grouped_80pct (N={len(Xg_train)}, genes={groups.iloc[g_train_idx].nunique()})",
            "eval_split": f"gene_grouped_test_20pct (N={len(Xg_test)}, genes={groups.iloc[g_test_idx].nunique()}, overlap=0)",
            **compute_calibration_stats(yg_test, probs),
        }

    with open(os.path.join(OUT_DIR, "calibration_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Reliability diagram plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), dpi=300)
    # Random split panel
    ax = axes[0]
    ax.plot([0, 1], [0, 1], "k--", label="Perfectly calibrated")
    ev = report["evaluations"]["random_split_Random_Forest"]
    xs = [b["mean_pred"] for b in ev["bins"] if b["count"] > 0]
    ys = [b["empirical_positive_rate"] for b in ev["bins"] if b["count"] > 0]
    ax.plot(xs, ys, marker="o", color="#0f766e", label=f"RF (Brier={ev['brier_score']:.3f}, ECE={ev['ece_10_bins']:.3f})")
    ax.set_title("Random Split (Held-Out Test N=4,000)")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Empirical Fraction Pathogenic")
    ax.legend()
    ax.grid(alpha=0.3)

    # Gene-grouped panel
    ax = axes[1]
    ax.plot([0, 1], [0, 1], "k--", label="Perfectly calibrated")
    colors = {"Random_Forest": "#0f766e", "Logistic_Regression": "#2563eb", "K-Nearest_Neighbors": "#d97706"}
    for short_name, color in colors.items():
        ev = report["evaluations"][f"gene_grouped_{short_name}"]
        xs = [b["mean_pred"] for b in ev["bins"] if b["count"] > 0]
        ys = [b["empirical_positive_rate"] for b in ev["bins"] if b["count"] > 0]
        label = f"{short_name.replace('_', ' ')} (Brier={ev['brier_score']:.3f}, ECE={ev['ece_10_bins']:.3f})"
        ax.plot(xs, ys, marker="o", color=color, label=label)
    ax.set_title("Gene-Grouped Split (Unseen Genes N=3,938)")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Empirical Fraction Pathogenic")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    plt.suptitle("Phase 1.2 Diagnostic Reliability Curves (Uncalibrated Model Probabilities)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "reliability_diagrams_v2_1.png"))
    plt.close()

    for k, v in report["evaluations"].items():
        print(f"      {k:<32} | Brier={v['brier_score']:.4f} | ECE={v['ece_10_bins']:.4f}")
    return report


def run_feature_ablations(X, y, groups):
    print("\n[2/2] Running Controlled Feature Ablations (training-only 5-fold CV)...")
    X_train, _, y_train, _ = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    g_train_idx, _ = next(gss.split(X, y, groups=groups))
    Xg_train, yg_train, gg_train = X.iloc[g_train_idx], y.iloc[g_train_idx], groups.iloc[g_train_idx]

    strat_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    group_cv = GroupKFold(n_splits=5)

    modes = ["full_baseline", "no_name_features", "no_gene_propensity", "no_hardcoded_grantham"]
    model_names = ["Random Forest", "Logistic Regression", "K-Nearest Neighbors", "HistGradientBoosting"]

    ablation_report = {
        "note": (
            "Training-only 5-fold CV ablations with strict LOO encoding and identical folds. "
            "Held-out test sets were NOT used for ablation comparison or selection."
        ),
        "generated_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "name_derived_cols_dropped_in_no_name": NAME_DERIVED_COLS,
        "random_cv": {},
        "grouped_cv": {},
    }

    for mode in modes:
        print(f"      Ablation: {mode}")
        ablation_report["random_cv"][mode] = {}
        ablation_report["grouped_cv"][mode] = {}
        for m_name in model_names:
            cfg = build_candidate_models()[m_name]
            steps = [("extractor", AblatedFeatureExtractor(mode=mode, smoothing=15.0))]
            if cfg["use_scaled"]:
                steps.append(("scaler", StandardScaler()))
            steps.append(("classifier", cfg["model"]))
            pipe = Pipeline(steps)

            r_scores = cross_validate(pipe, X_train, y_train, cv=strat_cv, scoring=["f1", "recall", "roc_auc"], n_jobs=-1)
            ablation_report["random_cv"][mode][m_name] = {
                "cv_f1_mean": float(r_scores["test_f1"].mean()),
                "cv_recall_mean": float(r_scores["test_recall"].mean()),
                "cv_roc_mean": float(r_scores["test_roc_auc"].mean()),
            }

            g_scores = cross_validate(
                pipe, Xg_train, yg_train, groups=gg_train, cv=group_cv, scoring=["f1", "recall", "roc_auc"], n_jobs=-1
            )
            ablation_report["grouped_cv"][mode][m_name] = {
                "cv_f1_mean": float(g_scores["test_f1"].mean()),
                "cv_recall_mean": float(g_scores["test_recall"].mean()),
                "cv_roc_mean": float(g_scores["test_roc_auc"].mean()),
            }

    with open(os.path.join(OUT_DIR, "ablation_report.json"), "w", encoding="utf-8") as f:
        json.dump(ablation_report, f, indent=2)

    # Bar chart comparing CV F1 across ablations for grouped CV
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=300)
    x = np.arange(len(modes))
    w = 0.2
    colors = ["#0f766e", "#2563eb", "#d97706", "#7c3aed"]
    for panel_idx, (title, key) in enumerate([("Random Stratified 5-Fold CV F1", "random_cv"), ("Gene-Grouped 5-Fold CV F1", "grouped_cv")]):
        ax = axes[panel_idx]
        for i, m_name in enumerate(model_names):
            vals = [ablation_report[key][m][m_name]["cv_f1_mean"] for m in modes]
            ax.bar(x + (i - 1.5) * w, vals, w, label=m_name, color=colors[i])
        ax.set_xticks(x)
        ax.set_xticklabels([m.replace("_", "\n") for m in modes], fontsize=8)
        ax.set_ylim([0.0, 1.05])
        ax.set_ylabel("CV F1-Score")
        ax.set_title(title)
        ax.legend(fontsize=8)
        ax.grid(axis="y", linestyle=":", alpha=0.5)

    plt.suptitle("Phase 1.2 Controlled Feature Ablations (Training-Only 5-Fold CV)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "ablation_cv_f1_v2_1.png"))
    plt.close()

    return ablation_report


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    X, y, groups = load_clean_dataset()
    run_calibration_diagnostics(X, y, groups)
    run_feature_ablations(X, y, groups)
    print(f"\n[+] Phase 1.2 diagnostics complete! Outputs saved to: {OUT_DIR}")


if __name__ == "__main__":
    main()
