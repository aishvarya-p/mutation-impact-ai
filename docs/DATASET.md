# ClinVar Variant Dataset Documentation

**Mutation Impact AI — Data Provenance, Filtering, Feature Groups & Limitations**

## 1. Primary Source

- **Repository:** National Center for Biotechnology Information (NCBI) ClinVar
- **Public URL:** `https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz`
- **Portal:** [https://www.ncbi.nlm.nih.gov/clinvar/](https://www.ncbi.nlm.nih.gov/clinvar/)
- **Genome Reference Build:** GRCh38 (hg38)

## 2. Filtering & Label Hygiene

1. **Assembly:** Retained `Assembly == 'GRCh38'`.
2. **Chromosomes:** `1`–`22`, `X`, `Y`, and `MT`/`M`.
3. **Alleles:** Non-empty `ReferenceAlleleVCF` and `AlternateAlleleVCF`.
4. **Binary Label Mapping:**
   - **Class 0 (`Benign`):** *Benign*, *Likely benign*, *Benign/Likely benign*.
   - **Class 1 (`Pathogenic`):** *Pathogenic*, *Likely pathogenic*, *Pathogenic/Likely pathogenic*.
   - **Excluded:** Conflicting interpretations, *Uncertain significance* (VUS), and unannotated records.
5. **Deduplication:** Deduplicated on `Chromosome:PositionVCF:ReferenceAlleleVCF>AlternateAlleleVCF`.

## 3. Dataset Composition

| Attribute | Value |
| :--- | :--- |
| Total Cleaned Records | `20,000` |
| Benign Variants (Class 0) | `10,000` (50.0%) |
| Pathogenic Variants (Class 1) | `10,000` (50.0%) |
| Training Partition (80% stratified) | `16,000` |
| Held-out Test Partition (20% stratified) | `4,000` |

## 4. Feature Groups (29 Engineered Predictors in v1 / v2.1; 28 in v2.2)

- **Variant-Level:** `chrom_num`, `rel_pos`, `log_pos`, `ref_len`, `alt_len`, `length_diff`, `is_snv`, `is_deletion`, `is_insertion`, `is_frameshift`, `is_inframe`.
- **Nucleotide Chemistry:** `is_transition`, `is_transversion`, `is_cpg_transition`, `is_C_to_T`, `is_G_to_A`, `is_T_to_C`, `is_A_to_G`, `is_transv_exchange`.
- **Molecular Consequence (HGVS-derived):** `consequence_nonsense`, `consequence_frameshift`, `consequence_missense`, `consequence_synonymous`, `consequence_splice`, `is_high_impact_lof`, `grantham_dist`, `charge_change`, `polarity_change`.
- **Gene-Level Context:** `gene_pathogenicity_propensity` (smoothed empirical Bayes prior fitted strictly on training folds; excluded in the `v2.2` variant-focused experiment).

## 5. Limitations

- Not every ClinVar submission is peer-reviewed; review status and submitter counts vary across records.
- Historical ClinVar data exhibits submission bias toward heavily studied genes and clinical panels.
- The balanced `50/50` extract does **not** represent real-world population prevalence.
- Model probability scores are **uncalibrated** and must not be interpreted as clinical probabilities.
- Performance on this dataset or on repeated gene-grouped splits does **not** establish external clinical validation.
