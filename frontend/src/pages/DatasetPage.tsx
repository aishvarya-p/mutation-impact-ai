import React from 'react';
import { Database, Filter, ExternalLink, AlertTriangle } from 'lucide-react';
import { DatasetSummaryResponse } from '../types';

interface DatasetPageProps {
  datasetSummary: DatasetSummaryResponse | null;
}

const FEATURE_GROUPS = [
  {
    title: 'Variant-Level Features',
    desc: 'Chromosome index, normalized and log-transformed genomic position, allele lengths, length difference, and indel framing indicators.',
  },
  {
    title: 'Nucleotide Chemistry',
    desc: 'SNV transition vs. transversion flags, CpG deamination indicator (C>T / G>A), and specific single-nucleotide substitution codes.',
  },
  {
    title: 'Molecular Consequence',
    desc: 'HGVS-derived consequence indicators (nonsense, frameshift, splice, synonymous, missense), loss-of-function flag, Grantham distance, charge, and polarity change.',
  },
  {
    title: 'Gene-Level Context',
    desc: 'Smoothed empirical Bayes gene pathogenicity propensity computed from training-fold labels (excluded in the v2.2 variant-focused experiment).',
  },
];

export const DatasetPage: React.FC<DatasetPageProps> = ({ datasetSummary }) => {
  const total = datasetSummary?.total_variants ?? 0;
  const benign = datasetSummary?.benign_variants ?? 0;
  const pathogenic = datasetSummary?.pathogenic_variants ?? 0;
  const benignPct = total > 0 ? (benign / total) * 100 : 0;
  const pathogenicPct = total > 0 ? (pathogenic / total) * 100 : 0;

  const topGenes = datasetSummary?.top_10_genes
    ? Object.entries(datasetSummary.top_10_genes)
    : [];
  const maxGeneCount = topGenes.length > 0 ? Math.max(...topGenes.map(([, c]) => c)) : 1;

  const variantTypes = datasetSummary?.variant_types
    ? Object.entries(datasetSummary.variant_types)
    : [];

  return (
    <div className="max-w-7xl mx-auto px-5 sm:px-8 py-10 space-y-12">
      {/* Introduction */}
      <div className="border-b border-line pb-6 space-y-2 max-w-3xl">
        <p className="font-mono text-xs text-teal font-medium">Dataset Exploration Workspace</p>
        <h1 className="font-serif text-3xl sm:text-4xl font-medium text-ink">
          Explore the dataset behind the model.
        </h1>
        <p className="text-sm text-ink-muted leading-relaxed">
          Understand the genetic variant data, classification distribution, and computational
          features used in this research environment.
        </p>
      </div>

      {/* A. Compact Dataset Overview Ledger */}
      <section className="bg-white border border-line rounded-xl divide-y sm:divide-y-0 sm:divide-x divide-line grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <div className="p-5 space-y-1">
          <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Total Variants</div>
          <div className="font-mono text-2xl font-semibold text-ink">
            {datasetSummary ? datasetSummary.total_variants.toLocaleString() : '—'}
          </div>
          <div className="text-[11px] text-ink-muted">ClinVar GRCh38 records</div>
        </div>
        <div className="p-5 space-y-1">
          <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Unique Genes</div>
          <div className="font-mono text-2xl font-semibold text-ink">
            {datasetSummary ? datasetSummary.unique_genes.toLocaleString() : '—'}
          </div>
          <div className="text-[11px] text-ink-muted">Distinct HGNC symbols</div>
        </div>
        <div className="p-5 space-y-1">
          <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Chromosomes</div>
          <div className="font-mono text-2xl font-semibold text-ink">
            {datasetSummary ? datasetSummary.chromosomes_represented.length : '—'}
          </div>
          <div className="text-[11px] text-ink-muted">Represented in extract</div>
        </div>
        <div className="p-5 space-y-1">
          <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Classes</div>
          <div className="font-mono text-2xl font-semibold text-teal">2</div>
          <div className="text-[11px] text-ink-muted">Benign vs. Pathogenic</div>
        </div>
      </section>

      {/* B. Classification Distribution */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-7 bg-white border border-line rounded-xl p-6 space-y-5">
          <div className="space-y-1">
            <h2 className="font-serif text-2xl text-ink">Classification Distribution</h2>
            <p className="text-xs text-ink-muted">
              Curated binary labels mapped from ClinVar clinical significance terms. This balanced
              research extract does <strong>not</strong> represent population prevalence.
            </p>
          </div>

          {datasetSummary ? (
            <div className="space-y-4">
              <div className="w-full h-5 rounded-lg overflow-hidden flex border border-line bg-mist">
                <div
                  style={{ width: `${benignPct}%` }}
                  className="bg-teal transition-all duration-500"
                  title={`Benign: ${benign.toLocaleString()} (${benignPct.toFixed(1)}%)`}
                />
                <div
                  style={{ width: `${pathogenicPct}%` }}
                  className="bg-coral transition-all duration-500"
                  title={`Pathogenic: ${pathogenic.toLocaleString()} (${pathogenicPct.toFixed(1)}%)`}
                />
              </div>

              <div className="grid grid-cols-2 gap-4 text-xs">
                <div className="flex items-center gap-2.5">
                  <span className="w-3 h-3 rounded-sm bg-teal flex-shrink-0" />
                  <div>
                    <div className="font-semibold text-ink">Benign (Class 0)</div>
                    <div className="font-mono text-ink-muted">
                      {benign.toLocaleString()} ({benignPct.toFixed(1)}%)
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2.5">
                  <span className="w-3 h-3 rounded-sm bg-coral flex-shrink-0" />
                  <div>
                    <div className="font-semibold text-ink">Pathogenic (Class 1)</div>
                    <div className="font-mono text-ink-muted">
                      {pathogenic.toLocaleString()} ({pathogenicPct.toFixed(1)}%)
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-ink-muted">
              Dataset summary is unavailable. Ensure the FastAPI backend is running.
            </p>
          )}
        </div>

        {/* Source & Label Mapping */}
        <div className="lg:col-span-5 bg-white border border-line rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-ink font-semibold text-sm">
            <Database className="w-4 h-4 text-teal" />
            <span>Provenance &amp; Filtering</span>
          </div>
          <ul className="space-y-2.5 text-xs text-ink-muted leading-relaxed">
            <li className="flex items-start gap-2">
              <Filter className="w-3.5 h-3.5 text-teal flex-shrink-0 mt-0.5" />
              <span>
                <strong className="text-ink">Source:</strong> NCBI ClinVar public archive (GRCh38),
                deduplicated by genomic key <code className="font-mono bg-canvas px-1 rounded">chr:pos:ref&gt;alt</code>.
              </span>
            </li>
            <li className="flex items-start gap-2">
              <Filter className="w-3.5 h-3.5 text-teal flex-shrink-0 mt-0.5" />
              <span>
                <strong className="text-ink">Excluded:</strong> Conflicting interpretations,
                uncertain significance (VUS), and unannotated records.
              </span>
            </li>
          </ul>
          <a
            href="https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal hover:underline"
          >
            <span>NCBI ClinVar FTP Source</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </section>

      {/* C. Top Genes & Variant Types */}
      {datasetSummary && (
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          <div className="lg:col-span-7 bg-white border border-line rounded-xl p-6 space-y-4">
            <h2 className="font-serif text-xl text-ink">Top Represented Genes</h2>
            <p className="text-xs text-ink-muted">
              Variant counts for the 10 most frequent genes in the extract.
            </p>
            <div className="space-y-2.5">
              {topGenes.map(([gene, count]) => (
                <div key={gene} className="grid grid-cols-12 items-center gap-3 text-xs">
                  <span className="col-span-3 sm:col-span-2 font-mono font-semibold text-ink truncate">
                    {gene}
                  </span>
                  <div className="col-span-7 sm:col-span-8 bg-mist rounded-full h-2.5 overflow-hidden">
                    <div
                      style={{ width: `${(count / maxGeneCount) * 100}%` }}
                      className="bg-teal h-full rounded-full"
                    />
                  </div>
                  <span className="col-span-2 font-mono text-right text-ink-muted">
                    {count.toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5 bg-white border border-line rounded-xl p-6 space-y-4">
            <h2 className="font-serif text-xl text-ink">Variant Types</h2>
            <dl className="divide-y divide-line text-xs">
              {variantTypes.map(([type, count]) => (
                <div key={type} className="py-2.5 flex justify-between gap-4">
                  <dt className="text-ink-muted capitalize">{type}</dt>
                  <dd className="font-mono font-medium text-ink">{count.toLocaleString()}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
      )}

      {/* D. Computational Feature Groups */}
      <section className="space-y-4">
        <div className="space-y-1">
          <h2 className="font-serif text-2xl text-ink">Computational Feature Groups</h2>
          <p className="text-xs text-ink-muted">
            Overview of the biological and sequence-level features derived from raw variant records.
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

      {/* E. Research Limitations */}
      <section className="bg-coral-soft border border-coral/30 rounded-xl p-6 space-y-2.5 text-xs text-ink">
        <div className="font-semibold text-coral-dark flex items-center gap-2">
          <AlertTriangle className="w-4 h-4" />
          <span>Dataset Limitations</span>
        </div>
        <ul className="list-disc list-inside space-y-1 text-ink-muted leading-relaxed">
          <li>Derived from historical ClinVar submissions; reflects submission bias and heavily studied genes.</li>
          <li>Dataset composition and class balance can strongly influence model scores and threshold behaviour.</li>
          <li>Performance on this extract does not establish generalisation to all unseen genes or variants.</li>
          <li>Repeated gene-grouped evaluations are internal robustness checks, not external validation.</li>
          <li>For research and educational exploration only—not a clinical diagnostic tool.</li>
        </ul>
      </section>
    </div>
  );
};
