import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search } from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Alert from '../../components/common/Alert';
import Button from '../../components/common/Button';
import LoadingState from '../../components/common/LoadingState';
import RecentScreeningsTable from '../../components/dashboard/RecentScreeningsTable';
import { DR_CLASSES } from '../../constants/drClasses';
import { predictionService } from '../../services/predictionService';
import { extractApiError } from '../../utils/validators';

export default function ScreeningHistoryPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [gradeFilter, setGradeFilter] = useState(searchParams.get('grade') || '');
  const [riskFilter, setRiskFilter] = useState(searchParams.get('risk') || '');
  const [reviewFilter, setReviewFilter] = useState(searchParams.get('review') || '');
  const [periodFilter, setPeriodFilter] = useState(searchParams.get('period') || '');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      let computedFrom;
      if (dateFrom) {
        computedFrom = new Date(`${dateFrom}T00:00:00`).toISOString();
      } else if (periodFilter === 'month') {
        const now = new Date();
        computedFrom = new Date(now.getFullYear(), now.getMonth(), 1).toISOString();
      }
      const computedTo = dateTo
        ? new Date(`${dateTo}T23:59:59.999`).toISOString()
        : undefined;

      const res = await predictionService.list({
        predictedClass: gradeFilter === '' ? undefined : Number(gradeFilter),
        minClass: gradeFilter === '' && riskFilter === 'high' ? 3 : undefined,
        reviewStatus: reviewFilter || undefined,
        dateFrom: computedFrom,
        dateTo: computedTo,
        page: 1,
        pageSize: 100,
      });
      setItems(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [gradeFilter, riskFilter, reviewFilter, periodFilter, dateFrom, dateTo]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const filteredItems = useMemo(() => {
    if (!search.trim()) return items;
    const needle = search.trim().toLowerCase();
    return items.filter((row) => {
      const pt = row.patient || row.patients || {};
      return (
        String(pt.full_name || '').toLowerCase().includes(needle) ||
        String(pt.medical_record_number || '').toLowerCase().includes(needle) ||
        String(row.predicted_label || '').toLowerCase().includes(needle)
      );
    });
  }, [items, search]);

  const clearFilters = () => {
    setSearch('');
    setGradeFilter('');
    setRiskFilter('');
    setReviewFilter('');
    setPeriodFilter('');
    setDateFrom('');
    setDateTo('');
    setSearchParams({});
  };

  const hasFilters = Boolean(
    search || gradeFilter || riskFilter || reviewFilter || periodFilter || dateFrom || dateTo
  );

  return (
    <PageContainer
      title="Screening History"
      description={`${filteredItems.length} of ${total} matching screening record${total === 1 ? '' : 's'}`}
    >
      {error && <Alert variant="error">{error}</Alert>}

      <Card bodyClass="p-3.5">
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-12">
          <div className="relative md:col-span-3">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#94A3B8]"
              aria-hidden="true"
            />
            <input
              type="search"
              className="clinical-input pl-8"
              placeholder="Search patient or MRN..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="md:col-span-2">
            <select
              className="clinical-input"
              value={gradeFilter}
              onChange={(e) => {
                setGradeFilter(e.target.value);
                if (e.target.value !== '') setRiskFilter('');
              }}
              aria-label="Filter by DR grade"
            >
              <option value="">All Grades</option>
              {DR_CLASSES.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.displayLabel}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <select
              className="clinical-input"
              value={riskFilter}
              onChange={(e) => {
                setRiskFilter(e.target.value);
                if (e.target.value === 'high') setGradeFilter('');
              }}
              aria-label="Filter by risk level"
            >
              <option value="">All Risk Levels</option>
              <option value="high">High-Risk (3–4)</option>
            </select>
          </div>

          <div className="md:col-span-2">
            <select
              className="clinical-input"
              value={reviewFilter}
              onChange={(e) => setReviewFilter(e.target.value)}
              aria-label="Filter by review status"
            >
              <option value="">All Reviews</option>
              <option value="pending">Pending</option>
              <option value="reviewed">Reviewed</option>
              <option value="referred">Referred</option>
            </select>
          </div>

          <div className="md:col-span-3 flex items-center gap-2">
            <input
              type="date"
              className="clinical-input"
              value={dateFrom}
              onChange={(e) => {
                setDateFrom(e.target.value);
                setPeriodFilter('');
              }}
              aria-label="Filter from date"
            />
            <input
              type="date"
              className="clinical-input"
              value={dateTo}
              onChange={(e) => {
                setDateTo(e.target.value);
                setPeriodFilter('');
              }}
              aria-label="Filter to date"
            />
            {hasFilters && (
              <Button variant="secondary" size="sm" onClick={clearFilters}>
                Clear
              </Button>
            )}
          </div>
        </div>
      </Card>

      {loading ? (
        <div className="clinical-card p-2">
          <LoadingState rows={6} label="Loading screening history..." />
        </div>
      ) : (
        <RecentScreeningsTable
          items={filteredItems}
          title="Screening Records"
          subtitle="Click View on any record to inspect images, submit clinical review, or download PDF"
          showViewAll={false}
        />
      )}
    </PageContainer>
  );
}
