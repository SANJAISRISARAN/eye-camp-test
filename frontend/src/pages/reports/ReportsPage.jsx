import { useEffect, useMemo, useState } from 'react';
import { FileText, Search } from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import LoadingState from '../../components/common/LoadingState';
import EmptyState from '../../components/common/EmptyState';
import ReportCard from '../../components/reports/ReportCard';
import StatCard from '../../components/common/StatCard';
import { reportService } from '../../services/reportService';
import { extractApiError } from '../../utils/validators';

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [search, setSearch] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    reportService
      .list({ page: 1, pageSize: 100 })
      .then((repRes) => {
        if (active) setReports(repRes.items || []);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredReports = useMemo(() => {
    return reports.filter((rep) => {
      if (search.trim()) {
        const needle = search.trim().toLowerCase();
        const matchesNum = String(rep.report_number || '').toLowerCase().includes(needle);
        const matchesPred = String(rep.prediction_id || '').toLowerCase().includes(needle);
        if (!matchesNum && !matchesPred) return false;
      }
      if (dateFilter && rep.created_at) {
        const day = new Date(rep.created_at).toISOString().slice(0, 10);
        if (day !== dateFilter) return false;
      }
      return true;
    });
  }, [reports, search, dateFilter]);

  const downloadableCount = reports.filter((r) => Boolean(r.signed_download_url)).length;

  return (
    <PageContainer
      title="Reports"
      description="Manage generated PDF diabetic retinopathy screening reports stored privately in Supabase."
    >
      {error && <Alert variant="error">{error}</Alert>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Total Reports"
          value={reports.length}
          helper="Stored screening PDFs"
          icon={FileText}
          accent="blue"
        />
        <StatCard
          label="Ready for Download"
          value={downloadableCount}
          helper="Valid signed URLs"
          icon={FileText}
          accent="green"
        />
        <StatCard
          label="Filtered Results"
          value={filteredReports.length}
          helper={dateFilter || search ? 'Matching filters' : 'All records'}
          icon={Search}
          accent="slate"
        />
      </div>

      <Card bodyClass="p-3.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative min-w-[220px] flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#94A3B8]"
              aria-hidden="true"
            />
            <input
              type="search"
              className="clinical-input pl-8"
              placeholder="Search report number or screening ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <input
            type="date"
            className="clinical-input w-44"
            value={dateFilter}
            onChange={(e) => setDateFilter(e.target.value)}
            aria-label="Filter reports by date"
          />
          {(search || dateFilter) && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                setSearch('');
                setDateFilter('');
              }}
            >
              Clear
            </Button>
          )}
        </div>
      </Card>

      {loading ? (
        <div className="clinical-card p-2">
          <LoadingState rows={5} label="Loading reports..." />
        </div>
      ) : filteredReports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title={reports.length === 0 ? 'No PDF reports yet' : 'No matching reports'}
          description={
            reports.length === 0
              ? 'Open any screening from Screening History to complete clinician review and generate a downloadable PDF report.'
              : 'Try clearing your search or date filter.'
          }
        />
      ) : (
        <div className="space-y-2.5">
          {filteredReports.map((report) => (
            <ReportCard key={report.id} report={report} />
          ))}
        </div>
      )}
    </PageContainer>
  );
}
