import React from 'react';
import { ArrowRight, Dna, BarChart3, Database, BookOpen } from 'lucide-react';
import { ModelInfoResponse, DatasetSummaryResponse, VariantInput } from '../types';

interface DashboardPageProps {
  onNavigateToPredict: (variant?: VariantInput) => void;
  onNavigateToPerformance: () => void;
  modelInfo: ModelInfoResponse | null;
  datasetSummary: DatasetSummaryResponse | null;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onNavigateToPredict,
  onNavigateToPerformance,
  modelInfo,
  datasetSummary,
}) => {
  const selectedName = modelInfo?.selected_model;
  const selectedMetrics = selectedName && modelInfo?.metrics
    ? modelInfo.metrics[selectedName]
    : undefined;
  const featureCount = modelInfo?.feature_importances
    ? Object.keys(modelInfo.feature_importances).length
    : undefined;

  const navigateHash = (hash: string) => {
    window.location.hash = hash;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="max-w-7xl mx-auto px-5 sm:px-8 py-12 space-y-16">
      {/* Opening Section */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
        <div className="lg:col-span-7 space-y-5">
          <p className="font-mono text-xs text-teal font-medium">
            Computational Genomics · Machine Learning
          </p>
          <h1 className="font-serif text-4xl sm:text-5xl font-medium text-ink leading-[1.12]">
            Explore genetic variation through machine learning.
          </h1>
          <p className="text-base text-ink-muted leading-relaxed max-w-xl">
            An interactive research environment for exploring genetic variant classification,
            computational features, and model behaviour—designed for students, learners, and
            researchers.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={() => onNavigateToPredict()}
              className="btn-teal gap-2"
            >
              <span>Open Variant Analysis</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => navigateHash('about')}
              className="btn-outline-teal"
            >
              Read Methodology
            </button>
          </div>
        </div>

        {/* Clean Data Summary Panel */}
        <div className="lg:col-span-5 bg-white border border-line rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-line pb-3">
            <span className="text-sm font-semibold text-ink">Current Research Snapshot</span>
            <span className="font-mono text-[11px] text-teal bg-mist px-2 py-0.5 rounded">
              GRCh38
            </span>
          </div>

          <dl className="divide-y divide-line text-sm">
            <div className="py-2.5 flex justify-between">
              <dt className="text-ink-muted">ClinVar Variants</dt>
              <dd className="font-mono font-medium text-ink">
                {datasetSummary ? datasetSummary.total_variants.toLocaleString() : '—'}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between">
              <dt className="text-ink-muted">Unique Genes</dt>
              <dd className="font-mono font-medium text-ink">
                {datasetSummary ? datasetSummary.unique_genes.toLocaleString() : '—'}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between">
              <dt className="text-ink-muted">Engineered Features</dt>
              <dd className="font-mono font-medium text-ink">
                {featureCount ?? '—'}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between">
              <dt className="text-ink-muted">Active Model</dt>
              <dd className="font-mono font-medium text-ink">
                {selectedName ?? 'Loading…'}
              </dd>
            </div>
            {selectedMetrics && (
              <>
                <div className="py-2.5 flex justify-between">
                  <dt className="text-ink-muted">Holdout Accuracy</dt>
                  <dd className="font-mono font-medium text-teal">
                    {(selectedMetrics.test_accuracy * 100).toFixed(2)}%
                  </dd>
                </div>
                <div className="py-2.5 flex justify-between">
                  <dt className="text-ink-muted">Holdout ROC-AUC</dt>
                  <dd className="font-mono font-medium text-teal">
                    {selectedMetrics.test_roc_auc.toFixed(4)}
                  </dd>
                </div>
              </>
            )}
          </dl>

          <p className="text-[11px] text-ink-muted leading-relaxed pt-1">
            Scores are uncalibrated research estimates on historical ClinVar data—not clinical
            diagnostics.
          </p>
        </div>
      </section>

      {/* What You Can Explore — Clean Split Rows (No Card Wall) */}
      <section className="border-t border-line pt-12 space-y-6">
        <div className="max-w-2xl space-y-1.5">
          <h2 className="font-serif text-3xl text-ink">What you can explore</h2>
          <p className="text-sm text-ink-muted">
            Each section focuses on a different aspect of computational variant analysis, from
            single-variant inference to dataset composition and evaluation methodology.
          </p>
        </div>

        <div className="divide-y divide-line border-t border-b border-line bg-white rounded-xl overflow-hidden">
          {[
            {
              icon: Dna,
              title: 'Variant Analysis',
              description:
                'Test genomic coordinates, alleles, and optional HGVS notation to see model scores and extracted biochemical features.',
              action: () => onNavigateToPredict(),
              cta: 'Analyze a variant',
            },
            {
              icon: BarChart3,
              title: 'Model Performance',
              description:
                'Compare benchmark classifiers, confusion matrices, ROC curves, and evaluation limitations.',
              action: onNavigateToPerformance,
              cta: 'View benchmarks',
            },
            {
              icon: Database,
              title: 'Dataset Exploration',
              description:
                'Inspect class balance, chromosome coverage, variant types, and top genes in the ClinVar GRCh38 extract.',
              action: () => navigateHash('dataset'),
              cta: 'Explore dataset',
            },
            {
              icon: BookOpen,
              title: 'About & Methodology',
              description:
                'Learn how features are engineered, how data leakage is prevented, and why uncalibrated probabilities require caution.',
              action: () => navigateHash('about'),
              cta: 'Read methodology',
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.title}
                type="button"
                onClick={item.action}
                className="w-full px-6 py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-left hover:bg-mist/50 transition-colors group"
              >
                <div className="flex items-start gap-4">
                  <div className="w-9 h-9 rounded-lg bg-mist flex items-center justify-center flex-shrink-0 mt-0.5">
                    <Icon className="w-4 h-4 text-teal" />
                  </div>
                  <div className="space-y-0.5">
                    <h3 className="font-semibold text-ink text-sm">{item.title}</h3>
                    <p className="text-xs text-ink-muted leading-relaxed max-w-2xl">
                      {item.description}
                    </p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal whitespace-nowrap sm:ml-4">
                  {item.cta}
                  <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
                </span>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
};
