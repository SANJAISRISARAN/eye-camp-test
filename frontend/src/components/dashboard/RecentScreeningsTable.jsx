import { Link } from 'react-router-dom';
import Card from '../common/Card';
import Badge, { DRGradeBadge } from '../common/Badge';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function RecentScreeningsTable({
  items = [],
  title = 'Recent Screenings',
  subtitle = 'AI predictions pending or verified by clinician review',
  showViewAll = true,
}) {
  return (
    <Card
      title={title}
      subtitle={subtitle}
      action={
        showViewAll ? (
          <Link to="/screening-history" className="text-xs font-medium text-[#2563EB] hover:underline">
            View all
          </Link>
        ) : null
      }
      bodyClass="p-0"
    >
      {items.length === 0 ? (
        <p className="px-4 py-10 text-center text-xs text-[#64748B]">
          No screening records yet. Start a screening to see results here.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="border-b border-[#E2E8F0] bg-slate-50/70">
              <tr>
                <th className="table-th">Patient</th>
                <th className="table-th">AI Grade</th>
                <th className="table-th">Confidence</th>
                <th className="table-th">Review</th>
                <th className="table-th">Date</th>
                <th className="table-th text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {items.map((row) => {
                const patient = row.patient || row.patients;
                return (
                  <tr key={row.id} className="transition-colors hover:bg-slate-50/70">
                    <td className="table-td">
                      <div className="font-medium text-[#0F172A]">{patient?.full_name || '—'}</div>
                      <div className="font-mono text-[11px] text-[#64748B]">
                        {patient?.medical_record_number || ''}
                      </div>
                    </td>
                    <td className="table-td">
                      <DRGradeBadge grade={row.predicted_class} />
                    </td>
                    <td className="table-td tabular-nums text-[#475569]">
                      {formatPercent(row.confidence)}
                    </td>
                    <td className="table-td">
                      {row.clinical_review ? (
                        <Badge variant="green">
                          Confirmed · G{row.clinical_review.final_grade}
                        </Badge>
                      ) : (
                        <Badge variant="amber">Pending</Badge>
                      )}
                    </td>
                    <td className="table-td whitespace-nowrap text-xs tabular-nums text-[#64748B]">
                      {formatDateTime(row.created_at)}
                    </td>
                    <td className="table-td text-right">
                      <Link
                        to={`/reports/${row.id}`}
                        className="text-xs font-medium text-[#2563EB] hover:underline"
                      >
                        View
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
