import { Link } from 'react-router-dom';
import { CalendarClock } from 'lucide-react';
import Card from '../common/Card';
import AppointmentStatusBadge from '../appointments/AppointmentStatusBadge';
import { formatDateTime } from '../../utils/formatters';

export default function UpcomingAppointmentsCard({
  appointments = [],
  todayCount = 0,
  overdueCount = 0,
  available = true,
}) {
  return (
    <Card
      title="Upcoming Appointments"
      subtitle={
        available
          ? `${todayCount} today · ${overdueCount} overdue`
          : 'Migration required'
      }
      action={
        <Link to="/appointments" className="text-xs font-medium text-[#2563EB] hover:underline">
          Manage
        </Link>
      }
      bodyClass="p-0"
    >
      {!available ? (
        <p className="px-4 py-10 text-center text-xs text-[#64748B]">
          Apply <code>004_appointment.sql</code> in Supabase to enable appointment tracking.
        </p>
      ) : appointments.length === 0 ? (
        <div className="flex flex-col items-center justify-center px-4 py-10 text-center">
          <CalendarClock className="mb-2 h-5 w-5 text-[#94A3B8]" aria-hidden="true" />
          <p className="text-xs text-[#64748B]">No upcoming appointments scheduled.</p>
          <Link
            to="/appointments"
            className="mt-1.5 text-xs font-medium text-[#2563EB] hover:underline"
          >
            Schedule follow-up
          </Link>
        </div>
      ) : (
        <ul className="divide-y divide-[#E2E8F0]">
          {appointments.slice(0, 5).map((appt) => (
            <li
              key={appt.id}
              className="flex items-center justify-between gap-3 px-4 py-3 transition-colors hover:bg-slate-50/70"
            >
              <div className="min-w-0">
                <p className="truncate text-[13px] font-medium text-[#0F172A]">
                  {appt.patient?.full_name || 'Patient'}
                </p>
                <p className="truncate text-xs text-[#64748B]">{appt.reason}</p>
                <p className="mt-0.5 text-[11px] tabular-nums text-[#64748B]">
                  {formatDateTime(appt.appointment_date)}
                </p>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-1.5">
                <AppointmentStatusBadge
                  status={appt.status}
                  isOverdue={appt.is_overdue}
                  isToday={appt.is_today}
                />
                <Link
                  to={`/appointments?appointmentId=${appt.id}`}
                  className="text-[11px] font-medium text-[#2563EB] hover:underline"
                >
                  Open
                </Link>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
