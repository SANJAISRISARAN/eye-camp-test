import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Calendar, CheckCircle2, Clock, FileText, Pencil, Trash2, User, XCircle } from 'lucide-react';
import Modal from '../common/Modal';
import Button from '../common/Button';
import Alert from '../common/Alert';
import { DRGradeBadge } from '../common/Badge';
import AppointmentStatusBadge from './AppointmentStatusBadge';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function AppointmentDetailsModal({
  open,
  appointment,
  onClose,
  onEdit,
  onQuickStatus,
  onDelete,
  busy = false,
}) {
  const [confirmAction, setConfirmAction] = useState(null); // 'cancel' | 'delete' | null

  if (!appointment) return null;

  const handleClose = () => {
    setConfirmAction(null);
    onClose();
  };

  const handleConfirm = async () => {
    if (confirmAction === 'cancel') {
      await onQuickStatus(appointment.id, 'cancelled');
    } else if (confirmAction === 'delete') {
      await onDelete(appointment.id);
    }
    setConfirmAction(null);
  };

  const patient = appointment.patient;
  const doctor = appointment.doctor;
  const prediction = appointment.prediction;

  return (
    <Modal open={open} onClose={handleClose} title="Appointment Details" maxWidth="max-w-lg">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <AppointmentStatusBadge
            status={appointment.status}
            isOverdue={appointment.is_overdue}
            isToday={appointment.is_today}
          />
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600">
            <Calendar className="h-3.5 w-3.5 text-clinical-700" aria-hidden="true" />
            {formatDateTime(appointment.appointment_date)}
          </span>
        </div>

        <div className="space-y-3 text-sm">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Reason
            </p>
            <p className="mt-0.5 font-semibold text-slate-900">{appointment.reason}</p>
          </div>

          <div className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 sm:grid-cols-2">
            <div>
              <p className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase text-slate-500">
                <User className="h-3 w-3" aria-hidden="true" />
                Patient
              </p>
              <p className="mt-0.5 font-medium text-slate-900">
                {patient?.full_name || '—'}
              </p>
              <p className="font-mono text-xs text-slate-500">
                {patient?.medical_record_number || ''}
              </p>
              {patient?.id && (
                <Link
                  to={`/patients/${patient.id}`}
                  onClick={handleClose}
                  className="mt-1 inline-block text-xs font-semibold text-clinical-700 hover:underline"
                >
                  Open patient profile
                </Link>
              )}
            </div>
            <div>
              <p className="text-[11px] font-semibold uppercase text-slate-500">
                Attending Doctor
              </p>
              <p className="mt-0.5 font-medium text-slate-900">
                {doctor?.full_name || doctor?.email || '—'}
              </p>
              {doctor?.specialization && (
                <p className="text-xs text-slate-500">{doctor.specialization}</p>
              )}
            </div>
          </div>

          {prediction && (
            <div className="rounded-lg border border-clinical-200 bg-clinical-50/50 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase text-clinical-800">
                    <FileText className="h-3 w-3" aria-hidden="true" />
                    Linked Screening Prediction
                  </p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-2">
                    <DRGradeBadge grade={prediction.predicted_class} />
                    <span className="text-xs text-slate-600">
                      {formatPercent(prediction.confidence)} confidence
                    </span>
                  </div>
                </div>
                <Link
                  to={`/reports/${prediction.id}`}
                  onClick={handleClose}
                  className="text-xs font-semibold text-clinical-700 hover:underline"
                >
                  View Review &amp; PDF
                </Link>
              </div>
            </div>
          )}

          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Clinical Notes
            </p>
            <p className="mt-0.5 whitespace-pre-wrap rounded-lg border border-slate-100 bg-slate-50/70 p-2.5 text-xs text-slate-700">
              {appointment.notes || 'No clinical notes added.'}
            </p>
          </div>
        </div>

        {confirmAction && (
          <Alert
            variant={confirmAction === 'delete' ? 'error' : 'warning'}
            title={
              confirmAction === 'delete'
                ? 'Confirm permanent deletion'
                : 'Confirm cancellation'
            }
          >
            <p>
              {confirmAction === 'delete'
                ? 'This will permanently delete the appointment record.'
                : 'This will mark the appointment status as cancelled.'}
            </p>
            <div className="mt-2.5 flex gap-2">
              <Button
                size="sm"
                variant={confirmAction === 'delete' ? 'danger' : 'primary'}
                loading={busy}
                onClick={handleConfirm}
              >
                Confirm
              </Button>
              <Button size="sm" variant="secondary" onClick={() => setConfirmAction(null)}>
                Keep Appointment
              </Button>
            </div>
          </Alert>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <div className="flex flex-wrap gap-2">
            {appointment.status === 'scheduled' && (
              <>
                <Button
                  size="sm"
                  variant="subtle"
                  loading={busy}
                  onClick={() => onQuickStatus(appointment.id, 'completed')}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Complete
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  loading={busy}
                  onClick={() => onQuickStatus(appointment.id, 'missed')}
                >
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  Missed
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={busy}
                  onClick={() => setConfirmAction('cancel')}
                >
                  <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  Cancel
                </Button>
              </>
            )}
          </div>

          <div className="flex gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={busy}
              onClick={() => {
                setConfirmAction(null);
                onEdit(appointment);
              }}
            >
              <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
              Edit
            </Button>
            <Button
              size="sm"
              variant="danger"
              disabled={busy}
              onClick={() => setConfirmAction('delete')}
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              Delete
            </Button>
          </div>
        </div>
      </div>
    </Modal>
  );
}
