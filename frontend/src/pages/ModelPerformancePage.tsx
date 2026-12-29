import React, { useState } from 'react';
import { Award, AlertTriangle, Info } from 'lucide-react';
import { ModelInfoResponse } from '../types';

interface ModelPerformancePageProps {
  modelInfo: ModelInfoResponse | null;
}

const METRIC_GUIDE = [
  {
    name: 'Accuracy',
    desc: 'How often predictions are correct overall across both Benign and Pathogenic classes.',
  },
  {
    name: 'Precision',
    desc: 'Of variants predicted Pathogenic, the proportion that are labeled Pathogenic.',
  },
  {
    name: 'Recall',
    desc: 'Of actual Pathogenic variants, the proportion correctly identified by the model.',
  },
  {
    name: 'F1-Score',
    desc: 'Harmonic mean balancing precision and recall into a single summary value.',
  },
  {
    name: 'ROC-AUC',
    desc: 'Ability to rank Pathogenic above Benign variants across all score thresholds.',
  },
];

export const ModelPerformancePage: React.FC<ModelPerformancePageProps> = ({ modelInfo }) => {
  const [activeFigure, setActiveFigure] = useState<string>('confusion_matrix.png');
  const [figureError, setFigureError] = useState<boolean>(false);

  const figureTabs = [
    {
      id: 'confusion_matrix.png',
      label: 'Confusion Matrix',
      desc: 'True vs. predicted counts on the held-out evaluation split for the active model.',
    },
    {
      id: 'roc_curve.png',
      label: 'ROC Curves',
      desc: 'Receiver Operating Characteristic comparing true-positive and false-positive rates across thresholds.',
    },
    {
      id: 'precision_recall_curve.png',
      label: 'Precision–Recall',
      desc: 'Trade-off between precision and recall across classification thresholds.',
    },
    {
      id: 'feature_importance.png',
      label: 'Feature Importance',
      desc: 'Relative contribution of engineered features for tree-based models.',
    },
    {
      id: 'model_comparison.png',
      label: 'Model Comparison',
      desc: 'Side-by-side summary of accuracy, recall, and F1-score across evaluated algorithms.',
    },
  ];

  const selectedModel = modelInfo?.selected_model || 'Random Forest';
  const selectedMetrics = modelInfo?.metrics?.[selectedModel];

  return (
    <div className="max-w-7xl mx-auto px-5 sm:px-8 py-10 space-y-12">
      {/* Page Introduction */}
      <div className="border-b border-line pb-6 space-y-2 max-w-3xl">
        <p className="font-mono text-xs text-teal font-medium">Model Evaluation Workspace</p>
        <h1 className="font-serif text-3xl sm:text-4xl font-medium text-ink">
          Understanding model performance.
        </h1>
        <p className="text-sm text-ink-muted leading-relaxed">
          Explore how machine-learning models classify genetic variants, compare evaluation metrics
          across five algorithms, and examine the strengths and limitations of each approach.
        </p>
      </div>

      {/* Active Production Default Summary */}
      <section className="bg-white border border-line rounded-xl p-6 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <div className="inline-flex items-center gap-1.5 text-xs font-medium text-teal bg-mist px-2.5 py-1 rounded-full border border-line">
            <Award className="w-3.5 h-3.5" />
            <span>Active Production Default: {selectedModel}</span>
          </div>
          <h2 className="font-serif text-xl text-ink">
            Active artifact evaluation context
          </h2>
          <p className="text-xs text-ink-muted leading-relaxed">
            Metrics below reflect the currently loaded backend artifact’s held-out evaluation split
            {modelInfo ? ` (${modelInfo.training_samples.toLocaleString()} train / ${modelInfo.testing_samples.toLocaleString()} test variants)` : ''}.
            No single metric establishes clinical validity, and probability scores are uncalibrated
            research outputs.
          </p>
        </div>

        {selectedMetrics && (
          <dl className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-2 gap-x-8 gap-y-4 w-full lg:w-auto flex-shrink-0 border-t lg:border-t-0 lg:border-l border-line pt-4 lg:pt-0 lg:pl-8">
            <div>
              <dt className="text-[11px] font-mono uppercase tracking-wider text-ink-muted">Recall</dt>
              <dd className="font-mono text-xl font-semibold text-teal">
                {(selectedMetrics.test_recall * 100).toFixed(2)}%
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-mono uppercase tracking-wider text-ink-muted">ROC-AUC</dt>
              <dd className="font-mono text-xl font-semibold text-ink">
                {selectedMetrics.test_roc_auc.toFixed(4)}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-mono uppercase tracking-wider text-ink-muted">Specificity</dt>
              <dd className="font-mono text-xl font-semibold text-ink">
                {(selectedMetrics.test_specificity * 100).toFixed(2)}%
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-mono uppercase tracking-wider text-ink-muted">F1-Score</dt>
              <dd className="font-mono text-xl font-semibold text-ink">
                {selectedMetrics.test_f1.toFixed(4)}
              </dd>
            </div>
          </dl>
        )}
      </section>

      {/* Comparative Benchmark Table */}
      <section className="space-y-4">
        <div className="space-y-1">
          <h2 className="font-serif text-2xl text-ink">Algorithm Comparison</h2>
          <p className="text-xs text-ink-muted">
            Metrics reported directly by the active backend artifact. Random-split results are not
            mixed with gene-grouped evaluations.
          </p>
        </div>

        <div className="bg-white border border-line rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-ink border-collapse">
              <thead className="bg-mist/70 text-ink-muted font-mono uppercase text-[10px] tracking-wider border-b border-line">
                <tr>
                  <th className="py-3 px-4">Algorithm</th>
                  <th className="py-3 px-4">5-Fold CV Acc</th>
                  <th className="py-3 px-4">Test Acc</th>
                  <th className="py-3 px-4">Precision</th>
                  <th className="py-3 px-4 text-teal">Recall</th>
                  <th className="py-3 px-4">Specificity</th>
                  <th className="py-3 px-4">F1-Score</th>
                  <th className="py-3 px-4">ROC-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {modelInfo?.metrics ? (
                  Object.entries(modelInfo.metrics).map(([name, m]) => {
                    const isBest = name === selectedModel;
                    return (
                      <tr key={name} className={isBest ? 'bg-mist/30 font-semibold' : 'hover:bg-canvas'}>
                        <td className="py-3 px-4 whitespace-nowrap">
                          <span>{name}</span>
                          {isBest && (
                            <span className="ml-2 text-[10px] bg-teal text-white px-1.5 py-0.5 rounded font-medium">
                              Active
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-4 font-mono whitespace-nowrap">
                          {(m.cv_accuracy_mean * 100).toFixed(2)}% ± {(m.cv_accuracy_std * 100).toFixed(2)}%
                        </td>
                        <td className="py-3 px-4 font-mono">{(m.test_accuracy * 100).toFixed(2)}%</td>
                        <td className="py-3 px-4 font-mono">{(m.test_precision * 100).toFixed(2)}%</td>
                        <td className="py-3 px-4 font-mono text-teal">{(m.test_recall * 100).toFixed(2)}%</td>
                        <td className="py-3 px-4 font-mono">{(m.test_specificity * 100).toFixed(2)}%</td>
                        <td className="py-3 px-4 font-mono">{m.test_f1.toFixed(4)}</td>
                        <td className="py-3 px-4 font-mono font-semibold">{m.test_roc_auc.toFixed(4)}</td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-ink-muted">
                      Model metrics are unavailable. Ensure the FastAPI backend is running.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Metric Education Guide */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <Info className="w-4 h-4 text-teal" />
          <h2 className="font-serif text-xl text-ink">How to Read These Metrics</h2>
        </div>
        <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 border-t border-b border-line py-5">
          {METRIC_GUIDE.map((item) => (
            <div key={item.name} className="space-y-1">
              <dt className="font-mono text-xs font-semibold text-teal">{item.name}</dt>
              <dd className="text-xs text-ink-muted leading-relaxed">{item.desc}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* Scientific Visualizations */}
      <section className="bg-white border border-line rounded-xl p-6 space-y-6">
        <div className="space-y-1">
          <h2 className="font-serif text-2xl text-ink">Evaluation Visualisations</h2>
          <p className="text-xs text-ink-muted">
            Rendered directly from the active model’s saved evaluation figures via the backend API.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-line pb-4">
          {figureTabs.map((fig) => (
            <button
              key={fig.id}
              type="button"
              onClick={() => {
                setFigureError(false);
                setActiveFigure(fig.id);
              }}
              className={`text-xs px-3.5 py-2 rounded-lg font-medium transition-colors border ${
                activeFigure === fig.id
                  ? 'bg-teal text-white border-teal'
                  : 'bg-canvas hover:bg-mist text-ink border-line'
              }`}
            >
              {fig.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 bg-canvas border border-line rounded-lg p-4 flex items-center justify-center min-h-[380px]">
            {figureError ? (
              <div className="text-center space-y-1.5 px-4 py-8">
                <p className="text-sm font-medium text-ink">Figure unavailable</p>
                <p className="text-xs text-ink-muted max-w-sm">
                  The requested evaluation figure (<span className="font-mono">{activeFigure}</span>) could not be loaded. Ensure the backend API is running and serves this artifact.
                </p>
              </div>
            ) : (
              <img
                src={`/api/model/figures/${activeFigure}`}
                alt={activeFigure}
                className="max-h-[440px] max-w-full rounded object-contain"
                onError={() => setFigureError(true)}
                onLoad={() => setFigureError(false)}
              />
            )}
          </div>

          <div className="lg:col-span-4 space-y-4">
            <div className="bg-canvas border border-line rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-semibold text-ink">
                {figureTabs.find(f => f.id === activeFigure)?.label}
              </h3>
              <p className="text-xs text-ink-muted leading-relaxed">
                {figureTabs.find(f => f.id === activeFigure)?.desc}
              </p>

              {activeFigure === 'confusion_matrix.png' && selectedMetrics?.confusion_matrix && (
                <dl className="text-xs space-y-1.5 pt-3 border-t border-line font-mono">
                  <div className="flex justify-between">
                    <dt className="text-ink-muted">True Negatives</dt>
                    <dd className="font-semibold text-ink">{selectedMetrics.confusion_matrix.tn.toLocaleString()}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-ink-muted">False Positives</dt>
                    <dd className="font-semibold text-coral-dark">{selectedMetrics.confusion_matrix.fp.toLocaleString()}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-ink-muted">False Negatives</dt>
                    <dd className="font-semibold text-coral-dark">{selectedMetrics.confusion_matrix.fn.toLocaleString()}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-ink-muted">True Positives</dt>
                    <dd className="font-semibold text-teal">{selectedMetrics.confusion_matrix.tp.toLocaleString()}</dd>
                  </div>
                </dl>
              )}
            </div>

            <div className="bg-coral-soft border border-coral/30 rounded-lg p-4 text-xs text-ink space-y-1.5">
              <div className="font-semibold text-coral-dark flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Evaluation Limitations</span>
              </div>
              <p className="text-[11px] text-ink-muted leading-relaxed">
                These results do not represent external clinical validation. Performance on
                previously unseen genes can be substantially lower than random-split metrics, and
                probabilities are uncalibrated research outputs.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
