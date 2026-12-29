import { Download, FileText } from 'lucide-react';
import { formatDateTime } from '../../utils/formatters';

export default function ReportCard({ report }) {
  return (
    <div className="clinical-card flex flex-wrap items-center justify-between gap-4 p-4">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-clinical-50 text-clinical-700">
          <FileText className="h-5 w-5" aria-hidden="true" />
        </div>
        <div>
          <div className="text-sm font-semibold text-slate-900">{report.report_number}</div>
          <div className="text-xs text-slate-500">
            Generated {formatDateTime(report.created_at)}
          </div>
        </div>
      </div>

      {report.signed_download_url ? (
        <a
          href={report.signed_download_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          Download PDF
        </a>
      ) : (
        <span className="text-xs text-slate-400">PDF URL unavailable</span>
      )}
    </div>
  );
}
