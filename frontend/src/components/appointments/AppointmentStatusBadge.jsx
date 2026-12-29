import { getAppointmentStatusMeta } from '../../constants/appointments';

export default function AppointmentStatusBadge({ status, isOverdue = false, isToday = false }) {
  const meta = getAppointmentStatusMeta(status);

  return (
    <span className="inline-flex flex-wrap items-center gap-1.5">
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}
      >
        <span
          className="h-1.5 w-1.5 rounded-full"
          style={{ backgroundColor: meta.dotColor }}
          aria-hidden="true"
        />
        {meta.label}
      </span>
      {status === 'scheduled' && isOverdue && (
        <span className="inline-flex items-center rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-700">
          Overdue
        </span>
      )}
      {status === 'scheduled' && !isOverdue && isToday && (
        <span className="inline-flex items-center rounded-full border border-sky-200 bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-700">
          Today
        </span>
      )}
    </span>
  );
}
