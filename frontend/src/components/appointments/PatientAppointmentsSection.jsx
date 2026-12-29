import { CalendarPlus, Eye } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import { DRGradeBadge } from '../common/Badge';
import AppointmentStatusBadge from './AppointmentStatusBadge';
import { formatDateTime } from '../../utils/formatters';

export default function PatientAppointmentsSection({
  appointments = [],
  canSchedule = true,
  onSchedule,
  onSelectAppointment,
}) {
  return (
    <Card
      title="Follow-up Appointment History"
      subtitle="Scheduled and past diabetic retinopathy follow-up visits"
      action={
        canSchedule && (
          <Button size="sm" onClick={onSchedule}>
            <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Schedule Follow-up
          </Button>
        )
      }
      bodyClass="p-0"
    >
      {appointments.length === 0 ? (
        <p className="p-6 text-center text-xs text-slate-500">
          No follow-up appointments recorded for this patient yet.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-5 py-3">Date &amp; Time</th>
                <th className="px-5 py-3">Reason</th>
                <th className="px-5 py-3">Linked DR Grade</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {appointments.map((appt) => (
                <tr key={appt.id} className="hover:bg-slate-50/80">
                  <td className="px-5 py-3 font-medium text-slate-900">
                    {formatDateTime(appt.appointment_date)}
                  </td>
                  <td className="px-5 py-3 text-slate-700">{appt.reason}</td>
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
                      onClick={() => onSelectAppointment(appt)}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-clinical-700 hover:underline"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
