import { useEffect, useState } from 'react';
import Modal from '../common/Modal';
import Button from '../common/Button';
import Alert from '../common/Alert';
import {
  APPOINTMENT_STATUSES,
  COMMON_APPOINTMENT_REASONS,
  getDefaultAppointmentDateTimeLocal,
  toDateTimeLocalValue,
} from '../../constants/appointments';
import { patientService } from '../../services/patientService';
import { predictionService } from '../../services/predictionService';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function AppointmentFormModal({
  open,
  onClose,
  onSubmit,
  initialAppointment = null,
  lockedPatient = null,
  loading = false,
}) {
  const isEdit = Boolean(initialAppointment);

  const [patients, setPatients] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [loadingPreds, setLoadingPreds] = useState(false);

  const [patientId, setPatientId] = useState('');
  const [appointmentDate, setAppointmentDate] = useState('');
  const [reason, setReason] = useState('');
  const [predictionId, setPredictionId] = useState('');
  const [status, setStatus] = useState('scheduled');
  const [notes, setNotes] = useState('');
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!open) return;
    setError(null);

    if (initialAppointment) {
      setPatientId(initialAppointment.patient_id || '');
      setAppointmentDate(toDateTimeLocalValue(initialAppointment.appointment_date));
      setReason(initialAppointment.reason || '');
      setPredictionId(initialAppointment.prediction_id || '');
      setStatus(initialAppointment.status || 'scheduled');
      setNotes(initialAppointment.notes || '');
    } else {
      setPatientId(lockedPatient?.id || '');
      setAppointmentDate(getDefaultAppointmentDateTimeLocal());
      setReason('');
      setPredictionId('');
      setStatus('scheduled');
      setNotes('');
    }
  }, [open, initialAppointment, lockedPatient]);

  useEffect(() => {
    if (!open || lockedPatient || isEdit) return;
    patientService
      .list({ page: 1, pageSize: 100 })
      .then((res) => setPatients(res.items || []))
      .catch(() => setPatients([]));
  }, [open, lockedPatient, isEdit]);

  useEffect(() => {
    if (!open || !patientId) {
      setPredictions([]);
      return;
    }
    let active = true;
    setLoadingPreds(true);
    predictionService
      .list({ patientId, page: 1, pageSize: 50 })
      .then((res) => {
        if (active) setPredictions(res.items || []);
      })
      .catch(() => {
        if (active) setPredictions([]);
      })
      .finally(() => {
        if (active) setLoadingPreds(false);
      });
    return () => {
      active = false;
    };
  }, [open, patientId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    if (!isEdit && !patientId) {
      setError('Please select a patient.');
      return;
    }
    if (!appointmentDate) {
      setError('Please choose a date and time for the appointment.');
      return;
    }
    const parsedDate = new Date(appointmentDate);
    if (Number.isNaN(parsedDate.getTime())) {
      setError('Invalid appointment date or time.');
      return;
    }

    const originalLocal = initialAppointment
      ? toDateTimeLocalValue(initialAppointment.appointment_date)
      : '';
    const dateChanged = !isEdit || appointmentDate !== originalLocal;
    if (dateChanged && parsedDate.getTime() < Date.now() - 60_000) {
      setError('Appointment date and time cannot be in the past.');
      return;
    }

    if (!reason.trim() || reason.trim().length < 2) {
      setError('Please enter a follow-up reason.');
      return;
    }

    const payload = isEdit
      ? {
          ...(dateChanged ? { appointment_date: parsedDate.toISOString() } : {}),
          reason: reason.trim(),
          notes: notes.trim() || null,
          prediction_id: predictionId || null,
          status,
        }
      : {
          patient_id: patientId,
          appointment_date: parsedDate.toISOString(),
          reason: reason.trim(),
          notes: notes.trim() || null,
          prediction_id: predictionId || null,
        };

    const errMsg = await onSubmit(payload);
    if (errMsg) setError(errMsg);
  };

  const patientDisplay =
    lockedPatient ||
    initialAppointment?.patient ||
    patients.find((p) => p.id === patientId);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEdit ? 'Edit / Reschedule Appointment' : 'Schedule Follow-up Appointment'}
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error">{error}</Alert>}

        <div>
          <label className="clinical-label" htmlFor="appt_patient">
            Patient *
          </label>
          {lockedPatient || isEdit ? (
            <input
              id="appt_patient"
              className="clinical-input"
              value={
                patientDisplay
                  ? `${patientDisplay.full_name} (${patientDisplay.medical_record_number})`
                  : patientId
              }
              disabled
            />
          ) : (
            <select
              id="appt_patient"
              className="clinical-input"
              value={patientId}
              onChange={(e) => {
                setPatientId(e.target.value);
                setPredictionId('');
              }}
              required
            >
              <option value="">Select an assigned patient...</option>
              {patients.map((pt) => (
                <option key={pt.id} value={pt.id}>
                  {pt.full_name} ({pt.medical_record_number})
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="clinical-label" htmlFor="appt_date">
              Date &amp; Time *
            </label>
            <input
              id="appt_date"
              type="datetime-local"
              className="clinical-input"
              value={appointmentDate}
              min={isEdit ? undefined : toDateTimeLocalValue(new Date().toISOString())}
              onChange={(e) => setAppointmentDate(e.target.value)}
              required
            />
          </div>

          {isEdit && (
            <div>
              <label className="clinical-label" htmlFor="appt_status">
                Status
              </label>
              <select
                id="appt_status"
                className="clinical-input"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                {APPOINTMENT_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        <div>
          <label className="clinical-label" htmlFor="appt_reason">
            Appointment Reason *
          </label>
          <input
            id="appt_reason"
            list="common_appt_reasons"
            className="clinical-input"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. Moderate NPDR Follow-up & OCT Evaluation"
            maxLength={255}
            required
          />
          <datalist id="common_appt_reasons">
            {COMMON_APPOINTMENT_REASONS.map((r) => (
              <option key={r} value={r} />
            ))}
          </datalist>
        </div>

        <div>
          <label className="clinical-label" htmlFor="appt_prediction">
            Associate Screening Prediction (Optional)
          </label>
          <select
            id="appt_prediction"
            className="clinical-input"
            value={predictionId}
            onChange={(e) => setPredictionId(e.target.value)}
            disabled={!patientId || loadingPreds}
          >
            <option value="">
              {loadingPreds
                ? 'Loading patient screenings...'
                : !patientId
                  ? 'Select a patient first'
                  : predictions.length === 0
                    ? 'No previous screenings for this patient'
                    : 'None (general follow-up)'}
            </option>
            {predictions.map((pred) => (
              <option key={pred.id} value={pred.id}>
                {pred.predicted_class} — {pred.predicted_label} ({formatPercent(pred.confidence)}) ·{' '}
                {formatDateTime(pred.created_at)}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="clinical-label" htmlFor="appt_notes">
            Clinical Notes (Optional)
          </label>
          <textarea
            id="appt_notes"
            rows={3}
            className="clinical-input"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            maxLength={3000}
            placeholder="Preparation instructions, symptoms to monitor, or referral context..."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" loading={loading}>
            {isEdit ? 'Save Changes' : 'Schedule Appointment'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
