import { Link } from 'react-router-dom';
import { AlertTriangle, ShieldAlert } from 'lucide-react';
import Card from '../common/Card';
import Badge, { DRGradeBadge } from '../common/Badge';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function HighRiskCasesCard({ items = [] }) {
  return (
    <Card
      title="High-Risk Cases (Grade 3 & Grade 4)"
      subtitle="Severe NPDR and Proliferative DR flagged by AI screening"
      action={
        <Link
          to="/history?risk=high"
          className="text-xs font-semibold text-clinical-700 hover:underline"
        >
          View all
        </Link>
      }
      bodyClass="p-0"
    >
      {items.length === 0 ? (
        <div className="flex flex-col items-center justify-center px-6 py-8 text-center">
          <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
            <ShieldAlert className="h-4 w-4" aria-hidden="true" />
          </div>
          <p className="text-xs font-medium text-slate-700">No high-risk cases recorded</p>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Screenings predicted as Grade 3 (Severe NPDR) or Grade 4 (PDR) will appear here for
            priority review.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-red-100 bg-red-50/60 text-xs font-semibold uppercase tracking-wide text-red-900/80">
              <tr>
                <th className="px-5 py-3">Patient</th>
                <th className="px-5 py-3">AI Predicted Grade</th>
                <th className="px-5 py-3">AI Confidence</th>
                <th className="px-5 py-3">Clinical Review</th>
                <th className="px-5 py-3">Screening Date</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((row) => {
                const patient = row.patient || row.patients;
                return (
                  <tr key={row.id} className="hover:bg-red-50/20">
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2 font-medium text-slate-900">
                        <AlertTriangle
                          className="h-3.5 w-3.5 shrink-0 text-red-600"
                          aria-hidden="true"
                        />
                        <span>{patient?.full_name || '—'}</span>
                      </div>
                      <div className="pl-5 font-mono text-xs text-slate-500">
                        {patient?.medical_record_number || ''}
                      </div>
                    </td>
                    <td className="px-5 py-3">
                      <DRGradeBadge grade={row.predicted_class} />
                    </td>
                    <td className="px-5 py-3 text-slate-700">{formatPercent(row.confidence)}</td>
                    <td className="px-5 py-3">
                      {row.clinical_review ? (
                        <Badge variant="green">
                          Confirmed Grade {row.clinical_review.final_grade}
                        </Badge>
                      ) : (
                        <Badge variant="red">Review Pending</Badge>
                      )}
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-500">
                      {formatDateTime(row.created_at)}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/reports/${row.id}`}
                        className="text-xs font-semibold text-clinical-700 hover:underline"
                      >
                        Review Case
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
