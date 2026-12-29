export const APPOINTMENT_STATUSES = [
  {
    value: 'scheduled',
    label: 'Scheduled',
    badgeClass: 'border-clinical-200 bg-clinical-50 text-clinical-800',
    dotColor: '#1d4ed8',
    calendarPill: 'bg-clinical-50 text-clinical-800 border-clinical-200 hover:bg-clinical-100',
  },
  {
    value: 'completed',
    label: 'Completed',
    badgeClass: 'border-emerald-200 bg-emerald-50 text-emerald-800',
    dotColor: '#059669',
    calendarPill: 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100',
  },
  {
    value: 'cancelled',
    label: 'Cancelled',
    badgeClass: 'border-slate-200 bg-slate-100 text-slate-600',
    dotColor: '#64748b',
    calendarPill: 'bg-slate-100 text-slate-600 border-slate-200 hover:bg-slate-200',
  },
  {
    value: 'missed',
    label: 'Missed',
    badgeClass: 'border-amber-200 bg-amber-50 text-amber-800',
    dotColor: '#d97706',
    calendarPill: 'bg-amber-50 text-amber-800 border-amber-200 hover:bg-amber-100',
  },
];

export const COMMON_APPOINTMENT_REASONS = [
  'Annual DR Screening Follow-up',
  'Mild NPDR Monitoring (6–12 months)',
  'Moderate NPDR Follow-up & OCT Evaluation',
  'Severe NPDR Urgent Specialist Review',
  'Proliferative DR Treatment Follow-up',
  'Repeat Retinal Fundus Imaging',
  'Post-Intervention Checkup',
];

export function getAppointmentStatusMeta(status) {
  return (
    APPOINTMENT_STATUSES.find((s) => s.value === status) || APPOINTMENT_STATUSES[0]
  );
}

/**
 * Returns local UTC offset in minutes with standard east-positive sign
 * (e.g. +330 for IST UTC+05:30), matching Python timedelta(minutes=...).
 */
export function getLocalTzOffsetMinutes() {
  return -new Date().getTimezoneOffset();
}

/** Convert an ISO timestamp string to an HTML datetime-local input value in local time. */
export function toDateTimeLocalValue(isoString) {
  if (!isoString) return '';
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(
    dt.getHours()
  )}:${pad(dt.getMinutes())}`;
}

/** Convert a YYYY-MM-DD local date key for calendar grouping. */
export function toLocalDateKey(value) {
  const dt = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(dt.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
}

export function formatTimeOnly(isoString) {
  if (!isoString) return '—';
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return '—';
  return dt.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
}

/** Default datetime-local value set to tomorrow at 10:00 AM local time. */
export function getDefaultAppointmentDateTimeLocal() {
  const dt = new Date();
  dt.setDate(dt.getDate() + 1);
  dt.setHours(10, 0, 0, 0);
  return toDateTimeLocalValue(dt.toISOString());
}
