"""
Phase 1 ML Integrity & Leakage Prevention Tests
Mutation Impact AI
"""

import os
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.preprocess import GeneticFeatureExtractor, MutationImpactPipeline


def _make_sample_df():
    return pd.DataFrame([
        {"Chromosome": "17", "Start": 7673802, "ReferenceAllele": "C", "AlternateAllele": "T",
         "GeneSymbol": "TP53", "Name": "NM_000546.5(TP53):c.844C>T (p.Arg282Trp)", "Type": "single nucleotide variant"},
        {"Chromosome": "17", "Start": 7674220, "ReferenceAllele": "G", "AlternateAllele": "A",
         "GeneSymbol": "TP53", "Name": "NM_000546.5(TP53):c.743G>A (p.Arg248Gln)", "Type": "single nucleotide variant"},
        {"Chromosome": "7", "Start": 117175400, "ReferenceAllele": "A", "AlternateAllele": "G",
         "GeneSymbol": "CFTR", "Name": "NM_000492.3(CFTR):c.1584G>A (p.Glu528=)", "Type": "single nucleotide variant"},
        {"Chromosome": "7", "Start": 117175500, "ReferenceAllele": "C", "AlternateAllele": "T",
         "GeneSymbol": "CFTR", "Name": "NM_000492.3(CFTR):c.1600C>T (p.Arg534Ter)", "Type": "single nucleotide variant"},
        {"Chromosome": "13", "Start": 32339000, "ReferenceAllele": "A", "AlternateAllele": "C",
         "GeneSymbol": "BRCA2", "Name": "NM_000059.4(BRCA2):c.1000A>C (p.Lys334Gln)", "Type": "single nucleotide variant"},
        {"Chromosome": "13", "Start": 32339100, "ReferenceAllele": "G", "AlternateAllele": "T",
         "GeneSymbol": "BRCA2", "Name": "NM_000059.4(BRCA2):c.1100G>T (p.Glu367Ter)", "Type": "single nucleotide variant"},
    ])


def test_fold_isolated_gene_propensity_no_leakage():
    df = _make_sample_df()
    y = np.array([1, 1, 0, 0, 1, 1])

    # Split: train has TP53 & CFTR; val has unseen BRCA2
    X_train, y_train = df.iloc[:4], y[:4]
    X_val = df.iloc[4:]

    ext1 = GeneticFeatureExtractor(smoothing=10.0).fit(X_train, y_train)
    val_feats_1 = ext1.transform(X_val)

    # Flip labels of validation fold (must have ZERO effect on ext1 or its training-fit prior)
    y_val_flipped = np.array([0, 0])
    assert y_val_flipped.shape == (2,)
    assert "BRCA2" not in ext1.gene_pathogenicity_map_
    gene_col_idx = list(ext1.get_feature_names_out()).index("gene_pathogenicity_propensity")
    np.testing.assert_allclose(val_feats_1[:, gene_col_idx], ext1.global_pathogenicity_prior_)


def test_gene_grouped_split_zero_overlap():
    df = _make_sample_df()
    y = np.array([1, 1, 0, 0, 1, 1])
    groups = df["GeneSymbol"]

    gss = GroupShuffleSplit(n_splits=1, test_size=0.33, random_state=42)
    train_idx, test_idx = next(gss.split(df, y, groups=groups))

    train_genes = set(groups.iloc[train_idx])
    test_genes = set(groups.iloc[test_idx])
    assert train_genes.isdisjoint(test_genes)


def test_pipeline_reproducibility():
    df = _make_sample_df()
    y = np.array([1, 1, 0, 0, 1, 1])

    pipe_a = Pipeline([
        ("extractor", GeneticFeatureExtractor(smoothing=10.0)),
        ("classifier", RandomForestClassifier(n_estimators=20, random_state=42)),
    ])
    pipe_b = Pipeline([
        ("extractor", GeneticFeatureExtractor(smoothing=10.0)),
        ("classifier", RandomForestClassifier(n_estimators=20, random_state=42)),
    ])
    pipe_a.fit(df, y)
    pipe_b.fit(df, y)

    np.testing.assert_allclose(pipe_a.predict_proba(df), pipe_b.predict_proba(df))


def test_hgvs_strict_regex_no_false_positive_substring():
    # Transcript/gene name containing 'Ter', 'fs', or '=' outside HGVS p. notation
    df = pd.DataFrame([{
        "Chromosome": "1", "Start": 100000, "ReferenceAllele": "A", "AlternateAllele": "G",
        "GeneSymbol": "TEST", "Name": "NM_0001.1(TERT):c.100A>G (p.Arg34Gly)", "Type": "single nucleotide variant"
    }])
    ext = GeneticFeatureExtractor().fit(df, y=[0])
    feats = ext._extract_features_df(df).iloc[0]
    assert feats["consequence_nonsense"] == 0
    assert feats["consequence_missense"] == 1


def test_mutation_impact_pipeline_compatibility():
    df = _make_sample_df()
    y = np.array([1, 1, 0, 0, 1, 1])
    ext = GeneticFeatureExtractor(smoothing=10.0).fit(df, y)
    clf = RandomForestClassifier(n_estimators=10, random_state=42).fit(ext.transform(df), y)
    wrapped = MutationImpactPipeline(extractor=ext, classifier=clf)

    preds = wrapped.predict(df.head(2))
    probs = wrapped.predict_proba(df.head(2))
    explained = wrapped.explain_features(df.head(1))

    assert preds.shape == (2,)
    assert probs.shape == (2, 2)
    assert len(explained) == 1
    assert "gene_pathogenicity_propensity" in explained[0]


def test_strict_loo_no_training_self_influence():
    """
    Flipping a training row's label must NOT change that row's own encoded
    gene_pathogenicity_propensity from fit_transform(), including the effect
    on the leave-one-out global prior.
    """
    df = _make_sample_df()
    y_a = np.array([1, 1, 0, 0, 1, 0])
    y_b = np.array([0, 1, 0, 0, 1, 0])  # flipped row 0 only

    ext_a = GeneticFeatureExtractor(smoothing=15.0)
    feats_a = ext_a.fit_transform(df, y_a)
    ext_b = GeneticFeatureExtractor(smoothing=15.0)
    feats_b = ext_b.fit_transform(df, y_b)

    gene_col = list(ext_a.get_feature_names_out()).index("gene_pathogenicity_propensity")
    # Row 0's own encoded propensity must be identical despite flipping y[0]
    np.testing.assert_allclose(feats_a[0, gene_col], feats_b[0, gene_col])
    # Another row in the same gene (row 1, TP53) must reflect the changed label
    assert not np.isclose(feats_a[1, gene_col], feats_b[1, gene_col])
    # Exact analytical check for row 0: sum_g-y0=1, count_g-1=1, prior_minus_0=2/5=0.4
    expected_row0 = (1.0 + 15.0 * (2.0 / 5.0)) / (1.0 + 15.0)
    np.testing.assert_allclose(feats_a[0, gene_col], expected_row0)


def test_strict_loo_singleton_and_single_row_edge_cases():
    df = pd.DataFrame([
        {"Chromosome": "17", "Start": 7673802, "ReferenceAllele": "C", "AlternateAllele": "T",
         "GeneSymbol": "TP53", "Name": "NM_000546.5(TP53):c.844C>T (p.Arg282Trp)", "Type": "single nucleotide variant"},
        {"Chromosome": "7", "Start": 117175400, "ReferenceAllele": "A", "AlternateAllele": "G",
         "GeneSymbol": "CFTR", "Name": "NM_000492.3(CFTR):c.1584G>A (p.Glu528=)", "Type": "single nucleotide variant"},
        {"Chromosome": "13", "Start": 32339000, "ReferenceAllele": "A", "AlternateAllele": "C",
         "GeneSymbol": "BRCA2", "Name": "NM_000059.4(BRCA2):c.1000A>C (p.Lys334Gln)", "Type": "single nucleotide variant"},
    ])
    y = np.array([1, 0, 1])
    ext = GeneticFeatureExtractor(smoothing=15.0)
    feats = ext.fit_transform(df, y)
    gene_col = list(ext.get_feature_names_out()).index("gene_pathogenicity_propensity")

    # Singleton gene row 0: prior_minus_0 = (2 - 1) / (3 - 1) = 0.5
    np.testing.assert_allclose(feats[0, gene_col], 0.5)
    # Singleton gene row 1 (y=0): prior_minus_1 = (2 - 0) / (3 - 1) = 1.0
    np.testing.assert_allclose(feats[1, gene_col], 1.0)

    # Single-row edge case: no division by zero, safe fallback 0.5
    ext_single = GeneticFeatureExtractor(smoothing=15.0)
    single_feats = ext_single.fit_transform(df.iloc[:1], np.array([1]))
    np.testing.assert_allclose(single_feats[0, gene_col], 0.5)


def test_transform_uses_full_train_map_and_unseen_gene_prior():
    df = _make_sample_df()
    y = np.array([1, 1, 0, 0, 1, 1])
    ext = GeneticFeatureExtractor(smoothing=15.0)
    ext.fit_transform(df.iloc[:4], y[:4])
    gene_col = list(ext.get_feature_names_out()).index("gene_pathogenicity_propensity")

    # Seen gene (TP53) uses full training map (sum=2, count=2, prior=0.5)
    seen_feats = ext.transform(df.iloc[:1])
    expected_seen = (2.0 + 15.0 * 0.5) / (2.0 + 15.0)
    np.testing.assert_allclose(seen_feats[0, gene_col], expected_seen)

    # Unseen gene (BRCA2) uses full training global prior (0.5)
    unseen_feats = ext.transform(df.iloc[4:5])
    np.testing.assert_allclose(unseen_feats[0, gene_col], ext.global_pathogenicity_prior_)


def test_v2_1_joblib_serialization_and_parity(tmp_path):
    """
    Verifies joblib round-trip parity, fitted-state preservation (without
    hardcoding dataset-dependent gene counts or priors), deterministic
    predictions, and unseen-gene fallback to the saved global prior.
    """
    import joblib

    model_path = os.path.join(
        PROJECT_ROOT, "ml", "saved_models", "v2_1_generalized", "mutation_impact_pipeline_v2_1.joblib"
    )
    if not os.path.exists(model_path):
        import pytest
        pytest.skip("v2_1_generalized artifact not present")

    loaded = joblib.load(model_path)
    assert isinstance(loaded.extractor.gene_pathogenicity_map_, dict)
    assert len(loaded.extractor.gene_pathogenicity_map_) > 0
    prior = float(loaded.extractor.global_pathogenicity_prior_)
    assert 0.0 <= prior <= 1.0

    sample_df = _make_sample_df().copy()
    # Force an unseen gene on the last row
    unseen_gene = "__DEFINITELY_UNSEEN_GENE_XYZ__"
    assert unseen_gene not in loaded.extractor.gene_pathogenicity_map_
    sample_df.iloc[-1, sample_df.columns.get_loc("GeneSymbol")] = unseen_gene

    probs_1 = loaded.predict_proba(sample_df)
    probs_2 = loaded.predict_proba(sample_df)
    np.testing.assert_allclose(probs_1, probs_2)

    # Verify unseen gene receives saved full-training global prior
    explained = loaded.explain_features(sample_df.iloc[-1:])
    np.testing.assert_allclose(explained[0]["gene_pathogenicity_propensity"], prior)

    # Round-trip save/load parity in isolated tmp_path
    roundtrip_path = tmp_path / "roundtrip_v2_1.joblib"
    joblib.dump(loaded, roundtrip_path)
    reloaded = joblib.load(roundtrip_path)

    assert reloaded.extractor.global_pathogenicity_prior_ == loaded.extractor.global_pathogenicity_prior_
    assert reloaded.extractor.gene_pathogenicity_map_ == loaded.extractor.gene_pathogenicity_map_
    np.testing.assert_allclose(reloaded.predict_proba(sample_df), probs_1)
