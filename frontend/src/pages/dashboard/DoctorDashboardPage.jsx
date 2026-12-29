import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  CalendarClock,
  ClipboardCheck,
  ScanEye,
  Users,
} from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import StatCard from '../../components/common/StatCard';
import Alert from '../../components/common/Alert';
import Button from '../../components/common/Button';
import SeverityDistributionChart from '../../components/dashboard/SeverityDistributionChart';
import ScreeningActivityChart from '../../components/dashboard/ScreeningActivityChart';
import RecentScreeningsTable from '../../components/dashboard/RecentScreeningsTable';
import UpcomingAppointmentsCard from '../../components/dashboard/UpcomingAppointmentsCard';
import { predictionService } from '../../services/predictionService';
import { screeningService } from '../../services/screeningService';
import { extractApiError } from '../../utils/validators';
import { useAuth } from '../../hooks/useAuth';

function DashboardSkeleton() {
  return (
    <div className="space-y-5 animate-pulse" aria-busy="true" aria-label="Loading overview">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="clinical-card h-24 px-4 py-3.5">
            <div className="h-3 w-24 rounded bg-slate-200/80" />
            <div className="mt-3 h-7 w-14 rounded bg-slate-200" />
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="clinical-card h-72 bg-white" />
        <div className="clinical-card h-72 bg-white" />
      </div>
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="clinical-card h-64 bg-white xl:col-span-7" />
        <div className="clinical-card h-64 bg-white xl:col-span-5" />
      </div>
    </div>
  );
}

export default function DoctorDashboardPage() {
  const { profile, role } = useAuth();
  const [activityDays, setActivityDays] = useState(30);
  const [summary, setSummary] = useState(null);
  const [supabaseConfigured, setSupabaseConfigured] = useState(true);
  const [loading, setLoading] = useState(true);
  const [activityLoading, setActivityLoading] = useState(false);
  const [error, setError] = useState(null);

  const todayFormatted = new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

  const loadDashboard = useCallback(async (days, isRangeSwitch = false) => {
    if (isRangeSwitch) {
      setActivityLoading(true);
    } else {
      setLoading(true);
    }
    setError(null);

    try {
      const health = await screeningService.getHealth();
      const configured = Boolean(health?.supabase_configured);
      setSupabaseConfigured(configured);

      if (configured) {
        const dash = await predictionService.getDashboardSummary({ activityDays: days });
        setSummary(dash);
      } else {
        setSummary(null);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
      setActivityLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard(activityDays, summary !== null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activityDays, loadDashboard]);

  const subtitleParts = [todayFormatted];
  if (profile?.specialization) subtitleParts.push(profile.specialization);
  if (role === 'admin') subtitleParts.push('Administrator view');

  return (
    <PageContainer
      title={profile?.full_name ? `Welcome back, ${profile.full_name}` : 'Clinical Overview'}
      description={subtitleParts.join(' · ')}
      actions={
        <Link
          to="/screening"
          className="inline-flex h-9 items-center gap-1.5 rounded-md bg-[#2563EB] px-3.5 text-[13px] font-medium text-white shadow-subtle transition-colors hover:bg-[#1d4ed8]"
        >
          <ScanEye className="h-4 w-4" aria-hidden="true" />
          New Screening
        </Link>
      }
    >
      {error && (
        <Alert variant="error" title="Could not load overview">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>{error}</span>
            <Button size="sm" variant="secondary" onClick={() => loadDashboard(activityDays, false)}>
              Retry
            </Button>
          </div>
        </Alert>
      )}

      {!loading && !supabaseConfigured && (
        <Alert variant="warning" title="Database not configured">
          Configure Supabase credentials in <code>backend/.env</code> to display live patient,
          screening, and appointment metrics.
        </Alert>
      )}

      {loading ? (
        <DashboardSkeleton />
      ) : (
        <>
          {/* 4 Compact Primary KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Patients"
              value={summary?.total_patients ?? 0}
              helper="Assigned patient records"
              icon={Users}
              accent="blue"
              to="/patients"
            />
            <StatCard
              label="Total Screenings"
              value={summary?.total_screenings ?? 0}
              helper={`${summary?.screenings_this_month ?? 0} this month`}
              icon={ScanEye}
              accent="slate"
              to="/screening-history"
            />
            <StatCard
              label="Pending Reviews"
              value={summary?.pending_reviews ?? 0}
              helper={`${summary?.reviewed_cases ?? 0} reviewed`}
              icon={ClipboardCheck}
              accent={summary?.pending_reviews > 0 ? 'amber' : 'green'}
              to="/screening-history?review=pending"
            />
            <StatCard
              label="Appointments"
              value={summary?.upcoming_appointments_count ?? 0}
              helper={
                summary?.appointments_available === false
                  ? 'Migration required'
                  : `${summary?.today_appointments_count ?? 0} due today`
              }
              icon={CalendarClock}
              accent={summary?.overdue_appointments_count > 0 ? 'amber' : 'blue'}
              to="/appointments?status=scheduled"
            />
          </div>

          {/* Contextual High-Risk Notice (only shown when Grade 3–4 cases exist) */}
          {summary?.high_risk_cases > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-red-200 bg-red-50/70 px-4 py-2.5 text-xs text-red-900">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0 text-[#DC2626]" aria-hidden="true" />
                <span>
                  <strong>{summary.high_risk_cases}</strong> AI-flagged high-risk case
                  {summary.high_risk_cases === 1 ? '' : 's'} (Grade 3 Severe NPDR / Grade 4 PDR)
                  recorded.
                </span>
              </div>
              <Link
                to="/screening-history?risk=high"
                className="font-semibold text-[#DC2626] hover:underline"
              >
                Review high-risk cases
              </Link>
            </div>
          )}

          {/* Analytics Row */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <SeverityDistributionChart distribution={summary?.grade_distribution || {}} />
            <ScreeningActivityChart
              series={summary?.activity_series || []}
              days={activityDays}
              onChangeDays={setActivityDays}
              loading={activityLoading}
            />
          </div>

          {/* Recent Screenings & Upcoming Appointments */}
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            <div className="xl:col-span-7">
              <RecentScreeningsTable items={summary?.recent_screenings || []} />
            </div>
            <div className="xl:col-span-5">
              <UpcomingAppointmentsCard
                appointments={summary?.upcoming_appointments || []}
                todayCount={summary?.today_appointments_count ?? 0}
                overdueCount={summary?.overdue_appointments_count ?? 0}
                available={summary?.appointments_available ?? true}
              />
            </div>
          </div>

          <p className="text-[11px] text-[#64748B]">
            RetinaScreen AI provides screening support only and does not replace ophthalmologist
            diagnosis. AI confidence scores do not indicate diagnostic certainty.
          </p>
        </>
      )}
    </PageContainer>
  );
}
