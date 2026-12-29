import Badge, { DRGradeBadge } from '../common/Badge';
import Card from '../common/Card';
import ProbabilityChart from './ProbabilityChart';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function PredictionResultCard({ prediction, reviewStatus = 'Pending Review' }) {
  if (!prediction) return null;

  return (
    <Card
      title="Screening Result"
      subtitle={
        prediction.predicted_at
          ? `${formatDateTime(prediction.predicted_at)} · ${prediction.inference_time_ms} ms`
          : `Model: ${prediction.model_version}`
      }
      action={<Badge variant="amber">{reviewStatus}</Badge>}
    >
      <div className="space-y-4">
        {/* Headline prediction */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#E2E8F0] bg-slate-50/70 px-3.5 py-3">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-[#64748B]">
              Predicted DR Grade
            </p>
            <div className="mt-1">
              <DRGradeBadge grade={prediction.predicted_class} />
            </div>
          </div>
          <div className="text-right">
            <p className="text-[11px] font-medium uppercase tracking-wider text-[#64748B]">
              Model Confidence
            </p>
            <p className="mt-0.5 text-xl font-semibold tabular-nums text-[#0F172A]">
              {formatPercent(prediction.confidence, 1)}
            </p>
          </div>
        </div>

        {/* Five-class probability chart */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-[#475569]">
            Five-class probability distribution
          </p>
          <ProbabilityChart allClasses={prediction.all_classes} />
        </div>

        {/* Concise clinical context */}
        <div className="space-y-1 border-t border-[#E2E8F0] pt-3 text-xs leading-relaxed text-[#475569]">
          <p>
            <strong className="text-[#0F172A]">{prediction.severity}</strong> · Urgency:{' '}
            <strong className="text-[#0F172A]">{prediction.urgency}</strong>
          </p>
          <p>{prediction.recommendation}</p>
        </div>

        {/* Restrained disclaimer */}
        <p className="rounded-md border border-amber-200 bg-amber-50/60 px-3 py-2 text-[11px] leading-relaxed text-amber-900">
          Screening support only — model confidence is not diagnostic certainty. Results must be
          reviewed by a qualified ophthalmologist.
        </p>
      </div>
    </Card>
  );
}
