import Card from '../common/Card';
import Badge, { DRGradeBadge } from '../common/Badge';
import { formatPercent } from '../../utils/formatters';

function eyeSummaryRow(label, result) {
  const done = result?.screening_status === 'COMPLETED' || Boolean(result?.prediction);
  const cls = result?.predicted_class ?? result?.prediction?.predicted_class ?? null;
  const conf = result?.confidence ?? result?.prediction?.confidence ?? null;

  return { label, done, cls, conf };
}

export default function BilateralSummaryCard({ rightResult, leftResult, sessionId }) {
  const od = eyeSummaryRow('Right Eye (OD)', rightResult);
  const os = eyeSummaryRow('Left Eye (OS)', leftResult);
  const completedCount = (od.done ? 1 : 0) + (os.done ? 1 : 0);

  if (completedCount === 0) return null;

  const isComplete = completedCount === 2;
  const grades = [od.cls, os.cls].filter((v) => v !== null && v !== undefined);
  const highestGrade = grades.length > 0 ? Math.max(...grades) : null;

  return (
    <Card
      title="Bilateral Screening Summary"
      subtitle={
        sessionId
          ? `Session ${sessionId.slice(0, 8).toUpperCase()} · Independent OD & OS inference`
          : 'Preview mode — select a patient to persist this bilateral session'
      }
      action={
        <Badge variant={isComplete ? 'green' : 'amber'}>
          {isComplete ? 'Complete Bilateral' : 'Incomplete Bilateral'}
        </Badge>
      }
    >
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {[od, os].map((eye) => (
          <div
            key={eye.label}
            className="rounded-lg border border-[#E2E8F0] bg-slate-50/70 px-3.5 py-3"
          >
            <p className="text-[11px] font-medium text-[#64748B]">{eye.label}</p>
            <div className="mt-1.5">
              {eye.done && eye.cls !== null ? (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <DRGradeBadge grade={eye.cls} />
                  <span className="text-xs font-medium tabular-nums text-[#475569]">
                    {eye.conf != null ? formatPercent(eye.conf, 1) : '—'}
                  </span>
                </div>
              ) : (
                <Badge variant="neutral">Not Screened</Badge>
              )}
            </div>
          </div>
        ))}

        <div className="rounded-lg border border-[#E2E8F0] bg-white px-3.5 py-3">
          <p className="text-[11px] font-medium text-[#64748B]">Highest Screened Grade</p>
          <div className="mt-1.5">
            {highestGrade !== null ? (
              <DRGradeBadge grade={highestGrade} />
            ) : (
              <span className="text-xs text-[#64748B]">—</span>
            )}
          </div>
        </div>
      </div>

      {!isComplete && (
        <p className="mt-3 text-xs text-[#b45309]">
          Incomplete bilateral screening: {!od.done ? 'Right Eye (OD)' : 'Left Eye (OS)'} has not
          been screened. Unscreened eyes are never automatically assigned No DR.
        </p>
      )}

      <p className="mt-2.5 text-[11px] text-[#64748B]">
        AI predictions are screening support only and do not constitute confirmed medical
        diagnoses. Each eye is evaluated independently using ResNet50.
      </p>
    </Card>
  );
}
