import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  CalendarDays,
  CalendarPlus,
  CheckCircle2,
  Clock,
  Eye,
  List,
  Search,
  XCircle,
} from 'lucide-react';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import Spinner from '../../components/common/Spinner';
import StatCard from '../../components/common/StatCard';
import EmptyState from '../../components/common/EmptyState';
import { DRGradeBadge } from '../../components/common/Badge';
import AppointmentStatusBadge from '../../components/appointments/AppointmentStatusBadge';
import AppointmentCalendar from '../../components/appointments/AppointmentCalendar';
import AppointmentFormModal from '../../components/appointments/AppointmentFormModal';
import AppointmentDetailsModal from '../../components/appointments/AppointmentDetailsModal';
import { APPOINTMENT_STATUSES } from '../../constants/appointments';
import { appointmentService } from '../../services/appointmentService';
import { extractApiError } from '../../utils/validators';
import { formatDateTime } from '../../utils/formatters';
import { useAuth } from '../../hooks/useAuth';

export default function AppointmentsPage() {
  const { role } = useAuth();
  const canCreate = role === 'doctor';
  const [searchParams, setSearchParams] = useSearchParams();

  const [viewMode, setViewMode] = useState('list'); // 'list' | 'calendar'
  const [appointments, setAppointments] = useState([]);
  const [total, setTotal] = useState(0);
  const [stats, setStats] = useState({
    total: 0,
    scheduled: 0,
    today: 0,
    upcoming: 0,
    overdue: 0,
    completed: 0,
    cancelled: 0,
    missed: 0,
  });

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState(searchParams.get('status') || '');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [editingAppointment, setEditingAppointment] = useState(null);
  const [selectedAppointment, setSelectedAppointment] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [listRes, statsRes] = await Promise.all([
        appointmentService.list({
          search: search.trim(),
          status: statusFilter,
          dateFrom,
          dateTo,
          page: 1,
          pageSize: 200,
        }),
        appointmentService.getStats(),
      ]);
      setAppointments(listRes.items || []);
      setTotal(listRes.total || 0);
      setStats(statsRes);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, dateFrom, dateTo]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Deep-link support: /appointments?appointmentId=<id> opens the appointment details modal
  useEffect(() => {
    const targetId = searchParams.get('appointmentId');
    if (!targetId) return;
    appointmentService
      .getById(targetId)
      .then((appt) => {
        setSelectedAppointment(appt);
      })
      .catch(() => {})
      .finally(() => {
        searchParams.delete('appointmentId');
        setSearchParams(searchParams, { replace: true });
      });
  }, [searchParams, setSearchParams]);

  const handleClearFilters = () => {
    setSearch('');
    setStatusFilter('');
    setDateFrom('');
    setDateTo('');
  };

  const handleFormSubmit = async (payload) => {
    setBusy(true);
    try {
      if (editingAppointment) {
        const updated = await appointmentService.update(editingAppointment.id, payload);
        if (selectedAppointment?.id === editingAppointment.id) {
          setSelectedAppointment(updated);
        }
      } else {
        await appointmentService.create(payload);
      }
      setFormOpen(false);
      setEditingAppointment(null);
      await loadData();
      return null;
    } catch (err) {
      return extractApiError(err);
    } finally {
      setBusy(false);
    }
  };

  const handleQuickStatus = async (appointmentId, nextStatus) => {
    setBusy(true);
    setError(null);
    try {
      const updated = await appointmentService.update(appointmentId, { status: nextStatus });
      if (selectedAppointment?.id === appointmentId) {
        setSelectedAppointment(updated);
      }
      await loadData();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (appointmentId) => {
    setBusy(true);
    setError(null);
    try {
      await appointmentService.remove(appointmentId);
      setSelectedAppointment(null);
      await loadData();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setBusy(false);
    }
  };

  const hasFilters = Boolean(search || statusFilter || dateFrom || dateTo);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Follow-up &amp; Appointments</h1>
          <p className="mt-1 text-sm text-slate-500">
            Schedule, track, and manage diabetic retinopathy follow-up visits ({total} shown).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setViewMode('list')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors ${
                viewMode === 'list' ? 'bg-clinical-50 text-clinical-800' : 'text-slate-600'
              }`}
            >
              <List className="h-3.5 w-3.5" aria-hidden="true" />
              List
            </button>
            <button
              type="button"
              onClick={() => setViewMode('calendar')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors ${
                viewMode === 'calendar' ? 'bg-clinical-50 text-clinical-800' : 'text-slate-600'
              }`}
            >
              <CalendarDays className="h-3.5 w-3.5" aria-hidden="true" />
              Calendar
            </button>
          </div>

          {canCreate && (
            <Button
              onClick={() => {
                setEditingAppointment(null);
                setFormOpen(true);
              }}
            >
              <CalendarPlus className="h-4 w-4" aria-hidden="true" />
              Schedule Appointment
            </Button>
          )}
        </div>
      </div>

      {error && <Alert variant="error">{error}</Alert>}

      {stats.overdue > 0 && (
        <Alert variant="warning" title="Overdue follow-up appointments">
          There {stats.overdue === 1 ? 'is' : 'are'} <strong>{stats.overdue}</strong> scheduled
          appointment{stats.overdue === 1 ? '' : 's'} past due. Review them to mark as completed,
          missed, or reschedule.
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <StatCard label="Total" value={stats.total} icon={CalendarDays} accent="blue" />
        <StatCard label="Today" value={stats.today} icon={Clock} accent="blue" />
        <StatCard label="Upcoming" value={stats.upcoming} icon={CalendarPlus} accent="blue" />
        <StatCard label="Completed" value={stats.completed} icon={CheckCircle2} accent="green" />
        <StatCard label="Cancelled" value={stats.cancelled} icon={XCircle} accent="amber" />
        <StatCard label="Missed" value={stats.missed} icon={AlertCircle} accent="red" />
      </div>

      <Card bodyClass="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              type="search"
              className="clinical-input pl-9"
              placeholder="Search patient name, MRN, or reason..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="md:col-span-2">
            <select
              className="clinical-input"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by appointment status"
            >
              <option value="">All Statuses</option>
              {APPOINTMENT_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <input
              type="date"
              className="clinical-input"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              aria-label="Filter from date"
            />
          </div>

          <div className="md:col-span-2">
            <input
              type="date"
              className="clinical-input"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              aria-label="Filter to date"
            />
          </div>

          <div className="flex items-center justify-end gap-2 md:col-span-2">
            {hasFilters && (
              <Button variant="secondary" size="md" onClick={handleClearFilters} className="w-full">
                Clear
              </Button>
            )}
          </div>
        </div>
      </Card>

      {loading ? (
        <div className="py-8">
          <Spinner label="Loading appointments..." />
        </div>
      ) : viewMode === 'calendar' ? (
        <AppointmentCalendar
          appointments={appointments}
          onSelectAppointment={(appt) => setSelectedAppointment(appt)}
        />
      ) : appointments.length === 0 ? (
        <EmptyState
          icon={CalendarDays}
          title="No appointments found"
          description={
            hasFilters
              ? 'No appointments match your current search or filter criteria.'
              : canCreate
                ? 'Schedule a follow-up visit for an assigned patient to start tracking care.'
                : 'No doctor appointments have been scheduled yet.'
          }
          action={
            canCreate && !hasFilters ? (
              <Button
                onClick={() => {
                  setEditingAppointment(null);
                  setFormOpen(true);
                }}
              >
                <CalendarPlus className="h-4 w-4" aria-hidden="true" />
                Schedule Appointment
              </Button>
            ) : null
          }
        />
      ) : (
        <Card bodyClass="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Date &amp; Time</th>
                  <th className="px-5 py-3">Patient</th>
                  <th className="px-5 py-3">Reason</th>
                  <th className="px-5 py-3">DR Screening</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {appointments.map((appt) => (
                  <tr
                    key={appt.id}
                    className={`hover:bg-slate-50/80 ${
                      appt.is_overdue ? 'bg-red-50/30' : appt.is_today && appt.status === 'scheduled' ? 'bg-sky-50/30' : ''
                    }`}
                  >
                    <td className="whitespace-nowrap px-5 py-3 font-medium text-slate-900">
                      {formatDateTime(appt.appointment_date)}
                    </td>
                    <td className="px-5 py-3">
                      <div className="font-medium text-slate-900">
                        {appt.patient?.full_name || '—'}
                      </div>
                      <div className="font-mono text-xs text-slate-500">
                        {appt.patient?.medical_record_number || ''}
                      </div>
                    </td>
                    <td className="px-5 py-3 text-slate-700">
                      {appt.reason}
                      {role === 'admin' && appt.doctor?.full_name && (
                        <div className="text-xs text-slate-400">Dr. {appt.doctor.full_name}</div>
                      )}
                    </td>
                    <td className="px-5 py-3">
                      {appt.prediction ? (
                        <DRGradeBadge grade={appt.prediction.predicted_class} />
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-5 py-3">
                      <AppointmentStatusBadge
                        status={appt.status}
                        isOverdue={appt.is_overdue}
                        isToday={appt.is_today}
                      />
                    </td>
                    <td className="px-5 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedAppointment(appt)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-clinical-700 hover:underline"
                      >
                        <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <AppointmentFormModal
        open={formOpen}
        onClose={() => {
          setFormOpen(false);
          setEditingAppointment(null);
        }}
        onSubmit={handleFormSubmit}
        initialAppointment={editingAppointment}
        loading={busy}
      />

      <AppointmentDetailsModal
        open={Boolean(selectedAppointment)}
        appointment={selectedAppointment}
        onClose={() => setSelectedAppointment(null)}
        onEdit={(appt) => {
          setEditingAppointment(appt);
          setFormOpen(true);
        }}
        onQuickStatus={handleQuickStatus}
        onDelete={handleDelete}
        busy={busy}
      />
    </div>
  );
}
