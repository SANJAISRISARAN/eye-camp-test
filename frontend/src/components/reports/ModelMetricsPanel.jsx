import Card from '../common/Card';
import { formatPercent } from '../../utils/formatters';

export default function ModelMetricsPanel({ evaluation }) {
  if (!evaluation?.available || !evaluation.final_metrics) return null;
  const m = evaluation.final_metrics;

  return (
    <Card
      title="Validated ResNet50 Benchmark Metrics"
      subtitle={`Loaded from saved test evaluation (${m.test_images} held-out images)`}
    >
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-lg bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Test Accuracy</div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {formatPercent(m.test_accuracy, 2)}
          </div>
        </div>
        <div className="rounded-lg bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Macro ROC-AUC</div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {Number(m.macro_roc_auc_ovr).toFixed(4)}
          </div>
        </div>
        <div className="rounded-lg bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Macro F1</div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {Number(m.macro_f1).toFixed(4)}
          </div>
        </div>
        <div className="rounded-lg bg-slate-50 p-3">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Precision / Recall</div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {Number(m.macro_precision).toFixed(3)} / {Number(m.macro_recall).toFixed(3)}
          </div>
        </div>
      </div>
    </Card>
  );
}
