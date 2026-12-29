import React from 'react';
import { ShieldAlert, ExternalLink, ArrowRight } from 'lucide-react';

const PIPELINE_STEPS = [
  {
    step: '01',
    title: 'Dataset Acquisition',
    desc: 'Public human genetic variant records are extracted from NCBI ClinVar (GRCh38 assembly) and deduplicated by genomic coordinate key.',
  },
  {
    step: '02',
    title: 'Cleaning & Preprocessing',
    desc: 'Conflicting classifications, VUS, and unannotated rows are excluded. Remaining labels are mapped to Benign (0) and Pathogenic (1).',
  },
  {
    step: '03',
    title: 'Feature Extraction',
    desc: 'Up to 29 computational features are derived from coordinates, alleles, nucleotide chemistry, HGVS consequence notation, and training-fold gene propensity.',
  },
  {
    step: '04',
    title: 'Model Training',
    desc: 'Candidate scikit-learn classifiers (Random Forest, HistGradientBoosting, Logistic Regression, Decision Tree, KNN) are fitted strictly on training folds.',
  },
  {
    step: '05',
    title: 'Evaluation & Comparison',
    desc: 'Selection uses cross-validation only. Random stratified splits and gene-grouped splits (0 gene overlap) are evaluated separately.',
  },
  {
    step: '06',
    title: 'Variant Exploration',
    desc: 'The FastAPI service serves predictions, extracted features, model status, calibration notices, and optional Ensembl annotations.',
  },
];

const FEATURE_GROUPS = [
  {
    title: 'Variant-Level Information',
    desc: 'Chromosome index, normalized and log-scaled position, allele lengths, length delta, and indel framing indicators.',
  },
  {
    title: 'Nucleotide Chemistry',
    desc: 'Transition vs. transversion classification, CpG deamination indicator (C>T / G>A), and single-nucleotide substitution flags.',
  },
  {
    title: 'Molecular Consequence',
    desc: 'HGVS-parsed consequence flags (nonsense, frameshift, splice, synonymous, missense), Grantham physicochemical distance, charge, and polarity change.',
  },
  {
    title: 'Gene-Level Context',
    desc: 'Smoothed empirical Bayes gene pathogenicity propensity fitted on training folds only. Present in v1/v2.1; excluded in the v2.2 variant-focused experiment.',
  },
];

export const AboutPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-5 sm:px-8 py-10 space-y-14">
      {/* Page Introduction */}
      <div className="border-b border-line pb-8 space-y-3 max-w-3xl">
        <p className="font-mono text-xs text-teal font-medium">About &amp; Methodology</p>
        <h1 className="font-serif text-3xl sm:text-4xl font-medium text-ink leading-tight">
          Understanding genetic variation through machine learning.
        </h1>
        <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
          An educational research environment exploring how computational features and machine
          learning can help investigate genetic variant classification. It is not a clinical
          diagnostic system.
        </p>
      </div>

      {/* What is Mutation Impact AI? */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-4">
          <h2 className="font-serif text-2xl text-ink">What is Mutation Impact AI?</h2>
        </div>
        <div className="lg:col-span-8 space-y-4 text-sm text-ink-muted leading-relaxed">
          <p>
            DNA sequencing routinely uncovers thousands of genetic variants—differences in
            nucleotide sequence relative to a reference genome such as GRCh38. Distinguishing
            variants that are neutral from those that may disrupt protein function is a central
            computational biology challenge.
          </p>
          <p>
            Mutation Impact AI lets students, learners, and researchers inspect how sequence-level
            and HGVS-derived computational features relate to historical ClinVar labels using
            transparent scikit-learn pipelines. Emphasis is placed on honest evaluation, leakage
            prevention, and clearly communicating what model scores can—and cannot—tell us.
          </p>
        </div>
      </section>

      {/* Methodology & ML Pipeline */}
      <section className="border-t border-line pt-10 space-y-6">
        <div className="space-y-1 max-w-2xl">
          <h2 className="font-serif text-2xl text-ink">Methodology &amp; ML Pipeline</h2>
          <p className="text-xs text-ink-muted">
            End-to-end research workflow from raw public ClinVar records to interactive exploration.
          </p>
        </div>

        <ol className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-6">
          {PIPELINE_STEPS.map((item) => (
            <li key={item.step} className="border-t-2 border-teal/40 pt-3 space-y-1.5">
              <div className="font-mono text-xs text-teal font-semibold">{item.step}</div>
              <h3 className="text-sm font-semibold text-ink">{item.title}</h3>
              <p className="text-xs text-ink-muted leading-relaxed">{item.desc}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* Research Integrity & Model Evaluation */}
      <section className="bg-white border border-line rounded-xl p-6 sm:p-8 space-y-6">
        <div className="space-y-1 max-w-3xl">
          <h2 className="font-serif text-2xl text-ink">Research Integrity &amp; Model Versions</h2>
          <p className="text-xs text-ink-muted leading-relaxed">
            The repository preserves separate versioned artifacts to keep experiments transparent
            and reproducible without silently altering the active backend default.
          </p>
        </div>

        <div className="divide-y divide-line border-t border-b border-line text-xs">
          <div className="py-4 grid grid-cols-1 md:grid-cols-12 gap-2">
            <div className="md:col-span-3 font-mono font-semibold text-ink">v1 (Production Default)</div>
            <div className="md:col-span-9 text-ink-muted leading-relaxed">
              Active default backend artifact (<code className="font-mono bg-canvas px-1 rounded">ml/saved_models/</code>). Random Forest classifier trained with 29 features on the ClinVar GRCh38 extract.
            </div>
          </div>
          <div className="py-4 grid grid-cols-1 md:grid-cols-12 gap-2">
            <div className="md:col-span-3 font-mono font-semibold text-teal">v2.1 (Strict LOO)</div>
            <div className="md:col-span-9 text-ink-muted leading-relaxed">
              Experimental pipeline exploring strict leave-one-out gene propensity encoding (including a leave-one-out global prior) inside <code className="font-mono bg-canvas px-1 rounded">sklearn.pipeline.Pipeline</code> with CV-only selection.
            </div>
          </div>
          <div className="py-4 grid grid-cols-1 md:grid-cols-12 gap-2">
            <div className="md:col-span-3 font-mono font-semibold text-teal">v2.2 (Variant-Focused)</div>
            <div className="md:col-span-9 text-ink-muted leading-relaxed">
              Experimental 28-feature configuration excluding <code className="font-mono bg-canvas px-1 rounded">gene_pathogenicity_propensity</code>. Showed stronger unseen-gene performance than v2.1 across repeated grouped-split evaluations (0 gene overlap), though repeated grouped splits are <strong>not</strong> external validation.
            </div>
          </div>
        </div>

        <p className="text-[11px] text-ink-muted leading-relaxed">
          All model probability scores are uncalibrated outputs and must not be interpreted as
          clinical probabilities. Evaluation on available ClinVar records does not guarantee
          performance on unseen genes, novel variants, or clinical populations.
        </p>
      </section>

      {/* Computational Features */}
      <section className="space-y-5">
        <div className="space-y-1">
          <h2 className="font-serif text-2xl text-ink">Computational Feature Groups</h2>
          <p className="text-xs text-ink-muted">
            Not every model version uses every group—for example, v2.2 excludes gene-level context.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {FEATURE_GROUPS.map((g) => (
            <div key={g.title} className="bg-white border border-line rounded-xl p-5 space-y-1.5">
              <h3 className="text-sm font-semibold text-ink">{g.title}</h3>
              <p className="text-xs text-ink-muted leading-relaxed">{g.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Responsible Use & Limitations */}
      <section className="bg-coral-soft border border-coral/30 rounded-xl p-6 space-y-3 text-xs text-ink">
        <div className="flex items-center gap-2 font-semibold text-coral-dark">
          <ShieldAlert className="w-4 h-4" />
          <span>Responsible Use &amp; Limitations</span>
        </div>
        <ul className="list-disc list-inside space-y-1.5 text-ink-muted leading-relaxed">
          <li>For research and educational exploration only—not for diagnosis, treatment, or clinical decision-making.</li>
          <li>Predictions must not replace expert clinical or genetic interpretation.</li>
          <li>Dataset composition and ClinVar submission bias can affect learned patterns.</li>
          <li>Model performance may differ on unseen genes, rare variants, and external cohorts.</li>
          <li>Probability scores are uncalibrated and are not clinical probabilities.</li>
          <li>Repeated gene-grouped evaluation does not constitute external clinical validation.</li>
        </ul>
      </section>

      {/* References & Technical Stack */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 border-t border-line pt-10">
        <div className="lg:col-span-7 space-y-4">
          <h2 className="font-serif text-2xl text-ink">References &amp; Resources</h2>
          <ul className="space-y-2.5 text-xs text-ink-muted leading-relaxed">
            <li>
              <strong className="text-ink">Landrum MJ, et al. (2020).</strong> ClinVar: improving access to variant interpretations and supporting evidence. <em>Nucleic Acids Research</em>, 48(D1):D835–D844.
            </li>
            <li>
              <strong className="text-ink">Richards S, et al. (2015).</strong> Standards and guidelines for the interpretation of sequence variants: a joint consensus recommendation of the ACMG and AMP. <em>Genetics in Medicine</em>, 17(5):405–424.
            </li>
            <li>
              <strong className="text-ink">Grantham R. (1974).</strong> Amino acid difference formula to help explain protein evolution. <em>Science</em>, 185(4154):862–864.
            </li>
          </ul>
          <div className="flex flex-wrap gap-4 pt-2 text-xs font-medium">
            <a
              href="https://www.ncbi.nlm.nih.gov/clinvar/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-teal hover:underline"
            >
              NCBI ClinVar Repository <ExternalLink className="w-3 h-3" />
            </a>
            <a
              href="https://www.ensembl.org/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-teal hover:underline"
            >
              Ensembl Genome Browser <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>

        <div className="lg:col-span-5 bg-white border border-line rounded-xl p-5 space-y-3 text-xs">
          <h3 className="font-mono text-[11px] uppercase tracking-wider text-teal font-semibold">
            Verified Stack
          </h3>
          <dl className="divide-y divide-line">
            <div className="py-2 flex justify-between gap-2">
              <dt className="text-ink-muted">Runtime</dt>
              <dd className="font-mono text-ink">Python 3.12</dd>
            </div>
            <div className="py-2 flex justify-between gap-2">
              <dt className="text-ink-muted">ML Library</dt>
              <dd className="font-mono text-ink">scikit-learn 1.8.0</dd>
            </div>
            <div className="py-2 flex justify-between gap-2">
              <dt className="text-ink-muted">API Service</dt>
              <dd className="font-mono text-ink">FastAPI + Pydantic v2</dd>
            </div>
            <div className="py-2 flex justify-between gap-2">
              <dt className="text-ink-muted">Interface</dt>
              <dd className="font-mono text-ink">React 18 · TypeScript · Tailwind</dd>
            </div>
          </dl>
          <a
            href="#predict"
            className="inline-flex items-center gap-1.5 text-teal font-semibold pt-1 hover:underline"
          >
            <span>Try Variant Analysis</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </a>
        </div>
      </section>
    </div>
  );
};
