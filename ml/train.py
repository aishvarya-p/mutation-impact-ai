#!/usr/bin/env python3
"""
Model Training and Leak-Free Comparative Evaluation Pipeline (v2)
Mutation Impact AI - Genetic Mutation Impact Classifier

Phase 1 Integrity Corrections:
1. GeneticFeatureExtractor (and StandardScaler where applicable) are wrapped inside
   sklearn.pipeline.Pipeline so they are fitted independently inside EVERY CV fold.
   No validation-fold labels leak into gene_pathogenicity_propensity.
2. Model selection uses ONLY cross-validation metrics (NOT the holdout test set).
3. Final production pipeline is fitted on the full training set only after selection,
   and evaluated once on the holdout test set.
4. Adds a Gene-Grouped evaluation (GroupShuffleSplit + 5-fold GroupKFold by GeneSymbol)
   to quantify generalization to unseen genes.
5. Outputs are written to a versioned directory (default: ml/saved_models/v2_leakfree)
   so original v1 model artifacts remain untouched.
"""

import argparse
import json
import os
import sys
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    GroupKFold,
    GroupShuffleSplit,
    cross_validate,
)
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve,
    auc,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.preprocess import GeneticFeatureExtractor, MutationImpactPipeline


def build_candidate_models():
    return {
        "Random Forest": {
            "model": RandomForestClassifier(
                n_estimators=150, max_depth=16, min_samples_leaf=2, random_state=42, n_jobs=-1
            ),
            "use_scaled": False,
        },
        "HistGradientBoosting": {
            "model": HistGradientBoostingClassifier(
                max_iter=150, max_depth=12, min_samples_leaf=10, random_state=42
            ),
            "use_scaled": False,
        },
        "Logistic Regression": {
            "model": LogisticRegression(max_iter=1000, C=1.0, random_state=42),
            "use_scaled": True,
        },
        "Decision Tree": {
            "model": DecisionTreeClassifier(
                max_depth=12, min_samples_leaf=5, random_state=42
            ),
            "use_scaled": False,
        },
        "K-Nearest Neighbors": {
            "model": KNeighborsClassifier(n_neighbors=9, weights="distance"),
            "use_scaled": True,
        },
    }


def make_cv_pipeline(clf, use_scaled: bool, smoothing: float = 15.0) -> Pipeline:
    steps = [("extractor", GeneticFeatureExtractor(smoothing=smoothing))]
    if use_scaled:
        steps.append(("scaler", StandardScaler()))
    steps.append(("classifier", clf))
    return Pipeline(steps)


def evaluate_metrics(y_true, y_pred, y_prob) -> dict:
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    return {
        "test_accuracy": float(accuracy_score(y_true, y_pred)),
        "test_precision": float(precision_score(y_true, y_pred)),
        "test_recall": float(recall_score(y_true, y_pred)),
        "test_specificity": float(specificity),
        "test_f1": float(f1_score(y_true, y_pred)),
        "test_roc_auc": float(roc_auc_score(y_true, y_prob)),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }


def get_probabilities(pipe, X):
    if hasattr(pipe, "predict_proba"):
        return pipe.predict_proba(X)[:, 1]
    if hasattr(pipe, "decision_function"):
        return pipe.decision_function(X)
    return pipe.predict(X).astype(float)


def select_best_by_cv(cv_results: dict) -> str:
    """Selects winning model strictly from cross-validation metrics (never test set)."""
    return max(
        cv_results.keys(),
        key=lambda k: (
            cv_results[k]["cv_f1_mean"] * 0.4
            + cv_results[k]["cv_recall_mean"] * 0.3
            + cv_results[k]["cv_roc_mean"] * 0.3
        ),
    )


def run_cv_benchmark(X_train, y_train, cv, groups=None, smoothing: float = 15.0):
    candidates = build_candidate_models()
    cv_summary = {}
    for name, cfg in candidates.items():
        pipe = make_cv_pipeline(cfg["model"], cfg["use_scaled"], smoothing=smoothing)
        scores = cross_validate(
            pipe,
            X_train,
            y_train,
            groups=groups,
            cv=cv,
            scoring=["accuracy", "precision", "recall", "f1", "roc_auc"],
            n_jobs=-1,
        )
        cv_summary[name] = {
            "cv_accuracy_mean": float(scores["test_accuracy"].mean()),
            "cv_accuracy_std": float(scores["test_accuracy"].std()),
            "cv_precision_mean": float(scores["test_precision"].mean()),
            "cv_recall_mean": float(scores["test_recall"].mean()),
            "cv_f1_mean": float(scores["test_f1"].mean()),
            "cv_roc_mean": float(scores["test_roc_auc"].mean()),
        }
    return cv_summary


def compute_input_permutation_importance(pipe, X_eval, y_eval, n_repeats: int = 10, random_state: int = 42) -> dict:
    """
    Computes global, post-hoc permutation feature importance by permuting the
    original raw input feature columns through the complete fitted pipeline.
    Not used for model selection, feature engineering, or tuning.
    """
    perm = permutation_importance(
        pipe,
        X_eval,
        y_eval,
        scoring="roc_auc",
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=-1,
    )
    results = {}
    col_names = list(X_eval.columns)
    order = np.argsort(perm.importances_mean)[::-1]
    for idx in order:
        results[col_names[idx]] = {
            "mean": float(perm.importances_mean[idx]),
            "std": float(perm.importances_std[idx]),
        }
    return results


def run_training_pipeline(
    raw_path: str = "data/raw/clinvar_raw_variants.tsv",
    processed_dir: str = "data/processed",
    output_dir: str = "ml/saved_models/v2_1_generalized",
    smoothing: float = 15.0,
):
    print("=" * 80)
    print("  MUTATION IMPACT AI: LEAK-FREE ML PIPELINE (v2)")
    print("  Classification: Benign (0) vs Pathogenic (1)")
    print(f"  Output Directory: {output_dir}")
    print("=" * 80)

    os.makedirs(processed_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    fig_dir = os.path.join(output_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    # 1. Load dataset
    print(f"\n[1/7] Loading dataset from: {raw_path}")
    df = pd.read_csv(raw_path, sep="\t")
    print(f"      Initial records: {len(df):,} rows x {len(df.columns)} columns")

    # 2. Data cleaning
    print("\n[2/7] Cleaning and verifying dataset integrity...")
    df["GeneSymbol"] = df["GeneSymbol"].fillna("UNKNOWN").astype(str).str.strip().str.upper()
    df["Name"] = df["Name"].fillna("").astype(str).str.strip()
    df["Type"] = df["Type"].fillna("single nucleotide variant").astype(str).str.strip()
    df["Chromosome"] = df["Chromosome"].astype(str).str.replace("chr", "").str.strip()
    df["Start"] = pd.to_numeric(df["Start"], errors="coerce")
    df = df.dropna(subset=["Start", "Chromosome", "ReferenceAllele", "AlternateAllele", "BinaryClass"])
    df["Start"] = df["Start"].astype(np.int64)

    label_map = {"Benign": 0, "Pathogenic": 1}
    df["target"] = df["BinaryClass"].map(label_map)
    df = df.dropna(subset=["target"])
    df["target"] = df["target"].astype(int)

    feature_cols = ["Chromosome", "Start", "ReferenceAllele", "AlternateAllele", "GeneSymbol", "Name", "Type"]
    X = df[feature_cols].reset_index(drop=True)
    y = df["target"].reset_index(drop=True)
    groups = df["GeneSymbol"].reset_index(drop=True)

    # 3. Random Stratified Split (80/20) — leak-free CV inside pipeline
    print("\n[3/7] Running Random Stratified Split (80/20) with leak-free 5-Fold CV...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"      Train: {len(X_train):,} | Test: {len(X_test):,}")

    strat_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    random_cv_results = run_cv_benchmark(X_train, y_train, cv=strat_cv, smoothing=smoothing)

    # Select winning model strictly from CV metrics (NOT test set!)
    best_model_name = select_best_by_cv(random_cv_results)
    print(f"\n      Winner selected strictly by Stratified CV: {best_model_name}")
    print(f"      {'Model':<22} | {'CV Acc (±std)':<14} | {'CV Recall':<9} | {'CV F1':<9} | {'CV ROC':<9}")
    print("      " + "-" * 74)
    for m_name, res in random_cv_results.items():
        print(
            f"      {m_name:<22} | {res['cv_accuracy_mean']:.4f}±{res['cv_accuracy_std']:.3f} | "
            f"{res['cv_recall_mean']:<9.4f} | {res['cv_f1_mean']:<9.4f} | {res['cv_roc_mean']:<9.4f}"
        )

    # Fit winning model on full training set, then evaluate ONCE on holdout test set
    print("\n[4/7] Fitting candidate pipelines on training set and evaluating holdout test set...")
    candidates = build_candidate_models()
    random_eval_results = {}
    fitted_best_pipe = None
    best_y_prob = None

    for m_name, cfg in candidates.items():
        pipe = make_cv_pipeline(cfg["model"], cfg["use_scaled"], smoothing=smoothing)
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_prob = get_probabilities(pipe, X_test)
        test_metrics = evaluate_metrics(y_test, y_pred, y_prob)
        random_eval_results[m_name] = {**random_cv_results[m_name], **test_metrics}
        if m_name == best_model_name:
            fitted_best_pipe = pipe
            best_y_prob = y_prob

    # 5. Gene-Grouped Evaluation (unseen genes!)
    print("\n[5/7] Running Gene-Grouped Evaluation (GroupShuffleSplit + 5-Fold GroupKFold by GeneSymbol)...")
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    g_train_idx, g_test_idx = next(gss.split(X, y, groups=groups))
    Xg_train, Xg_test = X.iloc[g_train_idx], X.iloc[g_test_idx]
    yg_train, yg_test = y.iloc[g_train_idx], y.iloc[g_test_idx]
    gg_train = groups.iloc[g_train_idx]

    overlap_genes = set(groups.iloc[g_train_idx]).intersection(set(groups.iloc[g_test_idx]))
    print(f"      Grouped Train: {len(Xg_train):,} ({gg_train.nunique():,} genes) | "
          f"Grouped Test: {len(Xg_test):,} ({groups.iloc[g_test_idx].nunique():,} genes) | "
          f"Gene Overlap: {len(overlap_genes)}")

    group_cv = GroupKFold(n_splits=5)
    grouped_cv_results = run_cv_benchmark(
        Xg_train, yg_train, cv=group_cv, groups=gg_train, smoothing=smoothing
    )
    grouped_winner = select_best_by_cv(grouped_cv_results)
    print(f"      Winner selected strictly by Gene-Grouped CV: {grouped_winner}")

    grouped_eval_results = {}
    fitted_grouped_best_pipe = None
    for m_name, cfg in build_candidate_models().items():
        pipe = make_cv_pipeline(cfg["model"], cfg["use_scaled"], smoothing=smoothing)
        pipe.fit(Xg_train, yg_train)
        yg_pred = pipe.predict(Xg_test)
        yg_prob = get_probabilities(pipe, Xg_test)
        g_test_metrics = evaluate_metrics(yg_test, yg_pred, yg_prob)
        grouped_eval_results[m_name] = {**grouped_cv_results[m_name], **g_test_metrics}
        if m_name == grouped_winner:
            fitted_grouped_best_pipe = pipe

    # 6. Export versioned MutationImpactPipeline & post-hoc permutation importance
    print("\n[6/7] Exporting versioned Joblib pipeline, permutation importance & metadata...")
    extractor = fitted_best_pipe.named_steps["extractor"]
    scaler = fitted_best_pipe.named_steps.get("scaler", None)
    best_clf = fitted_best_pipe.named_steps["classifier"]
    feature_names = list(extractor.get_feature_names_out())

    pipeline_export = MutationImpactPipeline(
        extractor=extractor,
        classifier=best_clf,
        scaler=scaler,
    )
    pipeline_file = os.path.join(output_dir, "mutation_impact_pipeline_v2_1.joblib")
    joblib.dump(pipeline_export, pipeline_file)

    print("      Computing global post-hoc permutation importance on held-out test sets (original input features)...")
    perm_random = compute_input_permutation_importance(fitted_best_pipe, X_test, y_test)
    perm_grouped = compute_input_permutation_importance(fitted_grouped_best_pipe, Xg_test, yg_test)

    feature_importances = {}
    if hasattr(best_clf, "feature_importances_"):
        fi = best_clf.feature_importances_
        for fn, imp in sorted(zip(feature_names, fi), key=lambda x: x[1], reverse=True):
            feature_importances[fn] = float(imp)

    metrics_payload = {
        "pipeline_version": "v2_1_generalized",
        "encoding_strategy": "strict_loo_train_with_loo_global_prior",
        "selection_policy": "CV-only (0.4*cv_f1 + 0.3*cv_recall + 0.3*cv_roc_auc); test set held out",
        "selected_model": best_model_name,
        "selected_model_grouped": grouped_winner,
        "random_split_evaluation": random_eval_results,
        "models_evaluated": random_eval_results,
        "gene_grouped_evaluation": {
            "train_samples": int(len(Xg_train)),
            "test_samples": int(len(Xg_test)),
            "train_unique_genes": int(gg_train.nunique()),
            "test_unique_genes": int(groups.iloc[g_test_idx].nunique()),
            "gene_overlap_count": int(len(overlap_genes)),
            "models_evaluated": grouped_eval_results,
        },
        "training_samples": int(len(X_train)),
        "testing_samples": int(len(X_test)),
        "generated_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    with open(os.path.join(output_dir, "metrics.json"), "w", encoding="utf-8") as mf:
        json.dump(metrics_payload, mf, indent=2)

    metadata_payload = {
        "pipeline_version": "v2_1_generalized",
        "artifact_split": "random_stratified_train_80pct",
        "encoding_strategy": "strict_loo_train_with_loo_global_prior",
        "model_architecture": best_model_name,
        "classifier_params": best_clf.get_params(),
        "input_features": feature_cols,
        "feature_names": feature_names,
        "feature_importances": feature_importances,
        "explainability": {
            "method": "global_post_hoc_permutation_importance",
            "permuted_level": "original_input_features_through_full_pipeline",
            "scoring": "roc_auc",
            "n_repeats": 10,
            "random_state": 42,
            "note": (
                "Global post-hoc analysis only; not used for model selection, feature engineering, "
                "or tuning. No SHAP or local per-variant explanations are provided."
            ),
            "random_test": perm_random,
            "gene_grouped_test": perm_grouped,
        },
        "classes": ["Benign", "Pathogenic"],
        "target_mapping": {"Benign": 0, "Pathogenic": 1},
        "training_dataset": "NCBI ClinVar GRCh38 Cleaned Extract",
        "training_samples_count": int(len(X_train)),
        "testing_samples_count": int(len(X_test)),
        "global_pathogenicity_prior": float(extractor.global_pathogenicity_prior_),
        "genes_profiled": int(len(extractor.gene_pathogenicity_map_)),
    }
    with open(os.path.join(output_dir, "model_metadata.json"), "w", encoding="utf-8") as mdf:
        json.dump(metadata_payload, mdf, indent=2, default=str)

    # 7. Save comparison figure for random vs gene-grouped
    print("\n[7/7] Generating versioned evaluation figures...")
    cm = random_eval_results[best_model_name]["confusion_matrix"]
    cm_arr = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    plt.figure(figsize=(6, 5), dpi=300)
    plt.imshow(cm_arr, interpolation="nearest", cmap="Blues")
    plt.title(f"Confusion Matrix (v2 Leak-Free): {best_model_name}\n(Test Set N={len(y_test):,})")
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
    plt.savefig(os.path.join(fig_dir, "confusion_matrix_v2_1.png"))
    plt.close()

    # Random vs Gene-Grouped bar chart
    m_names = list(random_eval_results.keys())
    rand_f1 = [random_eval_results[m]["test_f1"] for m in m_names]
    grp_f1 = [grouped_eval_results[m]["test_f1"] for m in m_names]
    x = np.arange(len(m_names))
    w = 0.35
    plt.figure(figsize=(9, 5), dpi=300)
    plt.bar(x - w / 2, rand_f1, w, label="Random Split Test F1", color="#0f766e")
    plt.bar(x + w / 2, grp_f1, w, label="Gene-Grouped Test F1 (Unseen Genes)", color="#d97706")
    plt.xticks(x, [m.replace(" ", "\n") for m in m_names])
    plt.ylim([0.0, 1.05])
    plt.ylabel("F1-Score")
    plt.title("Random Variant Split vs. Gene-Grouped Split (Unseen Genes)")
    plt.legend()
    plt.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "random_vs_grouped_f1_v2_1.png"))
    plt.close()

    # Global post-hoc permutation importance bar chart (original input features)
    p_cols = list(perm_random.keys())[::-1]
    p_rand = [perm_random[c]["mean"] for c in p_cols]
    p_grp = [perm_grouped[c]["mean"] for c in p_cols]
    yp = np.arange(len(p_cols))
    h = 0.35
    plt.figure(figsize=(8, 5), dpi=300)
    plt.barh(yp - h / 2, p_rand, h, label="Random Test (ROC-AUC drop)", color="#0f766e")
    plt.barh(yp + h / 2, p_grp, h, label="Gene-Grouped Test (ROC-AUC drop)", color="#d97706")
    plt.yticks(yp, p_cols)
    plt.xlabel("Mean ROC-AUC Decrease (Permutation Importance, 10 repeats)")
    plt.title(f"Global Post-Hoc Permutation Importance: {best_model_name}\n(Original Input Features through Full Pipeline)")
    plt.legend()
    plt.grid(axis="x", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "permutation_importance_v2_1.png"))
    plt.close()

    print(f"\n[+] v2.1 Generalized Pipeline complete! Artifacts saved to: {output_dir}")
    print("    Original v1 and baseline v2_leakfree artifacts were NOT modified.")
    return metrics_payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train leak-free v2.1 Mutation Impact AI pipeline.")
    parser.add_argument("--raw-path", default="data/raw/clinvar_raw_variants.tsv")
    parser.add_argument("--processed-dir", default="data/processed")
    parser.add_argument("--output-dir", default="ml/saved_models/v2_1_generalized")
    parser.add_argument("--smoothing", type=float, default=15.0)
    args = parser.parse_args()
    run_training_pipeline(
        raw_path=args.raw_path,
        processed_dir=args.processed_dir,
        output_dir=args.output_dir,
        smoothing=args.smoothing,
    )
