import React, { useState, useEffect } from 'react';
import {
  Dna,
  Play,
  RotateCcw,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  BookOpen
} from 'lucide-react';
import { VariantInput, PredictionResponse } from '../types';
import { predictVariant } from '../services/api';

interface PredictPageProps {
  initialVariant?: VariantInput;
}

export const PredictPage: React.FC<PredictPageProps> = ({ initialVariant }) => {
  const [formData, setFormData] = useState<VariantInput>({
    chromosome: '17',
    position: 7673802,
    reference_allele: 'C',
    alternate_allele: 'T',
    gene_symbol: 'TP53',
    variant_type: 'single nucleotide variant',
    hgvs_name: 'NM_000546.5(TP53):c.844C>T (p.Arg282Trp)',
  });

  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);

  useEffect(() => {
    if (initialVariant) {
      setFormData(initialVariant);
      handleExecutePrediction(initialVariant);
    }
  }, [initialVariant]);

  const presetExamples: { name: string; tag: string; variant: VariantInput }[] = [
    {
      name: 'TP53 p.Arg282Trp',
      tag: 'Missense',
      variant: {
        chromosome: '17',
        position: 7673802,
        reference_allele: 'C',
        alternate_allele: 'T',
        gene_symbol: 'TP53',
        variant_type: 'single nucleotide variant',
        hgvs_name: 'NM_000546.5(TP53):c.844C>T (p.Arg282Trp)'
      }
    },
    {
      name: 'CFTR p.Glu528=',
      tag: 'Synonymous',
      variant: {
        chromosome: '7',
        position: 117175400,
        reference_allele: 'A',
        alternate_allele: 'G',
        gene_symbol: 'CFTR',
        variant_type: 'single nucleotide variant',
        hgvs_name: 'NM_000492.3(CFTR):c.1584G>A (p.Glu528=)'
      }
    },
    {
      name: 'BRCA1 p.Gln232Ter',
      tag: 'Nonsense',
      variant: {
        chromosome: '17',
        position: 43094692,
        reference_allele: 'C',
        alternate_allele: 'T',
        gene_symbol: 'BRCA1',
        variant_type: 'single nucleotide variant',
        hgvs_name: 'NM_007294.4(BRCA1):c.694C>T (p.Gln232Ter)'
      }
    },
    {
      name: 'LDLR p.Cys221Tyr',
      tag: 'Missense',
      variant: {
        chromosome: '19',
        position: 11100236,
        reference_allele: 'G',
        alternate_allele: 'A',
        gene_symbol: 'LDLR',
        variant_type: 'single nucleotide variant',
        hgvs_name: 'NM_000527.5(LDLR):c.662G>A (p.Cys221Tyr)'
      }
    }
  ];

  const handleInputChange = (field: keyof VariantInput, value: string | number) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleExecutePrediction = async (customPayload?: VariantInput) => {
    const payload = customPayload || formData;
    setLoading(true);
    setError(null);
    try {
      const res = await predictVariant(payload);
      setPrediction(res);
    } catch (err: any) {
      setError(err.message || 'An error occurred during variant inference.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFormData({
      chromosome: '1',
      position: 1000000,
      reference_allele: 'A',
      alternate_allele: 'G',
      gene_symbol: '',
      variant_type: 'single nucleotide variant',
      hgvs_name: '',
    });
    setPrediction(null);
    setError(null);
  };

  const chromosomes = [
    '1', '2', '3', '4', '5', '6', '7', '8', '9', '10',
    '11', '12', '13', '14', '15', '16', '17', '18', '19', '20',
    '21', '22', 'X', 'Y', 'MT'
  ];

  return (
    <div className="max-w-7xl mx-auto px-5 sm:px-8 py-10 space-y-8">
      {/* Page Introduction */}
      <div className="border-b border-line pb-6 space-y-2 max-w-3xl">
        <p className="font-mono text-xs text-teal font-medium">Variant Analysis Workspace</p>
        <h1 className="font-serif text-3xl sm:text-4xl font-medium text-ink">
          Explore a genetic variant.
        </h1>
        <p className="text-sm text-ink-muted leading-relaxed">
          Examine genetic variant characteristics using a machine-learning research model and
          explore the computational features behind its classification.
        </p>
      </div>

      {/* Preset Examples */}
      <div className="bg-mist/60 border border-line rounded-xl p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-ink">
          <BookOpen className="w-4 h-4 text-teal flex-shrink-0" />
          <span>Load Example Variant:</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {presetExamples.map((ex, i) => (
            <button
              key={i}
              type="button"
              disabled={loading}
              onClick={() => {
                setFormData(ex.variant);
                handleExecutePrediction(ex.variant);
              }}
              className="text-xs bg-white hover:border-teal border border-line text-ink font-medium px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 disabled:opacity-50"
            >
              <span className="font-mono">{ex.name}</span>
              <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                ex.tag === 'Synonymous' ? 'bg-mist text-teal' : 'bg-coral-soft text-coral-dark'
              }`}>
                {ex.tag}
              </span>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Form Column */}
        <div className="lg:col-span-5 bg-white border border-line rounded-xl p-6 space-y-5">
          <div className="border-b border-line pb-3">
            <h2 className="text-sm font-semibold text-ink">Variant Input</h2>
            <p className="text-xs text-ink-muted mt-0.5 font-mono">Assembly: GRCh38 / hg38</p>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleExecutePrediction();
            }}
            className="space-y-5"
          >
            {/* Group 1: Variant Information */}
            <fieldset className="space-y-3">
              <legend className="text-[11px] font-mono uppercase tracking-wider text-teal font-medium mb-1">
                Variant Information
              </legend>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-ink mb-1">
                    Chromosome <span className="text-coral-dark">*</span>
                  </label>
                  <select
                    value={formData.chromosome}
                    onChange={(e) => handleInputChange('chromosome', e.target.value)}
                    className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink"
                  >
                    {chromosomes.map(c => (
                      <option key={c} value={c}>chr{c}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-ink mb-1">
                    Position (bp) <span className="text-coral-dark">*</span>
                  </label>
                  <input
                    type="number"
                    min="1"
                    required
                    value={formData.position}
                    onChange={(e) => handleInputChange('position', parseInt(e.target.value, 10) || 1)}
                    className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink"
                    placeholder="7673802"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-ink mb-1">
                    Reference Allele <span className="text-coral-dark">*</span>
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.reference_allele}
                    onChange={(e) => handleInputChange('reference_allele', e.target.value.toUpperCase())}
                    className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink uppercase"
                    placeholder="C"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-ink mb-1">
                    Alternate Allele <span className="text-coral-dark">*</span>
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.alternate_allele}
                    onChange={(e) => handleInputChange('alternate_allele', e.target.value.toUpperCase())}
                    className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink uppercase"
                    placeholder="T"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-ink mb-1">
                  Variant Type
                </label>
                <select
                  value={formData.variant_type}
                  onChange={(e) => handleInputChange('variant_type', e.target.value)}
                  className="w-full text-xs bg-white border border-line rounded-lg px-3 py-2 text-ink"
                >
                  <option value="single nucleotide variant">Single Nucleotide Variant (SNV / SNP)</option>
                  <option value="deletion">Deletion</option>
                  <option value="insertion">Insertion</option>
                  <option value="indel">Indel</option>
                </select>
              </div>
            </fieldset>

            {/* Group 2: Gene & Sequence Context */}
            <fieldset className="space-y-3 border-t border-line pt-4">
              <legend className="text-[11px] font-mono uppercase tracking-wider text-teal font-medium mb-1">
                Gene Information
              </legend>
              <div>
                <label className="block text-xs font-medium text-ink mb-1">
                  Gene Symbol <span className="text-ink-muted font-normal">(HGNC, optional)</span>
                </label>
                <input
                  type="text"
                  value={formData.gene_symbol}
                  onChange={(e) => handleInputChange('gene_symbol', e.target.value.toUpperCase())}
                  className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink uppercase"
                  placeholder="TP53"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-ink mb-1">
                  HGVS Nomenclature <span className="text-ink-muted font-normal">(optional)</span>
                </label>
                <input
                  type="text"
                  value={formData.hgvs_name || ''}
                  onChange={(e) => handleInputChange('hgvs_name', e.target.value)}
                  className="w-full text-xs font-mono bg-white border border-line rounded-lg px-3 py-2 text-ink"
                  placeholder="NM_000546.5:c.844C>T (p.Arg282Trp)"
                />
                <span className="text-[11px] text-ink-muted mt-1 block">
                  Used to parse amino acid changes and Grantham distance.
                </span>
              </div>
            </fieldset>

            {/* Actions */}
            <div className="pt-2 flex items-center gap-3">
              <button
                type="submit"
                disabled={loading}
                className="flex-1 btn-teal gap-2 disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Running Prediction…</span>
                  </>
                ) : (
                  <>
                    <Play className="w-3.5 h-3.5 fill-current" />
                    <span>Run Research Prediction</span>
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={handleReset}
                disabled={loading}
                className="btn-outline-teal px-3"
                title="Reset form"
                aria-label="Reset form"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>

        {/* Right Prediction Output Column */}
        <div className="lg:col-span-7 space-y-6">
          {error && (
            <div className="bg-coral-soft border border-coral/40 rounded-xl p-4 flex items-start gap-3 text-ink text-xs">
              <AlertTriangle className="w-4 h-4 text-coral-dark flex-shrink-0 mt-0.5" />
              <div>
                <strong className="font-semibold block mb-0.5">Prediction Request Failed</strong>
                <span className="break-words">{error}</span>
              </div>
            </div>
          )}

          {prediction ? (
            <div className="bg-white border border-line rounded-xl p-6 space-y-6">
              {/* Classification Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-line gap-3">
                <div>
                  <span className="text-[11px] font-mono uppercase tracking-wider text-ink-muted block mb-1">
                    Model Classification
                  </span>
                  <div className="flex items-center gap-3 flex-wrap">
                    <span
                      className={`inline-flex items-center text-base font-semibold px-3 py-1 rounded-lg border ${
                        prediction.classification === 'Pathogenic'
                          ? 'bg-coral-soft text-coral-dark border-coral/40'
                          : 'bg-mist text-teal border-line'
                      }`}
                    >
                      {prediction.classification === 'Pathogenic' ? (
                        <AlertTriangle className="w-4 h-4 mr-1.5" />
                      ) : (
                        <CheckCircle2 className="w-4 h-4 mr-1.5" />
                      )}
                      {prediction.classification}
                    </span>
                    <span className="text-xs text-ink-muted">
                      Tier: <strong className="text-ink font-semibold">{prediction.risk_level}</strong>
                    </span>
                  </div>
                </div>

                <div className="text-left sm:text-right sm:border-l sm:border-line sm:pl-4">
                  <span className="text-[11px] text-ink-muted block">Model Score (Uncalibrated)</span>
                  <span className="text-2xl font-semibold font-mono text-ink">
                    {(prediction.confidence_score * 100).toFixed(1)}%
                  </span>
                </div>
              </div>

              {/* Model Status, Calibration & Warnings */}
              <div className="bg-canvas border border-line rounded-lg p-3.5 space-y-2 text-xs text-ink">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">Model:</span>
                  <span className="font-mono text-ink-muted">{prediction.model_version}</span>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-medium border ${
                      prediction.model_status === 'production_default'
                        ? 'bg-mist text-teal border-line'
                        : prediction.model_status === 'experimental'
                        ? 'bg-coral-soft text-coral-dark border-coral/40'
                        : 'bg-white text-ink-muted border-line'
                    }`}
                  >
                    {prediction.model_status === 'production_default'
                      ? 'Production Default'
                      : prediction.model_status === 'experimental'
                      ? 'Experimental'
                      : 'Status unavailable'}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[11px] bg-white border border-line text-ink-muted">
                    {prediction.probability_calibration_status
                      ? `Calibration: ${prediction.probability_calibration_status}`
                      : 'Calibration status unavailable'}
                  </span>
                </div>
                {Array.isArray(prediction.warnings) && prediction.warnings.length > 0 && (
                  <ul className="list-disc list-inside space-y-0.5 text-coral-dark break-words text-[11px]">
                    {Array.from(new Set(prediction.warnings.filter(Boolean))).map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                )}
                <p className="text-[11px] text-ink-muted">
                  Research model output — this result is not a clinical diagnosis or calibrated clinical probability.
                </p>
              </div>

              {/* Probability Distribution Bar */}
              <div className="space-y-2">
                <div className="flex flex-wrap justify-between gap-1 text-xs text-ink-muted">
                  <span>Estimated Class Score Distribution</span>
                  <span className="font-mono text-ink font-medium">
                    Benign {(prediction.probability_benign * 100).toFixed(1)}% · Pathogenic {(prediction.probability_pathogenic * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="w-full bg-mist rounded-full h-2.5 overflow-hidden flex border border-line">
                  <div
                    style={{ width: `${prediction.probability_benign * 100}%` }}
                    className="bg-teal transition-all duration-500"
                    title={`Benign: ${(prediction.probability_benign * 100).toFixed(1)}%`}
                  />
                  <div
                    style={{ width: `${prediction.probability_pathogenic * 100}%` }}
                    className="bg-coral transition-all duration-500"
                    title={`Pathogenic: ${(prediction.probability_pathogenic * 100).toFixed(1)}%`}
                  />
                </div>
              </div>

              {/* Extracted Biological Features */}
              <div className="space-y-3">
                <h3 className="text-xs font-mono uppercase tracking-wider text-teal font-medium">
                  Extracted Computational Features
                </h3>
                <dl className="divide-y divide-line border border-line rounded-lg text-xs">
                  <div className="px-4 py-2.5 flex justify-between gap-4">
                    <dt className="text-ink-muted">Molecular Consequence</dt>
                    <dd className="font-medium text-ink text-right">{prediction.biological_features.molecular_consequence}</dd>
                  </div>
                  <div className="px-4 py-2.5 flex justify-between gap-4">
                    <dt className="text-ink-muted">Mutational Mechanism</dt>
                    <dd className="font-medium text-ink text-right">{prediction.biological_features.mutation_mechanism}</dd>
                  </div>
                  <div className="px-4 py-2.5 flex justify-between gap-4">
                    <dt className="text-ink-muted">Grantham Distance</dt>
                    <dd className="font-mono font-medium text-ink">
                      {prediction.biological_features.grantham_distance.toFixed(0)}
                    </dd>
                  </div>
                  <div className="px-4 py-2.5 flex justify-between gap-4">
                    <dt className="text-ink-muted">Gene Propensity Prior</dt>
                    <dd className="font-mono font-medium text-ink">
                      {prediction.biological_features.gene_pathogenicity_propensity.toFixed(3)}
                    </dd>
                  </div>
                </dl>
              </div>

              {/* Explanation */}
              <div className="space-y-1.5">
                <h3 className="text-xs font-mono uppercase tracking-wider text-teal font-medium">
                  Interpretation Notes
                </h3>
                <p className="bg-mist/50 border border-line rounded-lg p-3.5 text-xs text-ink leading-relaxed">
                  {prediction.explanation}
                </p>
              </div>

              {/* External Gene Annotation */}
              {prediction.external_annotation && (
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-mono uppercase tracking-wider text-teal font-medium">
                      External Gene Annotation
                    </span>
                    <span className="font-mono text-[11px] text-ink-muted">
                      {prediction.external_annotation.source}
                    </span>
                  </div>
                  <div className="bg-canvas border border-line rounded-lg p-3.5 text-xs space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <strong className="text-ink">{prediction.external_annotation.gene_symbol}</strong>
                      {prediction.external_annotation.ensembl_id && (
                        <span className="font-mono text-[11px] text-ink-muted">
                          {prediction.external_annotation.ensembl_id}
                        </span>
                      )}
                      {prediction.external_annotation.chromosome_location && (
                        <span className="text-[11px] text-ink-muted">
                          · {prediction.external_annotation.chromosome_location}
                        </span>
                      )}
                    </div>
                    <p className="text-ink-muted leading-relaxed text-[11px]">
                      {prediction.external_annotation.gene_description}
                    </p>
                  </div>
                </div>
              )}

              {/* Disclaimer */}
              <div className="border-t border-line pt-4 flex items-start gap-2 text-[11px] text-ink-muted">
                <ShieldAlert className="w-3.5 h-3.5 text-coral flex-shrink-0 mt-0.5" />
                <span>{prediction.scientific_disclaimer}</span>
              </div>
            </div>
          ) : (
            <div className="bg-white border border-line border-dashed rounded-xl p-12 text-center space-y-3">
              <Dna className="w-10 h-10 mx-auto text-teal/40 stroke-1" />
              <div>
                <h3 className="text-sm font-semibold text-ink">No Variant Analyzed Yet</h3>
                <p className="text-xs text-ink-muted mt-1 max-w-sm mx-auto">
                  Enter genomic coordinates on the left or pick an example variant above to run a
                  research prediction and inspect extracted features.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
