import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarPlus, FileText, Pencil, ScanEye } from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import LoadingState from '../../components/common/LoadingState';
import RecentScreeningsTable from '../../components/dashboard/RecentScreeningsTable';
import PatientFormModal from '../../components/patients/PatientFormModal';
import PatientAppointmentsSection from '../../components/appointments/PatientAppointmentsSection';
import AppointmentFormModal from '../../components/appointments/AppointmentFormModal';
import AppointmentDetailsModal from '../../components/appointments/AppointmentDetailsModal';
import ReportCard from '../../components/reports/ReportCard';
import { patientService } from '../../services/patientService';
import { predictionService } from '../../services/predictionService';
import { appointmentService } from '../../services/appointmentService';
import { reportService } from '../../services/reportService';
import { extractApiError } from '../../utils/validators';
import { formatDate } from '../../utils/formatters';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../../contexts/ToastContext';

export default function PatientDetailPage() {
  const { patientId } = useParams();
  const { role } = useAuth();
  const { showToast } = useToast();
  const canSchedule = role === 'doctor';

  const [patient, setPatient] = useState(null);
  const [screenings, setScreenings] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editOpen, setEditOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [apptFormOpen, setApptFormOpen] = useState(false);
  const [editingAppt, setEditingAppt] = useState(null);
  const [selectedAppt, setSelectedAppt] = useState(null);
  const [apptBusy, setApptBusy] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [pt, preds] = await Promise.all([
        patientService.getById(patientId),
        predictionService.list({ patientId, page: 1, pageSize: 50 }),
      ]);
      setPatient(pt);
      setScreenings(preds.items || []);

      try {
        const appts = await appointmentService.listByPatient(patientId);
        setAppointments(Array.isArray(appts) ? appts : []);
      } catch {
        setAppointments([]);
      }

      try {
        const repRes = await reportService.list({ page: 1, pageSize: 100 });
        setReports((repRes.items || []).filter((r) => r.patient_id === patientId));
      } catch {
        setReports([]);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [patientId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleUpdate = async (payload) => {
    setSaving(true);
    try {
      await patientService.update(patientId, payload);
      setEditOpen(false);
      showToast('Patient record updated.');
      await loadData();
      return null;
    } catch (err) {
      return extractApiError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleAppointmentSubmit = async (payload) => {
    setApptBusy(true);
    try {
      if (editingAppt) {
        const updated = await appointmentService.update(editingAppt.id, payload);
        if (selectedAppt?.id === editingAppt.id) setSelectedAppt(updated);
        showToast('Appointment updated.');
      } else {
        await appointmentService.create(payload);
        showToast('Follow-up appointment scheduled.');
      }
      setApptFormOpen(false);
      setEditingAppt(null);
      await loadData();
      return null;
    } catch (err) {
      return extractApiError(err);
    } finally {
      setApptBusy(false);
    }
  };

  const handleQuickStatus = async (apptId, status) => {
    setApptBusy(true);
    setError(null);
    try {
      const updated = await appointmentService.update(apptId, { status });
      if (selectedAppt?.id === apptId) setSelectedAppt(updated);
      showToast(`Appointment marked as ${status}.`);
      await loadData();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setApptBusy(false);
    }
  };

  const handleDeleteAppt = async (apptId) => {
    setApptBusy(true);
    setError(null);
    try {
      await appointmentService.remove(apptId);
      setSelectedAppt(null);
      showToast('Appointment deleted.');
      await loadData();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setApptBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="clinical-card p-3">
        <LoadingState rows={6} label="Loading patient profile..." />
      </div>
    );
  }
  if (error) return <Alert variant="error">{error}</Alert>;
  if (!patient) return null;

  return (
    <PageContainer
      title={patient.full_name}
      description={
        <span>
          <Link to="/patients" className="font-medium text-[#2563EB] hover:underline">
            Patients
          </Link>{' '}
          / <span className="font-mono text-xs">{patient.medical_record_number}</span>
        </span>
      }
      actions={
        <>
          {canSchedule && (
            <Button
              variant="secondary"
              onClick={() => {
                setEditingAppt(null);
                setApptFormOpen(true);
              }}
            >
              <CalendarPlus className="h-4 w-4" aria-hidden="true" />
              Schedule Follow-up
            </Button>
          )}
          <Button variant="secondary" onClick={() => setEditOpen(true)}>
            <Pencil className="h-4 w-4" aria-hidden="true" />
            Edit
          </Button>
          <Link
            to={`/screening?patientId=${patient.id}`}
            className="inline-flex h-9 items-center gap-1.5 rounded-md bg-[#2563EB] px-3.5 text-[13px] font-medium text-white hover:bg-[#1d4ed8]"
          >
            <ScanEye className="h-4 w-4" aria-hidden="true" />
            New Screening
          </Link>
        </>
      }
    >
      <Card title="Patient Overview">
        <dl className="grid grid-cols-1 gap-4 text-[13px] sm:grid-cols-3">
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Date of Birth</dt>
            <dd className="mt-0.5 tabular-nums text-[#0F172A]">
              {formatDate(patient.date_of_birth)}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Sex</dt>
            <dd className="mt-0.5 capitalize text-[#0F172A]">{patient.sex}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Diabetes History</dt>
            <dd className="mt-0.5 text-[#0F172A]">
              {patient.diabetes_type || '—'}
              {patient.diabetes_duration_years != null
                ? ` · ${patient.diabetes_duration_years} yrs`
                : ''}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Phone</dt>
            <dd className="mt-0.5 text-[#0F172A]">{patient.phone || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Email</dt>
            <dd className="mt-0.5 text-[#0F172A]">{patient.email || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-[#64748B]">Registered</dt>
            <dd className="mt-0.5 tabular-nums text-[#0F172A]">
              {formatDate(patient.created_at)}
            </dd>
          </div>
          <div className="sm:col-span-3">
            <dt className="text-xs font-medium text-[#64748B]">Clinical Notes</dt>
            <dd className="mt-0.5 text-[#475569]">{patient.notes || 'No notes recorded.'}</dd>
          </div>
        </dl>
      </Card>

      <RecentScreeningsTable
        items={screenings}
        title="Screening History"
        subtitle="Retinal fundus AI screenings associated with this patient"
        showViewAll={false}
      />

      <PatientAppointmentsSection
        appointments={appointments}
        canSchedule={canSchedule}
        onSchedule={() => {
          setEditingAppt(null);
          setApptFormOpen(true);
        }}
        onSelectAppointment={(appt) => setSelectedAppt(appt)}
      />

      <Card title="Associated Reports" subtitle="Generated PDF screening reports for this patient">
        {reports.length === 0 ? (
          <div className="flex items-center gap-2 py-3 text-xs text-[#64748B]">
            <FileText className="h-4 w-4 text-[#94A3B8]" aria-hidden="true" />
            <span>No PDF reports generated for this patient yet.</span>
          </div>
        ) : (
          <div className="space-y-2.5">
            {reports.map((rep) => (
              <ReportCard key={rep.id} report={rep} />
            ))}
          </div>
        )}
      </Card>

      <PatientFormModal
        open={editOpen}
        onClose={() => setEditOpen(false)}
        onSubmit={handleUpdate}
        initialData={patient}
        loading={saving}
      />

      <AppointmentFormModal
        open={apptFormOpen}
        onClose={() => {
          setApptFormOpen(false);
          setEditingAppt(null);
        }}
        onSubmit={handleAppointmentSubmit}
        initialAppointment={editingAppt}
        lockedPatient={patient}
        loading={apptBusy}
      />

      <AppointmentDetailsModal
        open={Boolean(selectedAppt)}
        appointment={selectedAppt}
        onClose={() => setSelectedAppt(null)}
        onEdit={(appt) => {
          setEditingAppt(appt);
          setApptFormOpen(true);
        }}
        onQuickStatus={handleQuickStatus}
        onDelete={handleDeleteAppt}
        busy={apptBusy}
      />
    </PageContainer>
  );
}
