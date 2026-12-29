import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Plus, Search, Users } from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import LoadingState from '../../components/common/LoadingState';
import EmptyState from '../../components/common/EmptyState';
import PatientTable from '../../components/patients/PatientTable';
import PatientFormModal from '../../components/patients/PatientFormModal';
import { patientService } from '../../services/patientService';
import { useToast } from '../../contexts/ToastContext';
import { extractApiError } from '../../utils/validators';

export default function PatientsListPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { showToast } = useToast();

  const [patients, setPatients] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [diabetesFilter, setDiabetesFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [modalOpen, setModalOpen] = useState(searchParams.get('new') === '1');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (searchParams.get('new') === '1') {
      setModalOpen(true);
      searchParams.delete('new');
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const loadPatients = useCallback(async (query = '') => {
    setLoading(true);
    setError(null);
    try {
      const res = await patientService.list({ search: query, page: 1, pageSize: 100 });
      setPatients(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPatients('');
  }, [loadPatients]);

  const visiblePatients = useMemo(() => {
    if (!diabetesFilter) return patients;
    return patients.filter((p) => (p.diabetes_type || '') === diabetesFilter);
  }, [patients, diabetesFilter]);

  const handleCreate = async (payload) => {
    setSaving(true);
    try {
      await patientService.create(payload);
      setModalOpen(false);
      showToast('Patient registered successfully.');
      await loadPatients(search);
      return null;
    } catch (err) {
      return extractApiError(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <PageContainer
      title="Patients"
      description={`${visiblePatients.length} of ${total} registered patient record${total === 1 ? '' : 's'}`}
      actions={
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add Patient
        </Button>
      }
    >
      {error && <Alert variant="error">{error}</Alert>}

      <Card bodyClass="p-0">
        <div className="flex flex-wrap items-center gap-2 border-b border-[#E2E8F0] px-4 py-3">
          <div className="relative min-w-[220px] flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#94A3B8]"
              aria-hidden="true"
            />
            <input
              type="search"
              className="clinical-input pl-8"
              placeholder="Search by name or MRN..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') loadPatients(search);
              }}
            />
          </div>
          <select
            className="clinical-input w-44"
            value={diabetesFilter}
            onChange={(e) => setDiabetesFilter(e.target.value)}
            aria-label="Filter by diabetes type"
          >
            <option value="">All Diabetes Types</option>
            <option value="Type 1">Type 1</option>
            <option value="Type 2">Type 2</option>
            <option value="Gestational">Gestational</option>
            <option value="Other">Other</option>
          </select>
          <Button variant="secondary" onClick={() => loadPatients(search)}>
            Search
          </Button>
        </div>

        {loading ? (
          <LoadingState rows={5} label="Loading patients..." />
        ) : visiblePatients.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Users}
              title="No patients found"
              description="Add a patient record or adjust your search and filter criteria."
              action={
                <Button size="sm" onClick={() => setModalOpen(true)}>
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Add Patient
                </Button>
              }
            />
          </div>
        ) : (
          <PatientTable patients={visiblePatients} />
        )}
      </Card>

      <PatientFormModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSubmit={handleCreate}
        loading={saving}
      />
    </PageContainer>
  );
}
